# Sourced by /init after mdev. Only the removable card holds trial output.
sd=/tmp/astro-card
exec 2>/dev/kmsg
stage "checking external SD"
mkdir -p "$sd"
for i in $(seq 1 45); do
    [ -b /dev/mmcblk1p1 ] && break
    mdev -s
    sleep 1
done
case "$(readlink -f /sys/class/block/mmcblk1p1)" in
    */8804000.sdhci/mmc_host/mmc1/*/block/mmcblk1/mmcblk1p1) ;;
    *) stage "unexpected SD controller or partition"; exit 1;;
esac
stage "mounting external SD read-only"
# Device enumeration can precede successful I/O. Retry only a read-only mount.
mounted=no
for attempt in $(seq 1 10); do
    if mount -t vfat -o ro,nodev,nosuid,noexec /dev/mmcblk1p1 "$sd"; then
        mounted=yes
        break
    fi
    stage "SD read-only mount retry $attempt"
    sleep 1
done
[ "$mounted" = yes ] || { stage "SD read-only mount exhausted"; exit 1; }
trial=$(cat "$sd/ASTRODIAG/request.txt")
stage "read SD request"
case "$trial" in ''|*[!a-f0-9]*) exit 1;; esac
test "${#trial}" -eq 32
test -f "$sd/ASTRODIAG/stack.tar"
# Refuse to reuse a run or truncate any existing report.
stage "enabling SD report writes"
mount -t vfat -o remount,rw,sync,nodev,nosuid,noexec /dev/mmcblk1p1 "$sd"
record="$sd/ASTRODIAG/$trial"
mkdir "$record"
printf '%s\n' "$trial" > "$record/run-id.txt"
echo 'native init started' > "$record/status.txt"
dmesg > "$record/kernel.txt" 2>&1 || true
# Begin collection before userdata, overlay, modules and the graphical session.
# Keep this worker bounded and let it finish before the three-minute watchdog.
(
    for snapshot in $(seq 1 30); do
        dmesg > "$record/kernel-early.txt.partial" 2>&1 || true
        mv "$record/kernel-early.txt.partial" "$record/kernel-early.txt"
        sleep 4
    done
) &
early_record_pid=$!
sync
