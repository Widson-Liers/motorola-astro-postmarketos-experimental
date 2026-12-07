#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin DISPLAY=:1 HOME=/tmp/portrait-home LANG=C.UTF-8 TMPDIR=/tmp
export XDG_RUNTIME_DIR=/run/portrait XDG_SESSION_TYPE=x11 LIBGL_ALWAYS_SOFTWARE=1
mkdir -p /tmp/.X11-unix /dev/input /dev/pts /dev/shm "$XDG_RUNTIME_DIR"
chmod 1777 /tmp /tmp/.X11-unix /dev/shm
chmod 700 "$XDG_RUNTIME_DIR"
node(){ id=$(cat "$1/dev"); test -c "$2" || mknod "$2" c "${id%:*}" "${id#*:}"; }
for n in null zero full random urandom; do node "/sys/class/mem/$n" "/dev/$n"; chmod 666 "/dev/$n"; done
for n in console tty tty0 tty1 ptmx; do node "/sys/class/tty/$n" "/dev/$n"; done
chmod 666 /dev/tty /dev/ptmx
mount -t devpts devpts /dev/pts
for e in /sys/class/input/event*; do
    case "$(cat "$e/device/name")" in *himax*|*touchscreen*) node "$e" /dev/input/event2; break;; esac
done
/usr/libexec/Xorg :1 -config /etc/X11/portrait.conf -nolisten tcp -noreset -s 0 -dpms -novtswitch -sharevts >/run/xorg.log 2>&1 &
for i in $(seq 1 20); do xrandr --current >/dev/null 2>&1 && break; sleep 1; done
xrandr --current >/dev/null
dbus-run-session -- xfce4-session >/run/xfce.log 2>&1 &
python3 /cursor.py >/run/cursor.log 2>&1 &
python3 /touch.py >/run/touch.log 2>&1 &
