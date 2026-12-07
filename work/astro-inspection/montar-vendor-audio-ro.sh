set -eu
mkdir -p /run/vendor-audio
[ -b /dev/loop30 ] || mknod /dev/loop30 b 7 30
test ! -s /sys/block/loop30/loop/backing_file
losetup -r -o 5744738304 /dev/loop30 /dev/mmcblk0p77
mount -t ext4 -o ro,noload,nosuid,nodev,noexec /dev/loop30 /run/vendor-audio
ls /run/vendor-audio/lib/modules/audio_*.ko /run/vendor-audio/lib/modules/snd_smartpa_aw882xx.ko
ls /run/vendor-audio/firmware/aw882*
tar -czf /run/audio-modules.tar.gz -C /run/vendor-audio lib/modules
ls -lh /run/audio-modules.tar.gz
