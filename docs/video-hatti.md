# Donanım ISP + H.264 (deneysel, çalışıyor)

```
IMX500 → CSI-2 → tiovxisp (VPAC VISS) → videoconvert → v4l2h264enc (Wave5) → MPEG-TS/TCP
```

## Kullanım (root gerekir)
```bash
sudo bash araclar/isp-yayin.sh <kart-ip>
```
PC'de: `ffplay -fflags nobuffer -flags low_delay tcp://<kart-ip>:5000`

İsteğe bağlı: `isp-yayin.sh <ip> [pozlama 8-4135] [kazanç-kodu 0-978]`. **Yayın şifresizdir.**

## Ölçüm (2026-12-05, kart içinden TCP istemcisi, 15 sn)
| | Donanım ISP (`isp-yayin.sh`) | CPU işleme (`yayin.py`, olcek 4) |
|---|---|---|
| Çözünürlük | 4056×3040 | 1008×752 |
| FPS | 10 (151 kare) | 9,8 |
| CPU (tek çekirdek = %100) | `gst-launch` %35 | yalnızca Python %213 |
| Bit hızı | 5,6 Mbit/s | 7,9 Mbit/s |
| Root | Gerekir | Gerekmez |
| Renk / pozlama | Yeşil, sabit pozlama | Otomatik |

PC'den Ethernet üzerinden izleme çalıştı (kullanıcı bildirimi). Ölçülmedi: gecikme, uzun süreli çalışma.

## 30 fps modu (2026-12-05)
```bash
sudo MOD=30 bash araclar/isp-yayin.sh <kart-ip> 2600 700
```
| | Sonuç |
|---|---|
| Ham yakalama (`v4l2-ctl`) | 30,03 fps (10 fps modu aynen 10,00) |
| Donanım ISP + H.264, 2024×1520 | 453 kare / 15 sn = 30,1 fps, 16,7 Mbit/s, `gst-launch` CPU %53 |

30 fps modunda pozlama en fazla ~2630 satır; loş ortamda görüntü 10 fps moduna göre karanlık olur.
PC'den 30 fps izleme henüz denenmedi.

### Sürücüde yapılan değişiklik (`kernel/imx500/`)
Kaynak: raspberrypi/linux `rpi-6.12.y` `imx500.c` (GPL).
- 2×2 binned mod 2028×1520 → **2024×1520** (TI alıcısı genişliği 8'in katı istiyor; 2028 `Broken pipe` veriyordu).
- TI çekirdeğinde olmayan iki tanım eklendi.
- `find_cpio_data` modüllere açık değil: `lib/earlycpio.c` kopyası `imx500_find_cpio.c` olarak eklendi.

Kartta derleme (`gcc`, `make`, `flex`, `bison`, `bc`, `libssl-dev`; `~/t3-linux` ≈ 2 GB):
```bash
K=~/t3-linux; R=$PWD
git init -q $K && git -C $K fetch -q --depth 1 https://github.com/t3gemstone/linux.git 53c028f880c20d76b8f313e1b55a094bcfc8deec && git -C $K checkout -q FETCH_HEAD
zcat kernel/config.gz > $K/.config; touch $K/.scmversion
make -C $K olddefconfig && make -C $K LOCALVERSION=-ti -j4 modules_prepare
B=$(mktemp -d); cp kernel/imx500/Makefile kernel/imx500/*.c $B/
make -C $K LOCALVERSION=-ti KBUILD_MODPOST_WARN=1 M=$B modules
cp $B/imx500.ko kernel/ && strip --strip-debug kernel/imx500.ko && sudo bash kur.sh
```
`KBUILD_MODPOST_WARN=1` eksik sembolleri gizleyebilir: yükledikten sonra `dmesg | grep 'Unknown symbol'` bak.

## Bilinen sorunlar
- **Yeşil baskınlık:** IMX500 için DCC ayarı yok, IMX219'unki ödünç. AWB, NSF4 ve 1920×1080 DCC
  denemeleri düzeltmedi. Büyük olasılıkla IMX500'e özel ayar gerekiyor (doğrulanmadı).
- **`tiovxmultiscaler` geniş girişte bozuyor:** 4056 genişliğinde yatay mor/koyu çizgiler ve kaymış renk
  (kameradan bağımsız, kayıtlı temiz kareyle de; yalnızca kırpmada da). 1920 genişliğinde temiz.
  Eşik değeri aranmadı. Bu yüzden hatta ölçekleyici yok.
- **Otomatik pozlama yok:** 2A'ya sensör bağlanırsa IMX219 kontrol anlamları kullanılır.
- **`gst-launch -e` ile Ctrl+C:** `Waiting for EOS...` içinde takıldı. Betikten `-e` kaldırıldı;
  sonrasında SIGINT ile temiz kapandı (istemci bağlanıp ayrıldıktan sonra, bellek 25/25 geri verildi).
- `tiovxisp` DCC 2A dosyası verilmezse `Unable to init TIOVX module` hatası veriyor.

## Ayırma denemeleri (`sudo bash araclar/isp-test.sh`)
| Aşama | Sonuç |
|---|---|
| ISP ham çıktısı (NV12, adım 4064) | Temiz |
| ISP → H.264, ölçekleyicisiz | Temiz |
| ISP → ölçekleyici (ham ya da H.264) | Çizgili |
| Temiz kare CPU'da küçültülüp H.264 | Temiz |

## Sıradaki
1. IMX500 DCC ayarı ([camera-isp-sdk](https://github.com/t3gemstone/camera-isp-sdk)'da sensör tanımı yok).
2. ~~2024×1520 modu~~ (yapıldı). 1080p için ölçekleyicinin 2024 genişlikte temiz olup olmadığı denenmeli.
   50 fps civarı için dikey boşluk (`IMX500_VBLANK_MIN`) kısaltılabilir (denenmedi).
3. Otomatik pozlama.

## C7x
C7x/MMA, TIDL ile sinir ağı hızlandırır. **Yalnızca video aktarımı için gerekmez:**
ISP ve ölçekleme VPAC'ta, H.264 Wave5'te çalışır. Karttaki nesne tanıma istenirse devreye girer.
IMX500 ise çıkarımı sensörün kendi içinde de yapabilir (o da denenmedi).
