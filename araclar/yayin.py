#!/usr/bin/env python3
"""IMX500 -> CPU renk isleme -> Wave5 donanim H.264 -> MPEG-TS/TCP. root gerekmez.

    BIND=<kart-IP> python3 araclar/yayin.py          # PC: ffplay tcp://<kart-IP>:5000
    python3 araclar/yayin.py --kayit a.ts --sure 10  # dosyaya kaydet
"""
import argparse, ctypes, fcntl, mmap, os, select, signal, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

W, H, SIYAH = 4056, 3040, 64
POZLAMA, KAZANC = 0x00980911, 0x009e0903   # sensor V4L2 kontrolleri
POZ_MAX, KOD_MAX = 4135, 978               # analog kazanc = 1024 / (1024 - kod)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--olcek', type=int, default=4, choices=(2, 4, 8), help='kucultme orani (varsayilan 4)')
ap.add_argument('--bitrate', type=int, default=8_000_000)
ap.add_argument('--port', type=int, default=5000)
ap.add_argument('--kayit', help='ag yerine bu .ts dosyasina yaz')
ap.add_argument('--sure', type=float, default=0, help='saniye; 0 = Ctrl+C ile durdurulana kadar')
a = ap.parse_args()


def io(d, n, s):
    return (d << 30) | (s << 16) | (ord('V') << 8) | n


def bul(ad):
    for d in os.listdir('/sys/class/video4linux'):
        with open(f'/sys/class/video4linux/{d}/name') as f:
            if ad in f.read():
                return os.open('/dev/' + d, os.O_RDWR)
    sys.exit(f'HATA: "{ad}" bulunamadi (kamera surucusu yuklu mu?)')


# --- medya hatti formatlari ---
sensor = bul('imx500')
kopru, alici = bul('csi-bridge'), bul('ticsi2rx context 0')
f = bytearray(88); struct.pack_into('<II', f, 0, 1, 0)
fcntl.ioctl(sensor, io(3, 4, 88), f)
fcntl.ioctl(kopru, io(3, 5, 88), bytearray(f))
fcntl.ioctl(bul('.ticsi2rx\n'), io(3, 5, 88), bytearray(f))

fm = bytearray(208); struct.pack_into('<I', fm, 0, 1)
struct.pack_into('<4I', fm, 8, W, H, int.from_bytes(b'RG10', 'little'), 1)
fcntl.ioctl(alici, io(3, 5, 208), fm)
gw, gh, _, _, bpl, boyut = struct.unpack_from('<6I', fm, 8)
if (gw, gh) != (W, H):
    sys.exit(f'HATA: alici {gw}x{gh} verdi, beklenen {W}x{H}')


def tampon(i=0):
    b = bytearray(88); struct.pack_into('<II', b, 0, i, 1); struct.pack_into('<I', b, 60, 1)
    return b


