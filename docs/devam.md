# Devir notu (yeni SD kartta buradan devam)

Yeni oturumda Claude'a: "docs/devam.md dosyasını oku ve devam et".

## Durum (2026-12-05, yeni SD kart)
- Kamera, firmware, sürücüler kuruldu; ham yakalama doğrulandı.
- Edge AI kuruldu; `uEnv.txt`'de `csi0-imx500` ve `edgeai-apps` overlay'leri var.
- `araclar/yayin.py`: donanım H.264 yayını çalışıyor ([ayrıntı](h264-yayin.md)).
- `araclar/isp-yayin.sh`: donanım ISP + H.264, 4056×3040, 10 fps ([ayrıntı](video-hatti.md)). Renk yeşil (DCC yok).
- Yayın PC'den izlendi, çalışıyor.
- Sıradaki: IMX500 DCC ayarı (yeşil renk), otomatik pozlama.
- GitHub: huseyinteeke/gemstone-o1-imx500

## Kullanıcı tercihleri
- Türkçe, samimi ve kısa. Paket kurmadan önce sor. Kullanımı az harcayacak kolay yolu seç.
- Derleme WSL'de; dosyalar PowerShell scp ile taşınıyor. `imx500.ko` kaynağı WSL'de.

## Kart yeniden kurulursa
1. T3 imajını yaz, repoyu klonla.
2. PC yedeğinden `imx500_firmware.fpk`, `imx500_loader.fpk`, `spi-rp2040-gpio-bridge.ko` dosyalarını karta at.
3. `.ko`'yu `kernel/` içine koy; [README](../README.md) kurulum adımlarını uygula.
4. `python3 -I araclar/yakala.py` ile doğrula.
5. Edge AI: aşağıdaki [süreç günlüğündeki](surec-gunlugu.md) komutlar.
