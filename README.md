# Raspberry Pi AI Camera (IMX500) — T3 Gemstone O1

T3 Gemstone O1 (TI AM67A), Ubuntu 22.04, çekirdek `6.12.24-ti`, CSI0 yuvası.

## Durum

| Konu | Durum |
|---|---|
| Sensörün tanınması | Çalışıyor |
| Ham görüntü (4056×3040 RAW10, RGGB) | Çalışıyor, 10 kare hatasız yakalandı |
| Tarayıcıdan canlı önizleme (CPU, PNG) | Çalışıyor, yavaş (ilk karede ~2 sn işleme) |
| Wave5 donanım H.264 ile canlı yayın (renk işleme CPU'da) | Çalışıyor, 1008×752 ~10 fps — [ayrıntı](docs/h264-yayin.md) |
| Edge AI yığını (`t3-gem-o1-edgeai`) | Kurulu; C7x ve ana R5F çalışıyor, MCU R5F `offline` |
| Donanım ISP + H.264 (4056×3040 @10 veya 2024×1520 @30, root) | Deneysel: temiz ama renk yeşil, sabit pozlama — [ayrıntı](docs/video-hatti.md) |
| IMX500 üzerinde yapay zekâ modeli | Denenmedi |
| C7x / TIDL | Kullanılmadı |

## Kurulum

Ön koşullar:

- Firmware (**bu depoda yoktur**; yalnız sensör üzerinde model çalıştırmak için gerekir, görüntü almak için gerekmez.
  Resmî kaynak: <https://archive.raspberrypi.com/debian/pool/main/i/imx500-firmware/>): `sudo install -D -m 644 -t /lib/firmware/imx500/ imx500_firmware.fpk imx500_loader.fpk`
- `dtc`: `sudo apt-get install device-tree-compiler`
`kernel/imx500.ko`, `6.12.24-ti` için derlenmiş hazır sürücüdür (GPL; kaynağı `kernel/imx500/`).

`kernel/spi-rp2040-gpio-bridge.ko` de `6.12.24-ti` için derlenmiş olarak depodadır (GPL-2.0+; kaynağı
`kernel/spi-rp2040-gpio-bridge.c`).

1. Kartta depoyu klonlayın.
2. *Yalnız başka bir çekirdek sürümü için:* x86_64 Ubuntu / WSL'de `bash kernel/derle.sh`, çıkan
   `spi-rp2040-gpio-bridge.ko` dosyasını karttaki `kernel/` klasörüne kopyalayın.
3. Kartta: `sudo bash kur.sh`
4. `/boot/uEnv.txt` içindeki `overlays=` satırında `k3-am67a-t3-gem-o1-csi0-imx500.dtbo` olmalı. `sudo reboot`.
5. Doğrulama: `sudo dmesg | grep -iE 'imx500|rp2040'` → `Device found is imx500`

## Kullanım (aşağıdaki üçü paket gerektirmez)

```bash
python3 -I araclar/topo.py      # medya hattı ve formatlar
python3 -I araclar/yakala.py    # 10 kare yakalar, onizleme.png yazar
BIND=<kartın-ethernet-IP'si> python3 -I araclar/canli.py   # http://<IP>:8000
```

H.264 yayını için: [docs/h264-yayin.md](docs/h264-yayin.md).

`canli.py` şifresizdir; yalnızca güvendiğin bir ağda aç.

## Belgeler

- [H.264 canlı yayın: kullanım ve ölçümler](docs/h264-yayin.md)
- [Kamera neden çalışmıyordu, nasıl bulundu](docs/ariza-analizi.md)
- [Görüntü hattı: yakalama, işleme, aktarma, çözme](docs/goruntu-hatti.md)
- [Donanım ISP + H.264: kullanım, sorunlar, C7x](docs/video-hatti.md)
- [Süreç günlüğü ve kaynaklar](docs/surec-gunlugu.md)

## Kaynaklar ve lisans

- `kernel/spi-rp2040-gpio-bridge.c`: [raspberrypi/linux](https://github.com/raspberrypi/linux/tree/rpi-6.12.y), GPL-2.0+, değiştirilmedi.
- Overlay: Raspberry Pi `imx500-overlay.dts` mantığının TI karta uyarlanması.
- `kernel/derle.sh`: derleme adımları [muozka/gemstone-o1-imx708](https://github.com/muozka/gemstone-o1-imx708) deposundan uyarlandı.

Topluluk çalışmasıdır; T3 Vakfı veya Raspberry Pi desteği değildir.
