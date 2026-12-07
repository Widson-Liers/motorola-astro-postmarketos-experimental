#!/bin/sh
set -eu
inspection_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
kernel_dir=/home/USER/nura/kernel-astro
build_dir=/home/USER/nura/kernel-build-astro
mkdir -p "$build_dir"
cd "$kernel_dir"
sh scripts/kconfig/merge_config.sh -m -O "$build_dir" \
    "$inspection_dir/kernel.config" "$inspection_dir/nura-required.fragment"
make O="$build_dir" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
cp "$build_dir/.config" "$inspection_dir/kernel-nura-resolved.config"
