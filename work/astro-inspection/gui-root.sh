#!/bin/sh
set -eu
base=/home/USER/nura/diagnostic/rootfs
root=$(mktemp -d /home/USER/nura/gui-root.XXXXXX)
cp -a "$(cat /home/USER/nura/services-root-path)/." "$root/"
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$root" --keys-dir "$root/etc/apk/keys" --repositories-file "$root/etc/apk/repositories" --no-scripts add xorg-server xf86-video-fbdev xf86-input-evdev openbox xterm matchbox-keyboard font-dejavu font-misc-misc xrandr
printf '%s\n' "$root" > /home/USER/nura/gui-root-path
