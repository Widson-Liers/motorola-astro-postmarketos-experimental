#!/bin/busybox sh
B=/bin/busybox
$B mount -t sysfs sysfs /sys
v=/sys/class/leds/vibrator
for i in $($B seq 1 25); do [ -w "$v/activate" ] && break; $B sleep 1; done
pulse(){ echo 300 > "$v/duration"; echo 1 > "$v/activate"; $B sleep 1; }
pulse
for i in $($B seq 1 20); do [ -r /sys/class/graphics/fb0/dev ] && break; $B sleep 1; done
id=$($B cat /sys/class/graphics/fb0/dev)
[ -n "$id" ] && $B mknod /dev/fb0 c "${id%:*}" "${id#*:}"
echo 0 > /sys/class/graphics/fb0/blank
for b in /sys/class/backlight/*; do
    [ -r "$b/max_brightness" ] && echo $(( $($B cat "$b/max_brightness") / 2 )) > "$b/brightness"
done
if /panel; then pulse; pulse; pulse; else pulse; pulse; fi
$B sleep 45
$B reboot -f
while :; do $B sleep 5; done
