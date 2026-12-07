#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
out="$PWD/outputs/instalacao-astro/maintenance"
mkdir -p "$out/runtime" "$out/keys"
chmod 700 "$out/keys"
if [ ! -f "$out/keys/id_ed25519" ]; then
    ssh-keygen -q -t ed25519 -N '' -f "$out/keys/id_ed25519"
fi
base=/home/USER/nura/diagnostic/rootfs
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$out/runtime" --arch aarch64 --initdb --no-scripts --keys-dir /home/USER/nura/native-xfce.NAJLKp/root/etc/apk/keys --repository https://dl-cdn.alpinelinux.org/alpine/v3.23/main add dropbear busybox-extras
if [ ! -f "$out/keys/host_ed25519" ]; then
    qemu-aarch64 -L "$out/runtime" "$out/runtime/usr/bin/dropbearkey" -t ed25519 -f "$out/keys/host_ed25519" >/dev/null
fi
qemu-aarch64 -L "$out/runtime" "$out/runtime/usr/bin/dropbearkey" -y -f "$out/keys/host_ed25519" | awk '/^ssh-ed25519 / {print "[172.16.42.1]:2222 " $0}' > "$out/keys/known_hosts"
tar -czf "$out/runtime.tar.gz" -C "$out/runtime" .
