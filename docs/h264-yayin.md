# H.264 canlı yayın (donanım kodlayıcı, root gerekmez)

```
IMX500 4056x3040 RAW10 ~10 fps -> /dev/video2 -> Python (4 iş parçacığı: seyreltme, siyah seviye,
beyaz dengesi, gamma, I420) -> v4l2h264enc (Wave5) -> MPEG-TS -> TCP :5000
```

## Çalıştırma

Gerekenler: Edge AI kurulumundan gelen GStreamer 1.22, `python3-numpy`, `python3-opencv`.

```bash
BIND=<kart-ip> python3 araclar/yayin.py
```

PC'de (FFmpeg veya VLC ile):

```bash
ffplay -fflags nobuffer -flags low_delay tcp://<kart-ip>:5000
```

Seçenekler: `--olcek 2|4|8`, `--bitrate`, `--port`, `--kayit dosya.ts`, `--sure saniye`.
`BIND` verilmezse yalnızca `127.0.0.1` dinlenir. **Yayın şifresizdir.**

## Ölçümler (kartta, loş sahne)

| `--olcek` | Çözünürlük | FPS | İşleme | Python CPU (4 çekirdek = %400) | Bit hızı |
|---|---|---|---|---|---|
| 8 | 496×368 | 9,9 | 34 ms | %98 | 6,3 Mbit/s |
| 4 (varsayılan) | 1008×752 | 9,8 | 82 ms | %213 | 7,9 Mbit/s |
| 2 | 2016×1520 | 4,4 | 224 ms | %227 | 3,5 Mbit/s |

- Dosyaya 30 sn kayıtla ölçüldü (`--kayit`).
- `olcek 4` ağ testi (yerel TCP istemcisi): 9,6–9,7 fps, 8,07 Mbit/s; yayının ortasından bağlanınca görüntü çözüldü.
- CPU sütunu yalnızca Python'dur; `gst-launch` süreci ölçülmedi.
- **Test edilmedi:** gecikme ve uzun süreli çalışma.

## Sınır neden burada?

- **10 fps sensörün tam çözünürlük sınırı:** 744 MHz / (17900 × 4157).
- **CPU yükünün asıl nedeni:** yakalama tamponu önbelleksiz DMA belleği. Tek çekirdek yaklaşık
  90 MB/s okuyor (ölçek 4'te satır kopyası 1 iş parçacığıyla 65 ms, 4 ile 22 ms).
- Düşük CPU için renk işlemenin donanım ISP'ye geçmesi gerekiyor ([video hattı](video-hatti.md)).

## Karşılaşılan tuzaklar

| Belirti | Çözüm |
|---|---|
| `rawvideoparse ! v4l2h264enc` → `not-negotiated` | Araya `videoconvert` (colorimetry ekliyor) |
| Python ölünce `gst-launch` yetim kalıyordu | `PR_SET_PDEATHSIG` ve SIGHUP/SIGTERM yakalama |
| Yalnızca ilk karede IDR; sonradan bağlanan çözemiyor | `h264_i_frame_period` etkisiz; `video_gop_size=10` |

## Görüntü ayarı

Otomatik pozlama (önce süre, sonra analog kazanç) ve gri dünya beyaz dengesi her 5 karede güncellenir.
Lens gölgeleme, gürültü azaltma, renk matrisi ve gerçek demosaic **yoktur**.
