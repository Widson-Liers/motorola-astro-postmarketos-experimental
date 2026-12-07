#!/bin/sh
set -u
inspection_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
make -C /home/USER/nura/kernel-astro \
    O=/home/USER/nura/kernel-build-astro ARCH=arm64 \
    CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc \
    PYTHON=python3 -j2 init/main.o \
    > "$inspection_dir/compile-smoke.log" 2>&1
result=$?
tail -60 "$inspection_dir/compile-smoke.log"
exit "$result"
