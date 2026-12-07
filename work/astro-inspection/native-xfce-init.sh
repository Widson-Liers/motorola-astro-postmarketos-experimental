#!/bin/sh
export PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root LANG=C.UTF-8 DISPLAY=:0
B=/bin/busybox
$B mount -t proc proc /proc || exit 1
$B mount -t sysfs sysfs /sys || exit 1
$B mount -t tmpfs tmpfs /dev || exit 1
$B mount -t tmpfs tmpfs /run || exit 1
mkdir -p /dev/dri /dev/input /dev/pts /dev/shm /run/user/0 /var/log /root /tmp/.X11-unix /etc/X11
chmod 700 /run/user/0
chmod 1777 /tmp /tmp/.X11-unix /dev/shm
export XDG_RUNTIME_DIR=/run/user/0 XDG_SESSION_TYPE=x11 LIBGL_ALWAYS_SOFTWARE=1
node(){ [ -r "$1/dev" ] || return 0; id=$(cat "$1/dev"); [ -c "$2" ] || mknod "$2" c "${id%:*}" "${id#*:}"; }
for n in null zero full random urandom; do node "/sys/class/mem/$n" "/dev/$n"; done
for n in console tty tty0 tty1 ptmx; do node "/sys/class/tty/$n" "/dev/$n"; done
$B mount -t devpts devpts /dev/pts
hostname astro
# This session uses only RAM filesystems and display/input devices.
: > /etc/fstab
for i in $(seq 1 30); do [ -r /sys/class/drm/card0/dev ] && break; sleep 1; done
for c in /sys/class/drm/card[0-9] /sys/class/drm/renderD*; do node "$c" "/dev/dri/${c##*/}"; done
card=
for c in /sys/class/drm/card*-DSI-*; do
    [ "$(cat "$c/status" 2>/dev/null)" = connected ] || continue
    name=${c##*/}; card=${name%%-*}; break
done
card=${card:-card0}
cat > /etc/X11/xorg.conf <<EOF
Section "ServerFlags"
 Option "AutoAddDevices" "false"
 Option "AllowMouseOpenFail" "true"
EndSection
Section "Device"
 Identifier "Motorola"
 Driver "modesetting"
 Option "kmsdev" "/dev/dri/$card"
 Option "AccelMethod" "none"
 Option "SWcursor" "true"
EndSection
Section "Screen"
 Identifier "Display"
 Device "Motorola"
EndSection
EOF
for e in /sys/class/input/event*; do
    case "$(cat "$e/device/name" 2>/dev/null)" in *himax*|*touchscreen*)
        touch=/dev/input/${e##*/}; node "$e" "$touch"
        cat >> /etc/X11/xorg.conf <<EOF
Section "InputDevice"
 Identifier "Touch"
 Driver "evdev"
 Option "Device" "$touch"
EndSection
Section "ServerLayout"
 Identifier "Internal"
 Screen "Display"
 InputDevice "Touch" "CorePointer"
EndSection
EOF
        break;;
    esac
done
for b in /sys/class/backlight/*; do [ -r "$b/max_brightness" ] && echo $(( $(cat "$b/max_brightness") / 2 )) > "$b/brightness"; done
/usr/libexec/Xorg :0 -config /etc/X11/xorg.conf -nolisten tcp -noreset -s 0 -dpms vt1 > /run/Xorg.log 2>&1 &
server=$!
for i in $(seq 1 45); do xrandr -q >/dev/null 2>&1 && break; kill -0 "$server" 2>/dev/null || break; sleep 1; done
if xrandr -q >/dev/null 2>&1; then
    dbus-uuidgen --ensure=/etc/machine-id
    glib-compile-schemas /usr/share/glib-2.0/schemas
    update-mime-database /usr/share/mime
    gdk-pixbuf-query-loaders --update-cache
    dbus-run-session -- xfce4-session >/run/xfce.log 2>&1
fi
sleep 4
$B reboot -f
while :; do sleep 5; done
