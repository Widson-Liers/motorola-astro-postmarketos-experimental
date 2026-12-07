nohup python3 -u /run/audio-firmware-loader.py >/run/astro-record/audio-firmware.txt 2>&1 </dev/null &
sleep 1
printf 1 > /sys/kernel/boot_adsp/boot
sleep 3
cat /proc/asound/cards
tail -n 10 /run/astro-record/audio-firmware.txt
dmesg | tail -n 12
