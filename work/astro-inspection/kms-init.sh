#!/bin/busybox sh
B=/bin/busybox
$B mount -t sysfs sysfs /sys
v=/sys/class/leds/vibrator
for i in $($B seq 1 25); do [ -w "$v/activate" ] && break; $B sleep 1; done
for i in $($B seq 1 25); do [ -r /sys/class/drm/card0/dev ] && break; $B sleep 1; done
for c in /sys/class/drm/card[0-7]; do
    [ -r "$c/dev" ] || continue
    id=$($B cat "$c/dev"); $B mknod "/dev/${c##*/}" c "${id%:*}" "${id#*:}"
done
/panel &
pid=$!
for i in $($B seq 1 30); do
    [ -f /dev/kms-active ] && break
    kill -0 "$pid" 2>/dev/null || break
    $B sleep 1
done
if [ -f /dev/kms-active ]; then
    for b in /sys/class/backlight/*; do [ -r "$b/max_brightness" ] && echo $(( $($B cat "$b/max_brightness") / 2 )) > "$b/brightness"; done
    echo 1200 > "$v/duration"; echo 1 > "$v/activate"
    wait "$pid"
else
    wait "$pid"; n=$?
    [ "$n" -ge 1 ] && [ "$n" -le 7 ] || n=8
    for i in $($B seq 1 "$n"); do echo 300 > "$v/duration"; echo 1 > "$v/activate"; $B sleep 1; done
fi
$B reboot -f
while :; do $B sleep 5; done
