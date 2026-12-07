#!/busybox sh
# Forensic RAM environment: never mounts internal or removable storage.
set -eu
/busybox mount -t proc proc /proc
/busybox mount -t sysfs sysfs /sys
/busybox mount -t tmpfs tmpfs /dev
/busybox mknod -m 666 /dev/null c 1 3
/busybox mknod /dev/kmsg c 1 11
/busybox --install -s /bin
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
mkdir -p /dev/pts /dev/shm /run /tmp /config
chmod 1777 /tmp /dev/shm
exec >/run/audit-init.txt 2>&1
fail() {
    echo "Audit setup stopped at safety check, exit=$?" >/dev/kmsg
    sleep 10
    reboot -f
}
trap fail EXIT
# A failed connection returns to Android after three minutes. Connected audit
# gets a fixed thirty-minute ceiling; neither timer modifies any boot slot.
( exec 3>/proc/sysrq-trigger; sleep 180; [ -f /run/audit-connected ] || echo b >&3 ) &
( exec 3>/proc/sysrq-trigger; sleep 1800; echo b >&3 ) &
mount -t devpts devpts /dev/pts
for attempt in $(seq 1 30); do
    mdev -s
    [ ! -b /dev/mmcblk0p78 ] || break
    sleep 1
done
test -b /dev/mmcblk0p78
grep -qx PARTNAME=userdata /sys/class/block/mmcblk0p78/uevent
for device in /dev/mmcblk*; do
    [ -b "$device" ] || continue
    case "$device" in *rpmb) continue;; esac
    blockdev --setro "$device"
    test "$(blockdev --getro "$device")" = 1
done
echo 'All enumerated MMC devices locked read-only; no storage mounted'
cat /proc/mounts
sh /audit-usb.sh ativar
echo 'Read-only audit USB ready'
trap - EXIT
while :; do sleep 30; done
