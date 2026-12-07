#!/busybox sh
set -eu
B=/busybox
record=
last_stage=before-proc
fail() {
    result=$?
    trap - EXIT
    if [ -n "${record:-}" ] && [ -d "$record" ]; then
        echo "init stopped: exit=$result stage=$last_stage" >> "$record/status.txt"
        $B dmesg > "$record/kernel.txt" 2>&1 || true
        $B sync
    fi
    $B sleep 6
    $B reboot -f
}
trap fail EXIT
$B mount -t proc proc /proc
$B mount -t tmpfs tmpfs /dev
$B mknod -m 666 /dev/null c 1 3
$B mknod /dev/kmsg c 1 11
# This child holds the reboot handle across switch_root, including failed starts.
( exec 3>/proc/sysrq-trigger; $B sleep 180; echo b >&3 ) </dev/null &
export ASTRO_WATCHDOG_PID=$!
$B mount -t sysfs sysfs /sys
stage() {
    last_stage="$*"
    echo "<3>astro-native: $*" > /dev/kmsg
    if [ -n "${record:-}" ]; then echo "$*" >> "$record/status.txt"; fi
}
stage "initializing"
$B mount -t tmpfs tmpfs /tmp
$B mkdir -p /tmp/bin /tmp/data /tmp/base /tmp/ram /tmp/linux
$B --install -s /tmp/bin
export PATH=/tmp/bin
mdev -s
if [ -f /astro-mount-record.sh ]; then
    . /astro-mount-record.sh
fi
mkdir -p /dev/graphics /dev/input
node() {
    id=$(cat "$1/dev")
    [ -c "$2" ] || mknod "$2" c "${id%:*}" "${id#*:}"
}
for i in $(seq 1 20); do [ -b /dev/mmcblk0p78 ] && break; mdev -s; sleep 1; done
grep -qx PARTNAME=userdata /sys/class/block/mmcblk0p78/uevent
mount -t f2fs -o ro,norecovery /dev/mmcblk0p78 /tmp/data
loop=/dev/loop0
[ -b "$loop" ] || mknod "$loop" b 7 0
losetup -r "$loop" /tmp/data/pmos-astro/postmarketos.ext4
mount -t ext4 -o ro,noload "$loop" /tmp/base
grep -qx 'ID="postmarketos"' /tmp/base/etc/os-release
mount -t tmpfs -o size=384m tmpfs /tmp/ram
mkdir /tmp/ram/upper /tmp/ram/work
r=/tmp/linux
mount -t overlay overlay -o lowerdir=/tmp/base,upperdir=/tmp/ram/upper,workdir=/tmp/ram/work "$r"
stage "postmarketOS root mounted"
if [ -f /astro-modesetting.so ]; then
    driver="$r/usr/lib/xorg/modules/drivers/modesetting_drv.so"
    cp /astro-modesetting.so "$driver"
    stage "RAM driver $(sha256sum "$driver")"
fi
echo /vendor/firmware > /sys/module/firmware_class/parameters/path
if grep -q 'dsi_hlt_hx83102d_video_display' /proc/cmdline; then
    fw=/vendor/firmware
    test -s "$fw/hlt_Himax_firmware.bin"
    [ -e "$fw/Himax_firmware.bin" ] || ln -s hlt_Himax_firmware.bin "$fw/Himax_firmware.bin"
    stage "Himax firmware available under supplier and fallback names"
fi
for module in himax_v2_mmi_hx83102d himax_v2_mmi nova_0flash_mmi; do
    if message=$(insmod "/vendor/lib/modules/1.1/$module.ko" 2>&1); then
        stage "loaded $module"
    else
        stage "insmod $module: $message"
    fi
done
for i in $(seq 1 15); do [ -r /sys/class/drm/card0/dev ] && break; sleep 1; done
mdev -s
if [ -r /sys/class/graphics/fb0/dev ]; then
    node /sys/class/graphics/fb0 /dev/graphics/fb0
fi
mkdir -p /dev/dri
for device in /sys/class/drm/card[0-9]* /sys/class/drm/renderD* /sys/class/drm/controlD*; do
    [ -r "$device/dev" ] || continue
    node "$device" "/dev/dri/${device##*/}"
done
test -c /dev/dri/card0
stage "DRM device ready"
mkdir -p "$r"/run "$r"/tmp "$r"/proc "$r"/sys "$r"/dev
# Keep the touchscreen firmware accessible to the kernel after switch_root.
mkdir -p "$r/vendor/firmware"
cp -a /vendor/firmware/. "$r/vendor/firmware/"
mount -t tmpfs tmpfs "$r/run"
if [ -f /astro-stack.tar ] || [ -f /astro-sd-kit.sha256 ]; then
    mkdir "$r/run/astro-stack"
    kit=/astro-stack.tar
    if [ -f /astro-sd-kit.sha256 ]; then
        mkdir "$r/run/astro-record"
        mount -o bind "$record" "$r/run/astro-record"
        cp "$sd/ASTRODIAG/stack.tar" "$r/run/stack.tar"
        (cd "$r/run" && sha256sum -c /astro-sd-kit.sha256)
        kit="$r/run/stack.tar"
    fi
    tar -xf "$kit" -C "$r/run/astro-stack"
    if [ "$kit" = "$r/run/stack.tar" ]; then rm "$kit"; fi
    cp /astro-xorg-stack "$r/run/astro-stack/launch"
    chmod 755 "$r/run/astro-stack/launch"
fi
mount -t tmpfs -o mode=1777 tmpfs "$r/tmp"
cp /astro-native-session "$r/run/astro-native-session"
chmod 755 "$r/run/astro-native-session"
# switch_root discards the initial filesystem. Carry every session dependency.
cp /astro-capturar-toque.py "$r/astro-capturar-toque.py"
cp /astro-firmware-loader.py "$r/astro-firmware-loader.py"
cp /astro-buttons.py "$r/astro-buttons.py"
cp /astro-himax-firmware.sha256 "$r/astro-himax-firmware.sha256"
if [ -f /astro-maintenance.sh ]; then
    for dependency in astro-maintenance.sh astro-usb-repair.sh astro-maint-watchdog.py astro-maint-runtime.tar.gz astro-maint-authorized.pub astro-maint-host-key; do
        test -s "/$dependency"
        cp "/$dependency" "$r/$dependency"
    done
    chmod 600 "$r/astro-maint-host-key"
    stage "maintenance dependencies copied into Linux root"
fi
stage "switching to Linux root"
if [ -n "${early_record_pid:-}" ]; then
    kill "$early_record_pid" 2>/dev/null || true
    dmesg > "$record/kernel-early.txt" 2>&1 || true
    sync
fi
mount -o move /dev "$r/dev"
mount -o move /sys "$r/sys"
mount -o move /proc "$r/proc"
exec /busybox switch_root "$r" /bin/sh /run/astro-native-session
