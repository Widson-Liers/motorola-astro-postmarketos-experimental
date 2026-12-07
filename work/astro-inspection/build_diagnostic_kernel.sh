#!/bin/sh
set -u
inspection_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
kernel_dir=/home/USER/nura/kernel-astro
build_dir=/home/USER/nura/kernel-build-astro
cd "$kernel_dir"
sh scripts/kconfig/merge_config.sh -m -O "$build_dir" \
    "$inspection_dir/kernel-nura-resolved.config" "$inspection_dir/diagnostic.fragment" || exit 1
make O="$build_dir" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 olddefconfig || exit 1
make O="$build_dir" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 -j2 Image.gz dtbs \
    > "$inspection_dir/build-diagnostic-kernel.log" 2>&1
result=$?
printf '%s\n' "$result" > "$inspection_dir/build-diagnostic-kernel.exit"
tail -25 "$inspection_dir/build-diagnostic-kernel.log"
exit "$result"
