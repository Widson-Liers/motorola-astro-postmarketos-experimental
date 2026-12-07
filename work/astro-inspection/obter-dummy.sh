set -eu
root=$(echo /home/USER/nura/native-xfce.*/root)
base=/home/USER/nura/diagnostic/rootfs
qemu-aarch64 -L "$base" "$base/sbin/apk" --root "$root" --no-scripts add xf86-video-dummy
cp "$root/usr/lib/xorg/modules/drivers/dummy_drv.so" work/astro-inspection/xfce-partes/
