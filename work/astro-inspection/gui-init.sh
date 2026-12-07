#!/bin/sh
export PATH=/sbin:/bin:/usr/sbin:/usr/bin HOME=/root DISPLAY=:0
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t tmpfs tmpfs /run
mount -t tmpfs tmpfs /dev
mdev -s
mkdir -p /dev/pts /dev/input /tmp/.X11-unix /var/log /etc/X11
mount -t devpts devpts /dev/pts
chmod 1777 /tmp /tmp/.X11-unix
hostname astro
openrc sysinit
for i in $(seq 1 25); do
    [ -e /sys/class/graphics/fb0/dev ] && break
    sleep 1
done
node() {
    [ -c "$2" ] && return
    dev=$(cat "$1/dev") || return
    mknod "$2" c "${dev%:*}" "${dev#*:}"
}
node /sys/class/graphics/fb0 /dev/fb0
for e in /sys/class/input/event*; do
    case "$(cat "$e/device/name")" in *himax*|*touchscreen*)
        touch=/dev/input/${e##*/}
        node "$e" "$touch"; break;;
    esac
done
echo 0 > /sys/class/graphics/fb0/blank
for b in /sys/class/backlight/*; do
    [ -r "$b/max_brightness" ] && echo $(( $(cat "$b/max_brightness") / 2 )) > "$b/brightness"
done
cat > /etc/X11/xorg.conf <<'EOF'
Section "ServerFlags"
 Option "AutoAddDevices" "false"
 Option "AllowMouseOpenFail" "true"
EndSection
Section "Module"
 Disable "glx"
EndSection
Section "Device"
 Identifier "Panel"
 Driver "fbdev"
 Option "fbdev" "/dev/fb0"
EndSection
Section "Screen"
 Identifier "Screen0"
 Device "Panel"
EndSection
EOF
if [ -n "$touch" ]; then
cat >> /etc/X11/xorg.conf <<EOF
Section "InputDevice"
 Identifier "Touch"
 Driver "evdev"
 Option "Device" "$touch"
 Option "CorePointer"
EndSection
Section "ServerLayout"
 Identifier "Local"
 Screen "Screen0"
 InputDevice "Touch" "CorePointer"
EndSection
EOF
fi
mkfontdir /usr/share/fonts/misc
/usr/libexec/Xorg :0 -config /etc/X11/xorg.conf -nolisten tcp -noreset -s 0 -dpms vt1 >/run/xlog 2>&1 &
for i in $(seq 1 30); do
    xrandr -q >/dev/null 2>&1 && break
    sleep 1
done
if xrandr -q >/dev/null 2>&1; then
    openbox >/run/wm.log 2>&1 &
    xterm -T "Motorola One Fusion - Linux" -fa "DejaVu Sans Mono" -fs 16 -geometry 38x22+0+0 -e /bin/sh -i &
    matchbox-keyboard >/run/keyboard.log 2>&1 &
    wait
else
    sleep 8
fi
reboot -f
while :; do sleep 10; done
