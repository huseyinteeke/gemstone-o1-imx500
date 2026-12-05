#!/usr/bin/env bash
# Kartta, once kernel/derle.sh ciktisi (.ko) kernel/ altina konduktan sonra:  sudo bash kur.sh && sudo reboot
set -Eeuo pipefail
cd "$(dirname -- "${BASH_SOURCE[0]}")"
KO=kernel/spi-rp2040-gpio-bridge.ko
N=k3-am67a-t3-gem-o1-csi0-imx500
[[ -f $KO ]] || { echo "HATA: $KO yok"; exit 1; }
[[ "$(modinfo -F vermagic $KO)" == "$(uname -r) "* ]] || { echo "HATA: modul surumu uymuyor"; exit 1; }
modinfo imx500 >/dev/null || { echo "HATA: imx500 surucusu kurulu degil"; exit 1; }
dtc -@ -I dts -O dtb -o /tmp/$N.dtbo overlay/$N.dts
[[ ! -f /boot/overlays/$N.dtbo || -f /boot/overlays/$N.dtbo.bak ]] || cp /boot/overlays/$N.dtbo /boot/overlays/$N.dtbo.bak
install -D -m 644 $KO /lib/modules/$(uname -r)/extra/$(basename $KO)
depmod -a
cp /tmp/$N.dtbo /boot/overlays/
sync
grep -q "$N.dtbo" /boot/uEnv.txt || echo "UYARI: $N.dtbo dosyasini /boot/uEnv.txt overlays= satirina ekle"
echo TAMAM
