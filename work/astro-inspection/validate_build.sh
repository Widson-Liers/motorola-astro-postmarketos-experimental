#!/bin/sh
set -eu
kernel_build=/home/USER/nura/kernel-build-astro
stock_dir=/home/USER/nura/stock-firmware-astro
inspection_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$stock_dir/merged-dtb"
gzip -t "$kernel_build/arch/arm64/boot/Image.gz"
aarch64-linux-gnu-readelf -h "$kernel_build/vmlinux" | head -18
fdtoverlay -i "$stock_dir/unpacked-boot/dtb" \
    -o "$stock_dir/merged-dtb/stock-dvt1a.dtb" "$stock_dir/dtbo-entries/1.dtbo"
fdtoverlay -i "$kernel_build/arch/arm64/boot/dts/qcom/sdm710-astro-base.dtb" \
    -o "$stock_dir/merged-dtb/compiled-dvt1a.dtb" \
    "$kernel_build/arch/arm64/boot/dts/qcom/sdm710-astro-dvt1a-overlay.dtbo"
for name in stock-dvt1a compiled-dvt1a; do
    echo "$name"
    fdtget -t s "$stock_dir/merged-dtb/$name.dtb" / model
    fdtget -t x "$stock_dir/merged-dtb/$name.dtb" / qcom,board-id
done
sha256sum "$kernel_build/arch/arm64/boot/Image.gz" \
    "$kernel_build/arch/arm64/boot/dts/qcom/sdm710-astro-base.dtb" \
    "$kernel_build/arch/arm64/boot/dts/qcom/sdm710-astro-dvt1a-overlay.dtbo"
echo 'Compiled modules:'
find "$kernel_build" -type f -name '*.ko' | sort
git -C /home/USER/nura/kernel-astro status --short
