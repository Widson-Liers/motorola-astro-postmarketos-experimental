#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
exec >/run/native-start.log 2>&1
test "$$" -eq 1
echo '<3>astro-native: entered postmarketOS as PID 1' > /dev/kmsg
grep -qx 'ID="postmarketos"' /etc/os-release
export HOME=/tmp/portrait-home DISPLAY=:1 XDG_RUNTIME_DIR=/run/portrait
export XDG_SESSION_TYPE=x11 LANG=C.UTF-8 LIBGL_ALWAYS_SOFTWARE=1
mkdir -p "$HOME" "$XDG_RUNTIME_DIR" /dev/pts /dev/shm /tmp/.X11-unix /dev/input
chmod 700 "$XDG_RUNTIME_DIR"
chmod 1777 /tmp/.X11-unix /dev/shm
mount -t devpts devpts /dev/pts
firmware_record=/run
[ ! -d /run/astro-record ] || firmware_record=/run/astro-record
python3 -u /astro-firmware-loader.py >"$firmware_record/firmware.txt" 2>&1 &
if [ -f /astro-maintenance.sh ]; then
    maint_record=/run
    [ ! -d /run/astro-record ] || maint_record=/run/astro-record
    # Start access before Xorg: graphical failure must not prevent maintenance.
    sh /astro-maintenance.sh >"$maint_record/maintenance.txt" 2>&1 &
    python3 /astro-maint-watchdog.py >>"$maint_record/maintenance.txt" 2>&1 &
    # Keep PID 1 available to SSH if a later foreground graphics command fails.
    trap 'echo "Graphical startup stopped; maintenance remains available" >>"$maint_record/maintenance.txt"; while :; do sleep 30; done' EXIT
fi
mount -o bind /home/pmos "$HOME"

cat > /etc/X11/astro-kms.conf <<'XORG'
Section "ServerFlags"
    Option "AutoAddDevices" "false"
    Option "AllowMouseOpenFail" "true"
EndSection
Section "Device"
    Identifier "AstroDisplay"
    Driver "modesetting"
    Option "kmsdev" "/dev/dri/card0"
    Option "AccelMethod" "none"
    Option "SWcursor" "true"
    Option "Monitor-DSI-1" "AstroPanel"
    Option "Monitor-Virtual-1" "UnusedOutput"
EndSection
Section "Monitor"
    Identifier "AstroPanel"
    Option "Primary" "true"
EndSection
Section "Monitor"
    Identifier "UnusedOutput"
    Option "Ignore" "true"
EndSection
XORG

for connector in /sys/class/drm/card0-*/status; do
    [ -r "$connector" ] || continue
    echo "<3>astro-native: $connector $(cat "$connector")" > /dev/kmsg
done
launcher=/usr/libexec/Xorg
[ ! -x /run/astro-stack/launch ] || launcher=/run/astro-stack/launch
xlog=/run/astro-xorg.log
[ ! -d /run/astro-record ] || xlog=/run/astro-record/xorg.txt
"$launcher" :1 -config /etc/X11/astro-kms.conf -logfile "$xlog" -logverbose 7 -nolisten tcp -noreset -s 0 -dpms -novtswitch -sharevts >/run/astro-xorg-console.log 2>&1 &
server=$!
for i in $(seq 1 45); do
    xrandr --current >/run/astro-outputs 2>/dev/null && break
    kill -0 "$server" 2>/dev/null || break
    sleep 1
done
if ! awk '/ connected (primary )?[0-9]+x[0-9]+[+-]/ {active++; if ($1=="DSI-1" && $0 ~ / connected (primary )?720x1600[+]0[+]0/) panel=1} END {exit !(active==1 && panel)}' /run/astro-outputs; then
    for log in /run/astro-xorg.log /run/astro-xorg-console.log /run/astro-outputs; do
        [ -r "$log" ] || continue
        grep -Ei 'DSI-1|Virtual-1|Ignore|initial mode|backtrace|\(EE\)|connected|signal|fatal' "$log" | tail -45 |
            while IFS= read -r line; do echo "<3>astro-native: ${log##*/}: $line" > /dev/kmsg; done
    done
    while :; do sleep 10; done
fi
echo '<3>astro-native: native Xorg output active at 720x1600' > /dev/kmsg
[ ! -d /run/astro-record ] || echo 'DSI-1 active 720x1600' >> /run/astro-record/status.txt
light=/sys/class/backlight/panel0-backlight
if [ -w "$light/brightness" ] && [ -r "$light/max_brightness" ]; then
    max=$(cat "$light/max_brightness")
    [ "$max" -gt 0 ] && echo $(( (max + 1) / 2 )) > "$light/brightness"
