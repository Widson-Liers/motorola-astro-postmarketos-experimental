#!/bin/sh
set -eu
kernel_build=/home/USER/nura/kernel-build-astro
stage_dir=/home/USER/nura/staging-kernel-astro
make -C /home/USER/nura/kernel-astro O="$kernel_build" ARCH=arm64 \
    CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc \
    DTC_EXT=/usr/bin/dtc PYTHON=python3 INSTALL_MOD_PATH="$stage_dir" modules_install
find "$stage_dir" -type f -name '*.ko' -exec modinfo -F signer {} \;
