#!/bin/bash
set -euo pipefail
p=$(cd "$(dirname "$0")" && pwd)
out=$(cd "$p/../.." && pwd)/outputs/postmarketos-xfce-nativo
mkdir -p "$out"
d=$(mktemp -d /home/USER/nura/native-xfce.XXXXXX)
root="$d/root"
mkdir "$root"
cp -a "$(cat /home/USER/nura/android-xfce-root-path)/." "$root/"
install -m755 "$p/native-xfce-init.sh" "$root/init"
# Include the input driver for the panel, already downloaded from the signed repository.
gui=$(cat /home/USER/nura/gui-root-path)
base=/home/USER/nura/diagnostic/rootfs
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$root" --repositories-file "$root/etc/apk/repositories" --keys-dir "$root/etc/apk/keys" --no-scripts add xf86-input-evdev
mkdir -p "$root"/{proc,sys,dev,run,tmp}
qemu-aarch64 -L "$root" "$root/bin/busybox" sh -n "$root/init"
for file in usr/bin/xfce4-session usr/libexec/Xorg usr/lib/xorg/modules/drivers/modesetting_drv.so; do test -s "$root/$file"; done
(cd "$root"; find . -xdev -print0 | cpio --null -o -H newc --quiet | pigz -p 2 -3 > "$d/ramdisk.gz")
gzip -t "$d/ramdisk.gz"
tools="$p/aosp-tools"
header=$(python3 "$tools/unpack_bootimg.py" --boot_img /home/USER/nura/stock-firmware-astro/recovery.img --out "$d/parts")
cmdline=$(sed -n 's/^command line args: //p' <<<"$header")
image="$out/astro-xfce-ram.img"
# Keep the large ramdisk beyond the kernel and DTB regions.
python3 "$tools/mkbootimg.py" --kernel "$d/parts/kernel" --dtb "$d/parts/dtb" --recovery_dtbo "$d/parts/recovery_dtbo" --ramdisk "$d/ramdisk.gz" --header_version 2 --pagesize 4096 --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x04000000 --second_offset 0 --tags_offset 0x100 --dtb_offset 0x01f00000 --os_version 11.0.0 --os_patch_level 2022-06 --cmdline "$cmdline" --output "$image"
size=$(stat -c %s "$image")
rounded=$(( (size+1048576+1048575)/1048576*1048576 ))
test "$rounded" -le 805306368
python3 "$tools/avbtool.py" add_hash_footer --image "$image" --partition_size "$rounded" --partition_name recovery --algorithm NONE
python3 "$tools/unpack_bootimg.py" --boot_img "$image" --out "$d/check" > "$out/header.txt"
for name in kernel dtb recovery_dtbo; do cmp "$d/parts/$name" "$d/check/$name"; done
cmp "$d/ramdisk.gz" "$d/check/ramdisk"
(cd "$out"; sha256sum astro-xfce-ram.img > SHA256SUMS; cat SHA256SUMS)
stat -c 'Bytes: %s' "$image"
