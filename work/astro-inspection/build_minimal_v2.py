from pathlib import Path
import gzip
import hashlib
import io
import json
import stat
import subprocess
import sys

inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
base = Path('/home/USER/nura/diagnostic-v2')
base.mkdir(exist_ok=True)
stock = Path('/home/USER/nura/stock-firmware-astro/unpacked-boot')
busybox = Path('/home/USER/nura/diagnostic/rootfs/bin/busybox.static')
init = (inspection / 'astro-minimal-v2-init.sh').read_bytes()
subprocess.run(['qemu-aarch64', str(busybox), 'sh', '-n',
                str(inspection / 'astro-minimal-v2-init.sh')], check=True)
program_headers = subprocess.check_output(['aarch64-linux-gnu-readelf', '-l', str(busybox)], text=True)
if 'INTERP' in program_headers:
    raise RuntimeError('BusyBox unexpectedly requires an ELF interpreter')

cpio = io.BytesIO()
inode = 1
def add(name, mode, data=b'', major=0, minor=0):
    global inode
    encoded = name.encode() + b'\0'
    values = [inode, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1, 0,
              len(data), 0, 0, major, minor, len(encoded), 0]
    cpio.write(b'070701' + ''.join(f'{value:08x}' for value in values).encode())
    cpio.write(encoded + b'\0' * (-(110 + len(encoded)) % 4))
    cpio.write(data + b'\0' * (-len(data) % 4))
    inode += 1
for name in ('.', 'bin', 'dev', 'proc', 'sys', 'run', 'tmp'):
    add(name, stat.S_IFDIR | (0o1777 if name == 'tmp' else 0o755))
add('bin/busybox', stat.S_IFREG | 0o755, busybox.read_bytes())
add('bin/mdev', stat.S_IFLNK | 0o777, b'busybox')
add('bin/sh', stat.S_IFLNK | 0o777, b'busybox')
add('init', stat.S_IFREG | 0o755, init)
add('dev/console', stat.S_IFCHR | 0o600, major=5, minor=1)
add('dev/null', stat.S_IFCHR | 0o666, major=1, minor=3)
add('TRAILER!!!', 0)
cpio.write(b'\0' * (-cpio.tell() % 512))
raw = cpio.getvalue()
subprocess.run(['qemu-aarch64', str(busybox), 'cpio', '-it'], input=raw,
                check=True, capture_output=True)
ramdisk = base / 'initramfs.cpio.gz'
ramdisk.write_bytes(gzip.compress(raw, mtime=0))

original_header = subprocess.check_output([sys.executable,
    str(inspection / 'aosp-tools/unpack_bootimg.py'), '--boot_img',
    '/home/USER/nura/stock-firmware-astro/boot.img', '--out', str(base / 'stock-header-check')], text=True)
original_cmdline = original_header.split('command line args: ', 1)[1].splitlines()[0]
cmdline = original_cmdline + ' rdinit=/init init=/init loglevel=7 panic=10 astro_diag_v2=1'
out = workspace / 'outputs/imagem-diagnostico-astro-v2'
out.mkdir(exist_ok=True)
image = out / 'astro-diagnostic-v2-stock-kernel.img'
subprocess.run([sys.executable, str(inspection / 'aosp-tools/mkbootimg.py'),
    '--kernel', str(stock / 'kernel'), '--ramdisk', str(ramdisk),
    '--dtb', str(stock / 'dtb'), '--header_version', '2', '--pagesize', '4096',
    '--base', '0x00000000', '--kernel_offset', '0x00008000',
    '--ramdisk_offset', '0x01000000', '--second_offset', '0x00000000',
    '--tags_offset', '0x00000100', '--dtb_offset', '0x01f00000',
    '--os_version', '11.0.0', '--os_patch_level', '2022-06',
    '--cmdline', cmdline, '--output', str(image)], check=True)
unpacked = base / 'roundtrip'
header = subprocess.check_output([sys.executable, str(inspection / 'aosp-tools/unpack_bootimg.py'),
    '--boot_img', str(image), '--out', str(unpacked)], text=True)
checks = {
    'stock_kernel_unchanged': (unpacked / 'kernel').read_bytes() == (stock / 'kernel').read_bytes(),
    'stock_dtb_unchanged': (unpacked / 'dtb').read_bytes() == (stock / 'dtb').read_bytes(),
    'ramdisk_roundtrip': (unpacked / 'ramdisk').read_bytes() == ramdisk.read_bytes(),
    'cpio_validated_by_arm64_busybox': True,
    'static_busybox_no_elf_interpreter': True,
    'init_parsed_by_arm64_shell': True,
    'under_64_mib': image.stat().st_size < 64 * 1024**2,
}
if not all(checks.values()):
    raise RuntimeError('Verification failed')
manifest = {
    'purpose': 'Minimal RAM diagnostic with unmodified original Motorola kernel',
    'image_bytes': image.stat().st_size,
    'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
    'ramdisk_bytes': ramdisk.stat().st_size,
    'kernel_sha256': hashlib.sha256((stock / 'kernel').read_bytes()).hexdigest(),
    'checks': checks,
    'usb': 'CDC ACM transmit-only diagnostic markers; no shell/login/network',
    'startup': 'No disk mount; volatile read-only block flags; userspace reboot timer 120 seconds',
    'limitations': 'Timer requires userspace to start; black screen alone is inconclusive; bootloader may ignore ramdisk',
    'cmdline': cmdline,
    'tested_on_phone': False,
}
(out / 'manifesto.json').write_text(json.dumps(manifest, indent=2) + '\n')
(out / 'cabecalho.txt').write_text(header)
(out / 'SHA256SUMS.txt').write_text(manifest['image_sha256'] + '  ' + image.name + '\n')
print(json.dumps(manifest, indent=2))
