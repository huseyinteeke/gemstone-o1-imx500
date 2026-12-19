#!/usr/bin/env bash
# DENEYSEL: IMX500 -> donanim ISP -> Wave5 H.264 -> MPEG-TS/TCP :5000
#   MOD=10 (varsayilan): 4056x3040 ~10 fps | MOD=30: 2024x1520 ~30 fps (sudo MOD=30 bash ...)
#   sudo bash araclar/isp-yayin.sh <dinlenecek-IP> [pozlama 8-4135] [kazanc-kodu 0-978]
#   PC: ffplay -fflags nobuffer -flags low_delay tcp://<IP>:5000
# Olcekleyici bilerek yok: tiovxmultiscaler 4056 genisligindeki girisi bozuyor.
# Renk yesil (IMX500 icin DCC ayari yok), otomatik pozlama yok. Yayin sifresizdir.
set -Eeuo pipefail
[[ $EUID -eq 0 ]] || { echo "HATA: sudo ile calistir (tiovx root ister)"; exit 1; }
IP="${1:-127.0.0.1}"; POZ="${2:-4135}"; KOD="${3:-550}"
case "${MOD:-10}" in
	10) W=4056; H=3040 ;;
	30) W=2024; H=1520 ;;
	*) echo "HATA: MOD=10 ya da 30"; exit 1 ;;
esac
set +u; source /opt/t3-edgeai-env >/dev/null; set -u

bul() { for d in /sys/class/video4linux/*; do grep -q -- "$1" "$d/name" && { echo "/dev/${d##*/}"; return; }; done; return 1; }
SENSOR=$(bul imx500); VIDEO=$(bul 'ticsi2rx context 0') || { echo "HATA: kamera bulunamadi"; exit 1; }

F="[fmt:SRGGB10_1X10/${W}x$H field:none]"
for e in "'$(cat /sys/class/video4linux/${SENSOR##*/}/name)':0" "'cdns_csi2rx.30101000.csi-bridge':0" "'30102000.ticsi2rx':0"; do
	media-ctl -d /dev/media0 -V "$e $F"
done
# once vblank: pozlama ust siniri ona bagli (30 fps modunda ~2630, fazlasi kirpilir)
v4l2-ctl -d "$SENSOR" --set-ctrl vertical_blanking=1117
v4l2-ctl -d "$SENSOR" --set-ctrl "exposure=$POZ,analogue_gain=$KOD"

# -e yok: kapanista EOS beklerken hat takiliyor
D=/opt/imaging/imx219/linear   # odunc ayar
echo "yayin: tcp://$IP:5000  (Ctrl+C ile durur)"
exec gst-launch-1.0 \
	v4l2src device="$VIDEO" io-mode=5 ! queue max-size-buffers=2 leaky=downstream ! \
	video/x-bayer,width="$W",height="$H",format=rggb10 ! \
	tiovxisp sensor-name=SENSOR_SONY_IMX219_RPI format-msb=9 \
		dcc-isp-file=$D/dcc_viss_10b_1640x1232.bin sink_0::dcc-2a-file=$D/dcc_2a_10b_1640x1232.bin ! \
	video/x-raw,format=NV12 ! queue max-size-buffers=2 ! videoconvert ! \
	v4l2h264enc extra-controls="controls,video_bitrate=16000000,video_gop_size=10,frame_level_rate_control_enable=1,prepend_sps_and_pps_to_idr=1" ! \
	h264parse config-interval=-1 ! mpegtsmux alignment=7 ! \
	tcpserversink host="$IP" port=5000 sync=false recover-policy=keyframe sync-method=latest-keyframe