fi
mkdir -p /run/dbus
for service in messagebus polkitd; do
    if ! grep -q "^$service:" /etc/group; then addgroup -S "$service"; fi
    case "$service" in messagebus) home=/dev/null;; polkitd) home=/var/empty;; esac
    if ! id "$service" >/dev/null 2>&1; then
        adduser -S -D -H -h "$home" -s /sbin/nologin -G "$service" -g "$service" "$service"
    fi
done
if ! dbus-daemon --system --fork >/run/astro-system-bus.log 2>&1; then
    while IFS= read -r line; do echo "<3>astro-native: dbus: $line" > /dev/kmsg; done < /run/astro-system-bus.log
fi
# This RAM trial opens Xfce as root without a user login session. Start the
# interactive authentication agent only in a regular logged-in desktop.
if [ "$(id -u)" = 0 ]; then
    mkdir -p "$HOME/.config/autostart"
    printf '[Desktop Entry]\nType=Application\nName=XFCE PolicyKit Agent\nHidden=true\n' > "$HOME/.config/autostart/xfce-polkit.desktop"
fi
dbus-run-session -- xfce4-session >/run/xfce.log 2>&1 &
# Physical keys are read independently of Xorg's disabled AutoAddDevices.
python3 -u /astro-buttons.py >/run/astro-buttons.txt 2>&1 &
record=/run
[ ! -d /run/astro-record ] || record=/run/astro-record
python3 -u /astro-capturar-toque.py >"$record/raw-touch.txt" 2>&1 &
# Bound the persistent snapshots to this short trial. Never clear the ring buffer.
(
    for snapshot in $(seq 1 32); do
        dmesg > "$record/kernel.txt.partial" 2>&1 || true
        mv "$record/kernel.txt.partial" "$record/kernel.txt"
        { cat /proc/bus/input/devices; cat /proc/interrupts; } > "$record/input.txt.partial" 2>&1 || true
        mv "$record/input.txt.partial" "$record/input.txt"
        sleep 5
    done
) &
(
for attempt in $(seq 1 60); do
  for e in /sys/class/input/event*; do
    [ -r "$e/device/name" ] || continue
    case "$(cat "$e/device/name")" in *himax*|*touchscreen*)
        dev=$(cat "$e/dev")
        mknod /dev/input/astro-touch c "${dev%:*}" "${dev#*:}"
        sed 's@/dev/input/event2@/dev/input/astro-touch@' /touch.py > /run/astro-touch.py
        echo "Himax input: $e $(cat "$e/device/name")"
        exec python3 -u /run/astro-touch.py;;
    esac
  done
  sleep 1
done
echo 'No touchscreen registered within 60 seconds'
) >"$record/touch.txt" 2>&1 &
(
    for i in $(seq 1 60); do
        if pidof xfce4-panel >/dev/null; then
            [ ! -d /run/astro-record ] || echo 'Xfce panel running' >> /run/astro-record/status.txt
            DISPLAY=:1 HOME=/tmp/portrait-home exec python3 /teclado.py
        fi
        sleep 1
    done
    echo '<3>astro-native: keyboard timed out waiting for Xfce panel' > /dev/kmsg
) &
export DISPLAY=:1
python3 -u - >"$record/window.txt" 2>&1 <<'PY' &
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
window = Gtk.Window(title='Teste de inicialização')
window.set_keep_above(True)
window.set_position(Gtk.WindowPosition.CENTER)
window.set_default_size(440, 300)
window.connect('map-event', lambda *_: print('Janela exibida pelo GTK', flush=True))
window.set_border_width(18)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
label = Gtk.Label(label='Inicialização independente do postmarketOS')
button = Gtk.Button(label='Testar toque')
def confirmar_toque(*_):
    label.set_text('Toque confirmado no Linux')
    from pathlib import Path
    record = Path('/run/astro-record')
    if record.is_dir():
        with (record / 'status.txt').open('a') as status:
            status.write('Teste de toque confirmado\n')
button.connect('clicked', confirmar_toque)
box.add(label)
box.add(button)
window.add(box)
window.connect('destroy', Gtk.main_quit)
window.show_all()
window.present()
Gtk.main()
PY
while :; do sleep 10; done
