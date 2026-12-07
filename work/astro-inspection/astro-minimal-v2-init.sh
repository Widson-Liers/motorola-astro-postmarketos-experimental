#!/bin/busybox sh
# Minimal diagnostic. USB serial transmits markers only; no login or commands.
BB=/bin/busybox
export PATH=/bin
$BB mount -t proc proc /proc
$BB mount -t sysfs sysfs /sys
if ! $BB mount -t devtmpfs devtmpfs /dev; then
    $BB mount -t tmpfs -o mode=0755 tmpfs /dev
fi
for node in 'console 5 1' 'null 1 3' 'kmsg 1 11'; do
    set -- $node
    [ -c "/dev/$1" ] || $BB mknod "/dev/$1" c "$2" "$3"
done
$BB mount -t tmpfs -o mode=0755 tmpfs /run
log() { echo "$*" >> /run/astro-v2.log; echo "astro-v2: $*" > /dev/kmsg; }
log USERSPACE_STARTED
echo /bin/mdev > /proc/sys/kernel/hotplug
$BB mdev -s

# A working userspace returns automatically to Android after two minutes.
( $BB sleep 120; $BB reboot -f ) &
for disk in /dev/mmcblk[0-9] /dev/mmcblk[0-9]p* /dev/sd? /dev/sd?[0-9]*; do
    [ -b "$disk" ] && $BB blockdev --setro "$disk"
done
log DISKS_NOT_MOUNTED

setup_marker() {
    $BB mkdir -p /sys/kernel/config || return 1
    $BB mount -t configfs configfs /sys/kernel/config || return 1
    gadget=/sys/kernel/config/usb_gadget/astro_v2
    $BB mkdir -p "$gadget" || return 1
    cd "$gadget" || return 1
    echo 0x1d6b > idVendor || return 1
    echo 0x0104 > idProduct || return 1
    echo 0x0200 > bcdUSB || return 1
    echo 0x0200 > bcdDevice || return 1
    echo 0xef > bDeviceClass || return 1
    echo 0x02 > bDeviceSubClass || return 1
    echo 0x01 > bDeviceProtocol || return 1
    $BB mkdir -p strings/0x409 configs/c.1/strings/0x409 functions/acm.GS0 || return 1
    echo astro-diag-v2 > strings/0x409/serialnumber || return 1
    echo 'Experimental Linux' > strings/0x409/manufacturer || return 1
    echo 'Astro serial diagnostic v2' > strings/0x409/product || return 1
    echo 'Serial diagnostic markers' > configs/c.1/strings/0x409/configuration || return 1
    echo 100 > configs/c.1/MaxPower || return 1
    $BB ln -s ../../functions/acm.GS0 configs/c.1/acm.GS0 || return 1
    controller=
    for attempt in $($BB seq 1 30); do
        for candidate in /sys/class/udc/*; do
            if [ -e "$candidate" ]; then controller=${candidate##*/}; break; fi
        done
        [ -n "$controller" ] && break
        $BB sleep 1
    done
    [ -n "$controller" ] || { log NO_UDC; return 1; }
    echo "$controller" > UDC || return 1
    $BB mdev -s
    [ -c /dev/ttyGS0 ] || { log NO_SERIAL_NODE; return 1; }
    log SERIAL_CONFIGURED
    (
        while :; do
            echo ASTRO_DIAG_V2_USERSPACE_ALIVE
            $BB uname -r
            $BB cat /run/astro-v2.log
            $BB sleep 3
        done
    ) > /dev/ttyGS0 2>/run/serial-error.log &
}
setup_marker || log SERIAL_SETUP_FAILED
cd /
while :; do $BB sleep 5; done
