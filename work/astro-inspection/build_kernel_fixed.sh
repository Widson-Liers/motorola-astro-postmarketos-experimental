#!/bin/sh
set -u
inspection_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
make -C /home/USER/nura/kernel-astro \
    O=/home/USER/nura/kernel-build-astro ARCH=arm64 \
    CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc \
    DTC_EXT=/usr/bin/dtc PYTHON=python3 -j2 Image.gz dtbs modules \
    > "$inspection_dir/build-kernel-fixed.log" 2>&1
result=$?
printf '%s\n' "$result" > "$inspection_dir/build-kernel-fixed.exit"
tail -70 "$inspection_dir/build-kernel-fixed.log"
exit "$result"
