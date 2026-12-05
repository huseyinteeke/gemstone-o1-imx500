# Görüntü hattı (şu an çalışan)

```
IMX500 --CSI-2 (2 hat)--> cdns-csi2rx --> ti-csi2rx --DMA--> /dev/video2
   --> Python: seyreltme + siyah seviye + beyaz dengesi + gamma --> PNG --> HTTP --> tarayıcı
```

- **Ayar:** `media-ctl` kurulu olmadığı için formatlar doğrudan V4L2 ioctl ile verildi
  (sensör → köprü → alıcı: 4056×3040 `SRGGB10`; video düğümü `RG10`).
- **Genişlik kuralı:** TI CSI alıcısı RAW10'da genişliğin 8'in katı olmasını ister. 4056 uyar;
  sensörün 2028×1520 modu **uymaz** (EPIPE beklenir, denenmedi).
- **İşleme:** her 4 pikselde bir örnek → 1014×760. Siyah seviye 64, gri dünya beyaz dengesi,
  %98 dilime göre parlaklık, gamma 1/2.2.
- **Kodlama:** PNG (zlib seviye 1), CPU üzerinde. H.264 **kullanılmadı**.
- **Aktarma:** kart üzerindeki HTTP sunucusu, Ethernet.
- **Çözme:** tarayıcının kendi PNG çözücüsü; sayfa her kare yüklenince yenisini ister.
- **Başarım:** ilk karede işleme 1,96 sn. Kare hızı ayrıca ölçülmedi.