rq = bytearray(struct.pack('<5I', 4, 1, 1, 0, 0)); fcntl.ioctl(alici, io(3, 8, 20), rq)
kareler = []
for i in range(struct.unpack_from('<I', rq)[0]):
    b = tampon(i); fcntl.ioctl(alici, io(3, 9, 88), b)
    m = mmap.mmap(alici, struct.unpack_from('<I', b, 72)[0], offset=struct.unpack_from('<I', b, 64)[0])
    kareler.append(np.frombuffer(m, np.uint16, count=H * bpl // 2).reshape(H, bpl // 2))
    fcntl.ioctl(alici, io(3, 15, 88), b)


def ayarla(cid, deger):
    fcntl.ioctl(sensor, io(3, 28, 8), bytearray(struct.pack('<Ii', cid, int(deger))))


# --- cikis boyutu: kodlayici icin 16'nin kati ---
s = a.olcek
OW, OH = (W // s) & ~15, (H // s) & ~15
x0, y0 = ((W // s - OW) // 2) * s, ((H // s - OH) // 2) * s

# DMA bellegi onbelleksiz: tek cekirdek ~90 MB/s okur, o yuzden is 4 serite bolunur
N = 4
havuz = ThreadPoolExecutor(N)
serit = [slice(k * OH // N, (k + 1) * OH // N) for k in range(N)]
ust, alt = (np.empty((OH, W), np.uint16) for _ in range(2))
rgb = np.empty((OH, OW, 3), np.uint8)
sutun, sutun1 = slice(x0, x0 + OW * s, s), slice(x0 + 1, x0 + 1 + OW * s, s)


def kopyala(ham, d):
    ust[d] = ham[y0:y0 + OH * s:s][d, :W]
    alt[d] = ham[y0 + 1:y0 + 1 + OH * s:s][d, :W]


def renklendir(d):
    kanallar = (ust[d, sutun], ust[d, sutun1], alt[d, sutun1])
    rgb[d] = cv2.merge([t.take(k & 1023) for t, k in zip(tablolar, kanallar)])


cikis = (['filesink', f'location={a.kayit}'] if a.kayit else
         ['tcpserversink', f'host={os.environ.get("BIND", "127.0.0.1")}', f'port={a.port}',
          'sync=false', 'recover-policy=keyframe', 'sync-method=latest-keyframe'])
hat = ['gst-launch-1.0', '-q', '-e', 'fdsrc', 'fd=0', '!',
       'rawvideoparse', 'format=i420', f'width={OW}', f'height={OH}', 'framerate=10/1', '!',
       'videoconvert', '!',   # colorimetry ekler; yoksa kodlayici not-negotiated verir
       'v4l2h264enc',
       f'extra-controls=controls,video_bitrate={a.bitrate},video_gop_size=10,frame_level_rate_control_enable=1,prepend_sps_and_pps_to_idr=1',
       '!', 'h264parse', 'config-interval=-1', '!', 'mpegtsmux', 'alignment=7', '!', *cikis]
# Ctrl+C yalnizca bize gelsin; kodlayiciyi stdin'i kapatarak duzgun bitiririz
# Python nasil olurse olsun kapaninca gst de kapansin (PR_SET_PDEATHSIG=1), yoksa yetim kaliyor
libc = ctypes.CDLL(None)
gst = subprocess.Popen(hat, stdin=subprocess.PIPE, start_new_session=True,
                       preexec_fn=lambda: libc.prctl(1, signal.SIGKILL))


def dur(*_):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, dur)
signal.signal(signal.SIGHUP, dur)    # terminal / SSH kapanmasi


def lut(kazanc, beyaz):
    x = np.clip((np.arange(1024) - SIYAH) * kazanc / beyaz, 0, 1)
    return (x ** (1 / 2.2) * 255).astype(np.uint8)


wb = np.ones(3)
beyaz = 959.0
tablolar = [lut(1, beyaz)] * 3
poz, kod = 1600, 0
ayarla(POZLAMA, poz); ayarla(KAZANC, kod)

tur = struct.pack('<i', 1)
fcntl.ioctl(alici, io(1, 18, 4), tur)
n, atlanan, isleme = 0, 0, 0.0
bas, cpu0 = time.time(), time.process_time()
try:
    while not a.sure or time.time() - bas < a.sure:
        if not select.select([alici], [], [], 10)[0]:
            sys.exit('HATA: kare gelmiyor')
        b = tampon(); fcntl.ioctl(alici, io(3, 17, 88), b)
        i = struct.unpack_from('<I', b)[0]
        while select.select([alici], [], [], 0)[0]:     # eskiyi at, en yeniyi isle
            fcntl.ioctl(alici, io(3, 15, 88), tampon(i))
            b = tampon(); fcntl.ioctl(alici, io(3, 17, 88), b)
            i = struct.unpack_from('<I', b)[0]
            atlanan += 1
        t0 = time.time()
        ham = kareler[i]
        list(havuz.map(lambda d: kopyala(ham, d), serit))
        fcntl.ioctl(alici, io(3, 15, 88), tampon(i))
        r, g, mavi = ust[:, sutun], ust[:, sutun1], alt[:, sutun1]
        if n % 5 == 0:   # otomatik pozlama + gri dunya beyaz dengesi
            ornek = [k[::8, ::8] & 1023 for k in (r, g, mavi)]
            ort = np.array([max(o.mean() - SIYAH, 1) for o in ornek])
            wb = 0.7 * wb + 0.3 * np.clip(ort[1] / ort, 0.5, 4)
            ust98 = max(np.percentile(ornek[1], 98) - SIYAH, 1)
            # hedef: parlak noktalar ~700; once pozlama, yetmezse analog kazanc
            toplam = poz * 1024 / (1024 - kod)
            toplam *= float(np.clip(700 / ust98, 0.7, 1.4))
            poz = int(np.clip(toplam, 8, POZ_MAX))
            kod = int(np.clip(1024 - 1024 * poz / max(toplam, poz), 0, KOD_MAX))
            ayarla(POZLAMA, poz); ayarla(KAZANC, kod)
            beyaz = 0.7 * beyaz + 0.3 * max(ust98, 100)
            tablolar = [lut(wb[c], beyaz) for c in range(3)]

        list(havuz.map(renklendir, serit))
        try:
            gst.stdin.write(cv2.cvtColor(rgb, cv2.COLOR_RGB2YUV_I420).data)
        except BrokenPipeError:
            sys.exit('HATA: GStreamer hatti kapandi (yukaridaki mesaja bak)')
        isleme += time.time() - t0
        n += 1
        if n % 50 == 0:
            print(f'{n} kare, {n / (time.time() - bas):.1f} fps, isleme {isleme / n * 1000:.0f} ms, '
                  f'pozlama {poz}, kazanc kodu {kod}', flush=True)
except KeyboardInterrupt:
    pass
finally:
    gecen = time.time() - bas
    fcntl.ioctl(alici, io(1, 19, 4), tur)
    try:
        gst.stdin.close()
        gst.wait(10)
    except (BrokenPipeError, subprocess.TimeoutExpired):
        gst.kill()
    if n:
        print(f'toplam {n} kare, {OW}x{OH}, {n / gecen:.1f} fps, atlanan {atlanan}, '
              f'isleme {isleme / n * 1000:.0f} ms/kare, python CPU %{(time.process_time() - cpu0) / gecen * 100:.0f} (4 cekirdek=400)')
