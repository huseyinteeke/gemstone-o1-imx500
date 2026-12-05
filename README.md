# Raspberry Pi AI Camera (IMX500) — T3 Gemstone O1

T3 Gemstone O1 (TI AM67A), Ubuntu 22.04, çekirdek `6.12.24-ti`, CSI0 yuvası.

## Durum

| Konu | Durum |
|---|---|
| Sensörün tanınması | Çalışıyor |
| Ham görüntü (4056×3040 RAW10, RGGB) | Çalışıyor, 10 kare hatasız yakalandı |
| Tarayıcıdan canlı önizleme (CPU, PNG) | Çalışıyor, yavaş (ilk karede ~2 sn işleme) |
| Donanım ISP (VPAC) + H.264 (Wave5) | **Henüz yapılmadı** — [plan](docs/video-hatti.md) |
| IMX500 üzerinde yapay zekâ modeli | Denenmedi |
| C7x / TIDL | Kullanılmadı |

## Kurulum

Ön koşul: `/lib/firmware/imx500/` altındaki firmware dosyaları kurulu olmalı (**bu depoda yoktur**).
`kernel/imx500.ko`, `6.12.24-ti` için WSL'de derlenmiş hazır sürücüdür (GPL; kaynağı henüz depoda değil).

1. x86_64 Ubuntu / WSL: `bash kernel/derle.sh` → `kernel/spi-rp2040-gpio-bridge.ko`
2. Modülü karttaki `kernel/` klasörüne kopyala.
3. Kartta: `sudo bash kur.sh`
4. `/boot/uEnv.txt` içindeki `overlays=` satırında `k3-am67a-t3-gem-o1-csi0-imx500.dtbo` olmalı. `sudo reboot`.
5. Doğrulama: `sudo dmesg | grep -iE 'imx500|rp2040'` → `Device found is imx500`

## Kullanım (paket gerektirmez)

```bash
python3 -I araclar/topo.py      # medya hattı ve formatlar
python3 -I araclar/yakala.py    # 10 kare yakalar, onizleme.png yazar
BIND=<kartın-ethernet-IP'si> python3 -I araclar/canli.py   # http://<IP>:8000
```

`canli.py` şifresizdir; yalnızca güvendiğin bir ağda aç.

## Belgeler

- [Kamera neden çalışmıyordu, nasıl bulundu](docs/ariza-analizi.md)
- [Görüntü hattı: yakalama, işleme, aktarma, çözme](docs/goruntu-hatti.md)
- [Donanım ISP + H.264 planı ve C7x](docs/video-hatti.md)
- [Süreç günlüğü ve kaynaklar](docs/surec-gunlugu.md)

## Kaynaklar ve lisans

- `kernel/spi-rp2040-gpio-bridge.c`: [raspberrypi/linux](https://github.com/raspberrypi/linux/tree/rpi-6.12.y), GPL-2.0+, değiştirilmedi.
- Overlay: Raspberry Pi `imx500-overlay.dts` mantığının TI karta uyarlanması.
- `kernel/derle.sh`: derleme adımları [muozka/gemstone-o1-imx708](https://github.com/muozka/gemstone-o1-imx708) deposundan uyarlandı.

Topluluk çalışmasıdır; T3 Vakfı veya Raspberry Pi desteği değildir.
