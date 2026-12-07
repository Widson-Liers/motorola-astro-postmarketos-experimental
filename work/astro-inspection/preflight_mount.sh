#!/bin/sh
set -eu
preflight_dir=/home/USER/nura/preflight
image_path="$preflight_dir/loop-test.ext4"
mount_path="$preflight_dir/mnt"
mkdir -p "$mount_path"
if [ -e "$image_path" ]; then
    echo 'Refusing to overwrite an existing test image' >&2
    exit 1
fi
truncate -s 32M "$image_path"
mkfs.ext4 -q -F "$image_path"
trap 'umount "$mount_path" 2>/dev/null || true' EXIT
mount -o loop "$image_path" "$mount_path"
printf 'WSL loop mount verified\n' > "$mount_path/preflight.txt"
cat "$mount_path/preflight.txt"
findmnt -no SOURCE,FSTYPE,TARGET "$mount_path"
umount "$mount_path"
trap - EXIT
echo 'Test image unmounted successfully; no physical disk accessed.'
