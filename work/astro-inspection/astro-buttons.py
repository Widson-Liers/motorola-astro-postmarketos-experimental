"""Physical keys for the native maintenance desktop; no suspend or poweroff."""
import os
import fcntl
import re
from pathlib import Path
import struct
import subprocess
import time

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib

os.environ.update(DISPLAY=':1', HOME='/tmp/portrait-home', XDG_RUNTIME_DIR='/run/portrait')
EVENT = struct.Struct('@llHHi')
record = Path('/run/astro-record')
record.mkdir(exist_ok=True)


def log(message):
    print(f'{time.monotonic():.3f} {message}', flush=True)


def configure_desktop():
    for attempt in range(30):
        for path in Path('/proc').glob('[0-9]*/comm'):
            try:
                if path.read_text().strip() != 'xfce4-session':
                    continue
                for entry in path.with_name('environ').read_bytes().split(b'\0'):
                    if entry.startswith(b'DBUS_SESSION_BUS_ADDRESS='):
                        os.environ['DBUS_SESSION_BUS_ADDRESS'] = entry.split(b'=', 1)[1].decode()
            except OSError:
                continue
        if 'DBUS_SESSION_BUS_ADDRESS' in os.environ:
            break
        time.sleep(1)
    if 'DBUS_SESSION_BUS_ADDRESS' not in os.environ:
        raise RuntimeError('Cannot safely disable competing desktop power actions')
    for name in ('power-button-action', 'sleep-button-action'):
        cmd = ['xfconf-query', '-c', 'xfce4-power-manager', '-p', '/xfce4-power-manager/' + name]
        previous = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
        subprocess.run(cmd + (['-s', '0'] if previous.returncode == 0 else ['-n', '-t', 'uint', '-s', '0']), check=True, timeout=4)


class Buttons:
    def __init__(self):
        self.blanked = False
        self.brightness = Path('/sys/class/backlight/panel0-backlight/brightness')
        self.saved_brightness = None
        self.fds = []
        self.last_volume = 0
        self.cover = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.cover.set_title('Tela apagada — Power para voltar (sem senha)')
        self.cover.set_decorated(False)
        self.cover.set_keep_above(True)
        self.cover.fullscreen()
        css = Gtk.CssProvider()
        css.load_from_data(b'window { background-color: black; }')
        self.cover.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.cover.connect('delete-event', lambda *_: True)
        self.cover.connect('key-press-event', lambda *_: True)
        self.cover.connect('button-press-event', lambda *_: True)
        self.cover.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.banner = Gtk.Window(type=Gtk.WindowType.POPUP)
        self.banner.set_keep_above(True)
        self.banner.set_position(Gtk.WindowPosition.CENTER)
        self.label = Gtk.Label()
        self.label.set_margin_top(24)
        self.label.set_margin_bottom(24)
        self.label.set_margin_start(24)
        self.label.set_margin_end(24)
        self.banner.add(self.label)
        self.banner_timeout = None
        for item in Path('/sys/class/input').glob('event*'):
            name = (item / 'device/name').read_text().strip()
            if name not in ('qpnp_pon', 'gpio-keys'):
                continue
            fd = os.open('/dev/input/' + item.name, os.O_RDONLY | os.O_NONBLOCK)
            self.fds.append(fd)
            GLib.io_add_watch(fd, GLib.IO_IN, self.read_events)
            log(f'listening {item.name} {name}')
        if len(self.fds) != 2:
            raise RuntimeError('Expected both physical key controllers')
        log('ready; short Power toggles blanking; volume targets real default audio sink')

    def message(self, text):
        if self.blanked:
            return
        self.label.set_text(text)
        self.banner.show_all()
        if self.banner_timeout:
            GLib.source_remove(self.banner_timeout)
        def hide():
            self.banner.hide()
            self.banner_timeout = None
            return False
        self.banner_timeout = GLib.timeout_add(1800, hide)

    def toggle(self):
        if not self.blanked:
            self.banner.hide()
            # Do not enumerate foreign Gdk.Windows: get_title is not a Gdk API.
            # The fullscreen modal input shield covers the desktop instead.
            self.cover.set_modal(True)
            self.cover.show_all()
            self.cover.present()
            self.cover.grab_add()
            if self.brightness.exists():
                self.saved_brightness = self.brightness.read_text().strip()
                self.brightness.write_text('0')
            self.blanked = True
        else:
            if self.saved_brightness is not None:
                self.brightness.write_text(self.saved_brightness)
            self.cover.grab_remove()
            self.cover.hide()
            self.blanked = False
        log(f'power screen_blanked={self.blanked}; password_lock=False')

    def volume(self, up):
        now = time.monotonic()
        if now - self.last_volume < 0.12:
            return
        self.last_volume = now
        if Path('/run/audio-pmos/native').exists():
            prefix = ['pactl', '--server=unix:/run/audio-pmos/native']
            current = subprocess.run(prefix + ['get-sink-volume', 'motorola'], capture_output=True, text=True, timeout=2)
            match = re.search(r'(\d+)%', current.stdout)
            if current.returncode or not match:
                self.message('Saída de áudio indisponível')
                log('PulseAudio volume query failed: ' + current.stderr.strip())
                return
            level = max(0, min(100, int(match[1]) + (5 if up else -5)))
            changed = subprocess.run(prefix + ['set-sink-volume', 'motorola', f'{level}%'], capture_output=True, text=True, timeout=2)
            if changed.returncode:
                self.message('Falha ao ajustar o volume')
            else:
                self.message(f'Volume: {level}%')
                log(f'volume motorola={level}%')
            return
        result = subprocess.run(['wpctl', 'set-volume', '-l', '1.0', '@DEFAULT_AUDIO_SINK@', '5%+' if up else '5%-'], capture_output=True, text=True, timeout=2)
        if result.returncode:
            self.message('Áudio ainda sem saída disponível')
            log(f'volume unavailable: {result.stderr.strip()}')
        else:
            value = subprocess.run(['wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@'], capture_output=True, text=True, timeout=2).stdout.strip()
            self.message(value)
            log('volume ' + value)

    def read_events(self, fd, condition):
        try:
            data = os.read(fd, EVENT.size * 32)
            for offset in range(0, len(data), EVENT.size):
                _, _, kind, code, value = EVENT.unpack_from(data, offset)
                if kind != 1:
                    continue
                log(f'key code={code} value={value}')
                if code == 116 and value == 0:
                    self.toggle()
                elif code in (114, 115) and value in (1, 2):
                    self.volume(code == 115)
        except Exception as exc:
            log(f'event error: {exc}')
        return True


if __name__ == '__main__':
    instance = open('/run/astro-buttons.lock', 'w')
    fcntl.flock(instance, fcntl.LOCK_EX | fcntl.LOCK_NB)
    configure_desktop()
    service = Buttons()
    Gtk.main()
