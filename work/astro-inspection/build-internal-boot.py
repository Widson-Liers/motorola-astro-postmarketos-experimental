"""Build the autonomous startup test from the hardware image validated on astro."""
import gzip
import hashlib
from pathlib import Path
import struct
import argparse
import io

parser = argparse.ArgumentParser()
parser.add_argument("--native-trial", action="store_true")
parser.add_argument("--himax", action="store_true", help="test the bench-verified Xorg driver with SD logging")
parser.add_argument("--maintenance", action="store_true", help="USB SSH and renewable maintenance session")
parser.add_argument("--desktop-sd", action="store_true", help="start the validated Xfce session from the removable card")
parser.add_argument("--xorg-stack-kit", type=Path, help="tar of the matched GDB runtime and Xorg debug symbols")
parser.add_argument("--xorg-sd", action="store_true", help="use the verified debugger on a removable FAT card")
args = parser.parse_args()
if args.himax and not args.xorg_sd:
    parser.error("--himax requires --xorg-sd")
if args.maintenance and not args.himax:
    parser.error("--maintenance requires --himax and --xorg-sd")
stack_kit = args.xorg_stack_kit
if args.xorg_sd and stack_kit:
    parser.error("select either the embedded or removable debugger")
native_trial = args.native_trial or stack_kit is not None or args.xorg_sd
if native_trial and args.desktop_sd:
    parser.error("the SD desktop uses the recovery-based display stack")

root = Path(__file__).resolve().parents[2]
out = root / "outputs/instalacao-astro"
image = (root / "outputs/twrp-astro/astro-audio-kernel-e-modulos.img").read_bytes()
assert hashlib.sha256(image).hexdigest() == "65c910beb1c92f35734d9f23616f77f6cd7f18c98b220fe26324efceb238d6d1"
header = bytearray(image[:4096])
page = struct.unpack_from("<I", header, 36)[0]
assert page == 4096 and header[:8] == b"ANDROID!"

def padded(data, boundary):
    return data + bytes(-len(data) % boundary)

pos = page
parts = []
for field in (8, 16, 24, 1632, 1648):
    size = struct.unpack_from("<I", header, field)[0]
    parts.append(image[pos:pos + size])
    pos += len(padded(parts[-1], page))
assert pos == len(image)
archive = gzip.decompress(parts[1])
script = b"""#!/system/bin/sh
export PATH=/system/bin:/sbin
exec >/tmp/astro-start.log 2>&1
for i in $(seq 1 120); do
    [ -f /data/pmos-astro/postmarketos.ext4 ] && [ -b /dev/block/mapper/vendor$(getprop ro.boot.slot_suffix) ] && break
    sleep 1
done
sh /astro-start-session.sh || exit 1
sh /astro-jellyfin.sh
while :; do sleep 3600; done
"""
files = {
    "astro-start.sh": script,
    "astro-jellyfin.sh": (out / "jellyfin-microsd.sh").read_bytes(),
    "astro-mount.sh": (out / "montar-interna.sh").read_bytes(),
    "astro-start-session.sh": (out / "iniciar-interna.sh").read_bytes().replace(b'"$image_dir/montar-interna.sh"', b'/astro-mount.sh').replace(b'"$image_dir/audio-interno.py"', b'/astro-audio.py'),
    "astro-audio.py": (out / "audio-interno.py").read_bytes(),
}
if args.desktop_sd:
    files["astro-start.sh"] = script.replace(b"[ -f /data/pmos-astro/postmarketos.ext4 ]", b"[ -b /dev/block/mmcblk1p1 ]")
    files["astro-mount.sh"] = files["astro-mount.sh"].replace(
        b"image=/data/pmos-astro/postmarketos.ext4",
        b"""card=/tmp/jelly-cartao
mkdir -p "$card"
mount -t vfat -o rw,noatime,nosuid,nodev,noexec,fmask=0133,dmask=0022 /dev/block/mmcblk1p1 "$card"
image=$card/PMOS-ASTRO-32/postmarketos.ext4
case "$(stat -c %s "$image")" in 3221225472|4160749568) ;; *) exit 1;; esac""")
    files["astro-start-session.sh"] = files["astro-start-session.sh"].replace(b"da memoria interna", b"do microSD")
