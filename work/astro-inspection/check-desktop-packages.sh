#!/bin/sh
set -eu
base=/home/USER/nura/diagnostic/rootfs
root=$(cat /home/USER/nura/services-root-path)
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$root" --repositories-file "$root/etc/apk/repositories" --keys-dir "$root/etc/apk/keys" --simulate add postmarketos-base postmarketos-base-openrc postmarketos-ui-xfce4
