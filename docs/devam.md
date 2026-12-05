# Devir notu (yeni SD kartta buradan devam)

Yeni oturumda Claude'a: "docs/devam.md dosyasını oku ve devam et".

## Durum
- Kamera çalıştı: sensör tanındı, ham kare ve yavaş canlı önizleme alındı.
- Eski SD kartta btrfs checksum hataları çıktı; `t3-gem-o1-edgeai` kurulumunda `dpkg` kilitlendi. Kart bırakıldı.
- Hedef: donanım ISP (tiovxisp) + Wave5 H.264 ile yüksek FPS, düşük CPU, Ethernet'ten PC'ye. Ayrıntı: video-hatti.md
- GitHub: huseyinteeke/gemstone-o1-imx500

## Kullanıcı tercihleri
- Türkçe, samimi ve kısa. Paket kurmadan önce sor. Kullanımı az harcayacak kolay yolu seç.
- Derleme WSL'de; dosyalar PowerShell scp ile taşınıyor. `imx500.ko` kaynağı WSL'de.

## Yeni kartta sıra
1. T3 imajını yaz, repoyu klonla.
2. Yedekten firmware: `/lib/firmware/imx500/` (imx500_firmware.fpk, imx500_loader.fpk).
3. `kernel/spi-rp2040-gpio-bridge.ko` dosyasını yedekten (kart-yedek-fix) `kernel/` içine koy.
4. `sudo bash kur.sh`; `/boot/uEnv.txt` overlays= satırına `k3-am67a-t3-gem-o1-csi0-imx500.dtbo` ekle; `sudo reboot`.
5. `python3 -I araclar/yakala.py` ile doğrula.
6. Edge AI kurulumu (dpkg bitene kadar güç kesme), `k3-am67a-t3-gem-o1-edgeai-apps.dtbo`, camera-isp-sdk.