if native_trial:
    source = Path(__file__).resolve().parent
    files = {
        "busybox": (source / "busybox-diagnostic-arm64").read_bytes(),
        "astro-native-session": (source / "astro-native-session.sh").read_bytes(),
        "astro-capturar-toque.py": (source / "capturar-toque.py").read_bytes(),
        "astro-firmware-loader.py": (source / "astro-firmware-loader.py").read_bytes(),
        "astro-buttons.py": (source / "astro-buttons.py").read_bytes(),
    }
    if args.maintenance:
        maintenance = out / 'maintenance'
        files.update({
            'astro-maintenance.sh': (source / 'astro-maintenance.sh').read_bytes(),
            'astro-usb-repair.sh': (source / 'usb-reparar.sh').read_bytes(),
            'astro-maint-watchdog.py': (source / 'astro-maint-watchdog.py').read_bytes(),
            'astro-maint-runtime.tar.gz': (maintenance / 'runtime.tar.gz').read_bytes(),
            'astro-maint-authorized.pub': (maintenance / 'keys/id_ed25519.pub').read_bytes(),
            'astro-maint-host-key': (maintenance / 'keys/host_ed25519').read_bytes(),
        })
    if stack_kit:
        files["astro-stack.tar"] = stack_kit.read_bytes()
        files["astro-xorg-stack"] = (source / "astro-xorg-stack.sh").read_bytes()
    if args.xorg_sd:
        # Recover the exact symbol kit from the archived, previously validated image.
        old = (out / "astro-diagnostico-xorg-ram.img").read_bytes()
        assert hashlib.sha256(old).hexdigest() == "72b3e6229d4c27963bf10941c77cfa30bd79bfe539c75e271b23510dc6646b6a"
        ksize, rdsize = struct.unpack_from("<I4xI", old, 8)
        start = page + ((ksize + page - 1) // page) * page
        stream = io.BytesIO(gzip.decompress(old[start:start + rdsize]))
        while True:
            h = stream.read(110)
            assert h[:6] == b"070701"
            size, length = int(h[54:62], 16), int(h[94:102], 16)
            name = stream.read(length).rstrip(b"\0")
            stream.seek(-stream.tell() % 4, 1)
            assert name != b"TRAILER!!!", "debug kit missing"
            if name == b"astro-stack.tar":
                kit = stream.read(size)
                assert len(kit) == size
                break
            stream.seek(size + (-size % 4), 1)
        kit_hash = hashlib.sha256(kit).hexdigest()
        (out / "astro-stack.tar").write_bytes(kit)
        files["astro-sd-kit.sha256"] = (kit_hash + "  stack.tar\n").encode()
        files["astro-xorg-stack"] = (source / "astro-xorg-stack.sh").read_bytes()
        files["astro-mount-record.sh"] = (source / "astro-mount-record.sh").read_bytes()
        if args.himax:
            driver = (out / "xorg-himax/modesetting-panel.so").read_bytes()
            assert hashlib.sha256(driver).hexdigest() == "eb3f084747332dc0fd2d4c60337c8414942aed490b3059aba244670f8460579e"
            files["astro-modesetting.so"] = driver
rebuilt = bytearray()
def entry(hdr, name, data):
    assert len(hdr) == 110, "newc headers contain 13 fields after the magic"
    name = name.encode() + b"\0"
    hdr = bytearray(hdr)
    hdr[54:62] = f"{len(data):08x}".encode()
    hdr[94:102] = f"{len(name):08x}".encode()
    rebuilt.extend(padded(hdr + name, 4) + padded(data, 4))

pos = 0
patched = False
while True:
    hdr = archive[pos:pos + 110]
    assert hdr[:6] == b"070701"
    name_len = int(hdr[94:102], 16)
    size = int(hdr[54:62], 16)
    name = archive[pos + 110:pos + 109 + name_len].decode()
    start = (pos + 110 + name_len + 3) & ~3
    data = archive[start:start + size]
    if native_trial and name == 'vendor/firmware/hlt_Himax_firmware.bin':
        assert len(data) == 393216
        files['astro-himax-firmware.sha256'] = hashlib.sha256(data).hexdigest().encode() + b'\n'
    pos = (start + size + 3) & ~3
    if native_trial and name == "init":
        data = (source / "astro-native-init.sh").read_bytes().replace(b"\r\n", b"\n")
        hdr = bytearray(hdr)
        hdr[14:22] = b"000081ed"
        patched = True
    if not native_trial and name == "init.recovery.service.rc":
        data += b"\non boot\n    start astro_linux\n\nservice astro_linux /system/bin/sh /astro-start.sh\n    disabled\n    oneshot\n    seclabel u:r:recovery:s0\n"
        patched = True
    if name == "TRAILER!!!":
        assert patched
        if native_trial:
            assert 'astro-himax-firmware.sha256' in files, 'HLT firmware absent'
        for ino, (path, content) in enumerate(files.items(), 0x100000):
            binary = path in ("busybox", "astro-stack.tar", "astro-modesetting.so", "astro-maint-runtime.tar.gz", "astro-maint-host-key")
            mode = 0o100755 if path == "busybox" else 0o100644
            fields = (ino, mode, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0)
            entry(b"070701" + b"".join(f"{v:08x}".encode() for v in fields), path, content if binary else content.replace(b"\r\n", b"\n"))
    entry(hdr, name, data)
    if name == "TRAILER!!!":
        break
parts[1] = gzip.compress(padded(rebuilt, 512), compresslevel=6, mtime=0)
struct.pack_into("<I", header, 16, len(parts[1]))
struct.pack_into("<Q", header, 1636, page + sum(len(padded(p, page)) for p in parts[:3]))
digest = hashlib.sha1()
for part in parts:
    digest.update(part + struct.pack("<I", len(part)))
header[576:596] = digest.digest()
result = header + b"".join(padded(p, page) for p in parts)
assert len(result) < 64 * 1024**2
filename = "astro-inicio-linux-ram.img" if native_trial else "astro-autonomo-teste.img"
if stack_kit:
    filename = "astro-diagnostico-xorg-ram.img"
if args.xorg_sd:
    filename = "astro-xorg-sd-ram.img"
if args.himax:
    filename = "astro-himax-early-record-ram.img"
if args.maintenance:
    filename = "astro-himax-maintenance-ram.img"
if args.desktop_sd:
    filename = "astro-desktop-sd-ram.img"
(out / filename).write_bytes(result)
print(len(result), hashlib.sha256(result).hexdigest())
