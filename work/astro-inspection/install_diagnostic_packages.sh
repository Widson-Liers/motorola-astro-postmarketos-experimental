#!/bin/sh
set -eu
root=/home/USER/nura/diagnostic/rootfs
qemu-aarch64 -L "$root" "$root/sbin/apk" --root "$root" \
    --repositories-file "$root/etc/apk/repositories" --no-scripts add dropbear
qemu-aarch64 -L "$root" "$root/sbin/apk" --root "$root" info -v
