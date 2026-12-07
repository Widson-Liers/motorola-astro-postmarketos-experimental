#!/bin/busybox sh
BB=/bin/busybox
v=/sys/class/leds/vibrator
if $BB mount -t sysfs sysfs /sys; then
    for i in $($BB seq 1 30); do
        [ -w "$v/activate" ] && break
        $BB sleep 1
    done
    for group in 1 2; do
        for ms in 200 200 650; do
            echo "$ms" > "$v/duration" && echo 1 > "$v/activate" || break
            $BB sleep 1
        done
        $BB sleep 2
    done
fi
$BB reboot -f
while :; do $BB sleep 5; done
