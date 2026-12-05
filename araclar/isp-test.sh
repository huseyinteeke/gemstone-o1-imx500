#!/usr/bin/env bash
# DENEYSEL: donanim ISP (tiovxisp) -> olcekleme -> Wave5 H.264. IMX500 icin DCC ayari yok,
# IMX219 ayari odunc kullanilir (renkler bozuk olabilir). Kullanim:  sudo bash araclar/isp-test.sh
set -uo pipefail
[[ $EUID -eq 0 ]] || { echo "HATA: sudo ile calistir (tiovx root ister)"; exit 1; }
REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CIKTI="$REPO/isp-cikti"; mkdir -p "$CIKTI"
source /opt/t3-edgeai-env >/dev/null

bul() { for d in /sys/class/video4linux/*; do grep -q -- "$1" "$d/name" && { echo "/dev/${d##*/}"; return; }; done; }
SENSOR=$(bul imx500); VIDEO=$(bul 'ticsi2rx context 0')
[[ -n $SENSOR && -n $VIDEO ]] || { echo "HATA: kamera bulunamadi"; exit 1; }

F='[fmt:SRGGB10_1X10/4056x3040 field:none]'
for e in "'$(cat /sys/class/video4linux/${SENSOR##*/}/name)':0" "'cdns_csi2rx.30101000.csi-bridge':0" "'30102000.ticsi2rx':0"; do
	media-ctl -d /dev/media0 -V "$e $F" || exit 1
done
# karanlik oda degerleri (yayin.py'nin otomatik pozlamasi bunlara yakinsadi)
v4l2-ctl -d "$SENSOR" --set-ctrl exposure=4135,analogue_gain=550

gst-inspect-1.0 tiovxisp > "$CIKTI/tiovxisp-ozellikler.txt" 2>&1

D=/opt/imaging/imx219/linear
SRC="v4l2src device=$VIDEO io-mode=5 num-buffers=40 ! queue ! video/x-bayer,width=4056,height=3040,format=rggb10"
ISP="tiovxisp sensor-name=SENSOR_SONY_IMX219_RPI format-msb=9"
A="dcc-isp-file=$D/dcc_viss_10b_1640x1232.bin sink_0::dcc-2a-file=$D/dcc_2a_10b_1640x1232.bin"
B="dcc-isp-file=$D/dcc_viss_10b_1920x1080.bin sink_0::dcc-2a-file=$D/dcc_2a_10b_1920x1080.bin"

# dene <ad> <isp-ozellikleri> <ardindan-gelen-hat...>
dene() {
	local ad=$1 ozellik=$2; shift 2
	echo "== $ad"
	local TIMEFORMAT='sure=%R sn, cpu user=%U sys=%S'
	{ time timeout -s INT 60 gst-launch-1.0 -e $SRC ! $ISP $ozellik ! video/x-raw,format=NV12 ! "$@" > "$CIKTI/$ad.log" 2>&1; } 2> "$CIKTI/$ad.sure"
	echo "cikis=$? $(cat "$CIKTI/$ad.sure")" | tee -a "$CIKTI/$ad.log"
	grep -m3 -E '^ERROR|VX_ZONE_ERROR' "$CIKTI/$ad.log"
}
# ISP'nin ham ciktisi (olcekleyici ve kodlayici yok): son kare NV12 olarak kalir
ham() { dene "$1" "$2" multifilesink location="$CIKTI/$1.nv12"; }

# Bulgu: ISP ham ciktisi temiz, tiovxmultiscaler (MSC) ciktisi cizgili (h, i denemeleri).
gst-inspect-1.0 tiovxmultiscaler > "$CIKTI/msc-ozellikler.txt" 2>&1

# m: olcekleyicisiz, tam cozunurlukte H.264
dene m-tam "$A" queue ! videoconvert ! v4l2h264enc ! h264parse ! filesink location="$CIKTI/m-tam.h264"
# n: MSC olceklemeden yalnizca kirpiyor
dene n-msc-kirp "$A" queue ! tiovxmultiscaler src_0::roi-startx=1068 src_0::roi-starty=800 src_0::roi-width=1920 src_0::roi-height=1440 ! video/x-raw,width=1920,height=1440 ! multifilesink location="$CIKTI/n-msc-kirp.nv12"

chown -R "${SUDO_USER:-root}:" "$CIKTI"
ls -l "$CIKTI"
echo "TAMAM: sonuclar $CIKTI"
