# Hedef: yüksek FPS, düşük CPU (henüz uygulanmadı)

```
IMX500 → CSI-2 → tiovxisp (VPAC VISS) → tiovxmultiscaler (VPAC MSC)
       → v4l2h264enc (Wave5 VPU) → RTP/UDP → PC (GStreamer/FFmpeg ile çözme)
```

## Kartta tespit edilenler
- Wave5 H.264 kodlayıcı: `/dev/video1` mevcut.
- TI Edge AI yığını kurulu değil; resmi paket: `t3-gem-o1-edgeai`
  ([kurulum](https://docs.t3gemstone.org/tr/boards/o1/ai/installation)).
- C7x ve R5F çekirdekleri `offline`.

## Adımlar
1. `t3-gem-o1-edgeai` + `k3-am67a-t3-gem-o1-edgeai-apps.dtbo`.
2. [camera-isp-sdk](https://github.com/t3gemstone/camera-isp-sdk) için `imx500` sensör tanımı
   (SDK'da yok) ve DCC ayarı; başlangıç olarak IMX230 ayarından türetme denenebilir.
3. PC/WSL'de paketi derle, karta kur, `tiovx` eklentisini yamalı derle.
4. 30 FPS civarı için 8'in katı genişlikte bir sensör modu (örn. 2024×1520) sürücüye eklenmeli.
5. H.264 hattını kur; FPS ve CPU kullanımını ölç.

## C7x
C7x/MMA, TIDL ile sinir ağı hızlandırır. **Yalnızca video aktarımı için gerekmez:**
ISP ve ölçekleme VPAC'ta, H.264 Wave5'te çalışır. Karttaki nesne tanıma istenirse devreye girer.
IMX500 ise çıkarımı sensörün kendi içinde de yapabilir (o da denenmedi).
