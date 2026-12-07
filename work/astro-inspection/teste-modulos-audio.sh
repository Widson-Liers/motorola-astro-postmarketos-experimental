#!/system/bin/sh
set -eu
slot=$(getprop ro.boot.slot_suffix)
case "$slot" in _a|_b) ;; *) exit 1;; esac
mkdir -p /tmp/vendor-audio /vendor/firmware_mnt /vendor/dsp
mount -t ext4 -o ro,noload,nosuid,nodev,noexec "/dev/block/mapper/vendor$slot" /tmp/vendor-audio
mount -t ext4 -o ro,noload,nosuid,nodev,noexec "/dev/block/by-name/modem$slot" /vendor/firmware_mnt
mount -t ext4 -o ro,noload,nosuid,nodev,noexec "/dev/block/by-name/dsp$slot" /vendor/dsp
cd /tmp/vendor-audio/lib/modules
while IFS= read -r module || [ -n "$module" ]; do
    case "$module" in audio_*.ko|snd_smartpa_aw882xx.ko)
        echo "Carregando $module"
        insmod "./$module" || exit 2
        ;;
    esac
done < modules.load
cat /proc/asound/cards
