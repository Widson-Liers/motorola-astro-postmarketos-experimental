#!/bin/sh
set -eu
root=$(mktemp -d /home/USER/nura/services-root.XXXXXX)
base=/home/USER/nura/diagnostic/rootfs
mkdir -p "$root/etc/apk/keys"
cp "$base"/etc/apk/keys/* /home/USER/nura/pmaports/main/postmarketos-keys/*.pub "$root/etc/apk/keys/"
cp "$base/etc/apk/repositories" "$root/etc/apk/"
echo https://mirror.postmarketos.org/postmarketos/v25.12 >> "$root/etc/apk/repositories"
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$root" --initdb --arch aarch64 --keys-dir "$root/etc/apk/keys" --repositories-file "$root/etc/apk/repositories" --no-scripts add busybox alpine-baselayout openrc postmarketos-release postmarketos-baselayout
printf '%s\n' "$root" >/home/USER/nura/services-root-path
