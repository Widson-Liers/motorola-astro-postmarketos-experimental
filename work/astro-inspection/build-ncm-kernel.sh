#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
out="$PWD/outputs/instalacao-astro/ncm-signature-fix"
mkdir -p "$out"
printf '%s\n' running > "$out/kernel-build.exit"
set +e
make -C /home/USER/nura/kernel-src-ncm-signature O=/home/USER/nura/kernel-build-ncm-signature ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 KERNELRELEASE=4.9.227-perf+ -j4 Image.gz modules > "$out/kernel-build.log" 2>&1
result=$?
printf '%s\n' "$result" > "$out/kernel-build.exit"
tail -n 12 "$out/kernel-build.log"
exit "$result"
