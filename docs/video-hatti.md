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
2. Küçük çözünürlük gerekirse: ölçekleyiciye dar giriş verecek sensör modu (örn. 2024×1520) sürücüye eklenmeli.
3. Otomatik pozlama.

## C7x
C7x/MMA, TIDL ile sinir ağı hızlandırır. **Yalnızca video aktarımı için gerekmez:**
ISP ve ölçekleme VPAC'ta, H.264 Wave5'te çalışır. Karttaki nesne tanıma istenirse devreye girer.
IMX500 ise çıkarımı sensörün kendi içinde de yapabilir (o da denenmedi).
