#!/bin/sh
export PATH=/sbin:/bin:/usr/sbin:/usr/bin
mount -t proc proc /proc || exit 1
mount -t sysfs sysfs /sys || exit 1
mount -t tmpfs tmpfs /run || exit 1
(sleep 100; reboot -f) &
/sbin/openrc sysinit || exit 1
# All required local mounts for this RAM-only runlevel are already present.
/sbin/rc-service --nodeps tmpfs start || exit 1
/sbin/rc-service tmpfs status || exit 1
awk '$2=="/tmp" && $3=="tmpfs"{ok=1} END{exit !ok}' /proc/mounts || exit 1
v=/sys/class/leds/vibrator
for i in $(seq 1 30); do [ -w "$v/activate" ] && break; sleep 1; done
for group in 1 2; do
    for ms in 800 200 800 200; do
        echo "$ms" > "$v/duration" && echo 1 > "$v/activate" || exit 1
        sleep 1
    done
    sleep 2
done
reboot -f
while :; do sleep 5; done
