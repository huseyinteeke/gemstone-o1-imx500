#!/usr/bin/env bash
# WSL / Ubuntu x86_64 uzerinde:  bash derle.sh
set -Eeuo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
K="${K:-$HOME/t3-linux}"
KREV=53c028f880c20d76b8f313e1b55a094bcfc8deec
KREL=6.12.24-ti

sudo apt-get update
sudo apt-get install -y gcc-aarch64-linux-gnu flex bison bc libssl-dev libelf-dev make git kmod

if [[ ! -f "$K/Makefile" ]]; then
	mkdir -p "$K"; git -C "$K" init -q
	git -C "$K" fetch --depth 1 https://github.com/t3gemstone/linux.git "$KREV"
	git -C "$K" checkout -q FETCH_HEAD
fi
zcat "$HERE/config.gz" > "$K/.config"
touch "$K/.scmversion"
MK=(make -C "$K" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-)
"${MK[@]}" olddefconfig >/dev/null
LV=()
REL="$("${MK[@]}" -s --no-print-directory kernelrelease)"
if [[ "$REL" != "$KREL" ]]; then
	LV=(LOCALVERSION=-ti)
	REL="$("${MK[@]}" "${LV[@]}" -s --no-print-directory kernelrelease)"
fi
[[ "$REL" == "$KREL" ]] || { echo "HATA: surum $REL, beklenen $KREL"; exit 1; }
"${MK[@]}" "${LV[@]}" -j"$(nproc)" modules_prepare
# WSL'de /mnt/c altinda derlemek sorun cikarabilir: ev dizininde derle
B="$(mktemp -d)"; cp "$HERE/Makefile" "$HERE/spi-rp2040-gpio-bridge.c" "$B/"
"${MK[@]}" "${LV[@]}" KBUILD_MODPOST_WARN=1 M="$B" modules
cp "$B/spi-rp2040-gpio-bridge.ko" "$HERE/"
modinfo "$HERE/spi-rp2040-gpio-bridge.ko" | grep -E 'vermagic|alias'
echo "TAMAM: $HERE/spi-rp2040-gpio-bridge.ko"
