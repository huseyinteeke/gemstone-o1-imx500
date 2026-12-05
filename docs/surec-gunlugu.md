# Süreç günlüğü (kart saatiyle 2026-12-05)

1. **Belirti:** `failed to read chip id 500, with error -121`; I2C hattı boş. Kablo yeniden takıldı (bir kez kart açıkken takılmış olabilir; yapılmamalı).
2. **Araştırma:** T3 dokümanı, forum ve `camera-isp-sdk` incelendi. I2C/GPIO tanımı resmî `csi0.h` ile aynıydı. İlk teşhis "kablo" idi; **eksik teşhisti**.
3. **Bulgu:** Enable pini HIGH iken `0x40` (RP2040) göründü. RP2040 üzerinden saat ve reset elle açılınca sensör `0x05 0x00` döndü.
4. **Düzeltme:** RP2040 sürücüsü WSL'de derlendi (dosyalar PowerShell `scp` ile taşındı), overlay yenilendi. Sonuç: `Device found is imx500`.
5. **Ham görüntü:** `v4l-utils`/GStreamer kurulu değildi; Python ile V4L2 ioctl kullanıldı. 10 kare hatasız.
6. **Canlı önizleme:** Python renk düzeltme + PNG + HTTP. Çalıştı, yavaş.
7. **Donanım ISP + H.264:** `t3-gem-o1-edgeai` kurulumu başlatıldı; indirme sırasında SSH oturumu koptu, paketler kurulmadı. Yeniden başlatılacak.

## WSL ↔ kart dosya taşıma (PowerShell)
```powershell
scp -r gemstone@<kart-ip>:imx500-fix $HOME\
$p = wsl wslpath -a ("$HOME\imx500-fix" -replace '\\','/')
wsl bash -c "mkdir -p ~/imx500-fix && cp -r '$p/.' ~/imx500-fix/ && cd ~/imx500-fix && bash derle.sh && cp spi-rp2040-gpio-bridge.ko '$p/'"
scp $HOME\imx500-fix\spi-rp2040-gpio-bridge.ko gemstone@<kart-ip>:imx500-fix/
```

## Kaynaklar
- https://docs.t3gemstone.org/tr/boards/o1/peripherals/camera
- https://docs.t3gemstone.org/tr/boards/o1/isp/introduction
- https://docs.t3gemstone.org/tr/boards/o1/ai/installation
- https://community.t3gemstone.org/t/raspberry-pi-camera-module-3-imx708-gemstone-o1/979
- https://github.com/t3gemstone/camera-isp-sdk
- https://github.com/t3gemstone/hardware
- https://github.com/muozka/gemstone-o1-imx708
- https://github.com/raspberrypi/linux/tree/rpi-6.12.y

## Yeni SD kart (aynı gün)

1. Eski kart çöktü. Firmware ve `.ko` PC yedeğinden PowerShell ile bulunup karta atıldı:
   ```powershell
   $names = 'spi-rp2040-gpio-bridge.ko','imx500_firmware.fpk','imx500_loader.fpk'
   $found = Get-ChildItem C:\ -Recurse -File -Force -Include $names -ErrorAction SilentlyContinue
   $pick = @($found | Sort-Object LastWriteTime -Descending | Group-Object Name | ForEach-Object { $_.Group[0] })
   ssh gemstone@<kart-ip> "mkdir -p ~/imx500-yedek"
   scp $pick.FullName gemstone@<kart-ip>:imx500-yedek/
   ```
2. `kur.sh` sonrası `Device found is imx500`; 10 kare hatasız.
3. Edge AI, SSH kopsa da sürsün diye servis olarak kuruldu (bu kez sorunsuz):
   ```bash
   sudo apt-get update
   sudo systemd-run --unit=edgeai-kur --setenv=DEBIAN_FRONTEND=noninteractive apt-get install -y -o Dpkg::Options::=--force-confold t3-gem-o1-edgeai
   sudo journalctl -u edgeai-kur -f
   ```
4. `/boot/uEnv.txt` `overlays=` satırının **sonuna** `k3-am67a-t3-gem-o1-edgeai-apps.dtbo` eklendi
   (T3 dokümanındaki örnek satırı aynen yazmak kamera overlay'ini siler).
5. [H.264 yayını](h264-yayin.md) yazıldı ve kartta sınandı.
