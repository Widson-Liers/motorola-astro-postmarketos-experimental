#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:?Usage: build-kernel-public.sh NEW_BUILD_DIRECTORY}
test ! -e "$dest" || { echo "Choose a new directory" >&2; exit 1; }
mkdir -p "$dest"
git clone --filter=blob:none --no-checkout https://github.com/MotorolaMobilityLLC/kernel-msm.git "$dest/src"
git -C "$dest/src" checkout 5f40e7777c3bd6a0106bd8b67f91b27d0c3f18e5
git -C "$dest/src" apply --check "$repo/kernel/complete-source.patch"
git -C "$dest/src" apply "$repo/kernel/complete-source.patch"
mkdir "$dest/out"
cp "$repo/kernel/kernel.config" "$dest/out/.config"
dest=$(cd "$dest" && pwd)
make -C "$dest/src" O="$dest/out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 KERNELRELEASE=4.9.227-perf+ olddefconfig
make -C "$dest/src" O="$dest/out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 KERNELRELEASE=4.9.227-perf+ -j"${JOBS:-4}" Image.gz modules
echo "Build finished. No phone operations performed; boot compatibility NOT established."
