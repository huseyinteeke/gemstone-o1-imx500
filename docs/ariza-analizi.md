# Kamera neden çalışmıyordu?

## Belirti
```
imx500 5-001a: Error reading reg 0x0016: -121
imx500 5-001a: failed to read chip id 500, with error -121
```
`i2cdetect -y -r 5` boştu.

## Elenenler
- Firmware, `imx500.ko`, `uEnv.txt` kaydı: yerindeydi.
- I2C hattı (`main_i2c2`) ve enable pini (`mcu_gpio0` 15): T3 `camera-isp-sdk` içindeki `csi0.h` ile aynıydı.

## Dönüm noktası
Kablo yeniden takıldıktan sonra, enable pini HIGH tutulurken hatta **0x40** göründü (önceki taramalarda yoktu):
```bash
sudo gpioset --mode=time --sec=8 gpiochip1 15=1 &
sleep 3; sudo i2cdetect -y -r 5
```
0x40, kameranın üzerindeki **RP2040** köprüsüdür. Sensörün saati (RP2040 GPIO21) ve reset'i
(GPIO20) ondan açılır; model firmware'i de onun SPI köprüsünden yüklenir.

## Kanıt (sürücü yazmadan, elle)
```bash
x(){ sudo i2ctransfer -y 5 "$@"; }     # enable pini HIGH iken
x w10@0x40 0x81 0x0b 0x00 0x00 0x00 0x20 0x00 0x00 0x00 0x10   # GPIO21=1, GPIO20=0
x w10@0x40 0x81 0x0c 0x00 0x00 0x00 0x30 0xff 0xff 0xff 0xcf   # ikisi cikis
x w10@0x40 0x81 0x0b 0x00 0x00 0x00 0x10 0x00 0x00 0x00 0x00   # GPIO20=1
x w2@0x1a 0x00 0x16 r2                                          # -> 0x05 0x00
```

## Kök neden
Overlay yalnızca sensörü tanımlıyordu; RP2040 köprüsü yoktu, çekirdekte sürücüsü de yoktu.
(İlk kablo takılışında fiziksel bir sorun da olması muhtemel: 0x40 o zaman görünmüyordu.)

## Değişiklikler
| Değişiklik | Neden |
|---|---|
| `spi-rp2040-gpio-bridge.ko` derlendi | RP2040'ın GPIO ve SPI köprüsü |
| Overlay: `spi@40` düğümü | Köprüyü tanıtmak |
| Overlay: `regulator-fixed` (CAM_GPIO, 300 ms) | Modül beslemesi ve açılış beklemesi |
| Overlay: `gpio-gate-clock` (RP2040 GPIO21) | Sensör saati |
| Overlay: `reset-gpios`/`led-gpios` → RP2040 20/19 | Reset kartta değil köprüde |
| Overlay: `spi = <&spi_bridgedev0>` | Firmware yükleme yolu |
| Overlay: `clock-noncontinuous` | Raspberry Pi overlay'iyle aynı CSI ayarı |

Eski overlay: [`overlay/eski-calismayan.dts.txt`](../overlay/eski-calismayan.dts.txt)
