from pathlib import Path
import gzip
import hashlib
import io
import json
import os
import stat
import subprocess
import sys

inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
base = Path('/home/USER/nura/diagnostic')
root = base / 'rootfs'
kernel_build = Path('/home/USER/nura/kernel-build-astro')
out = workspace / 'outputs/imagem-diagnostico-astro'
out.mkdir(exist_ok=True)
if (inspection / 'build-diagnostic-kernel.exit').read_text().strip() != '0':
    raise RuntimeError('Diagnostic kernel build did not succeed')

# Refresh the startup script after review; never include the host private key.
startup = root / 'usr/local/sbin/astro-start'
startup.write_bytes((inspection / 'astro-start.sh').read_bytes())
startup.chmod(0o755)
subprocess.run(['qemu-aarch64', '-L', str(root), str(root / 'bin/busybox'),
                'ash', '-n', str(startup)], check=True)

cpio = io.BytesIO()
inode = 1
def entry(name, mode, data=b'', rdev_major=0, rdev_minor=0):
    global inode
    name_bytes = name.encode() + b'\0'
    fields = [inode, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1, 0,
              len(data), 0, 0, rdev_major, rdev_minor, len(name_bytes), 0]
    cpio.write(b'070701' + ''.join(f'{value:08x}' for value in fields).encode())
    cpio.write(name_bytes)
    cpio.write(b'\0' * (-(110 + len(name_bytes)) % 4))
    cpio.write(data)
    cpio.write(b'\0' * (-len(data) % 4))
    inode += 1

entry('.', stat.S_IFDIR | 0o755)
file_count = 0
for path in sorted(root.rglob('*')):
    relative = path.relative_to(root).as_posix()
    if relative.startswith(('proc/', 'sys/', 'run/', 'tmp/')):
        continue
    mode = path.lstat().st_mode
    if stat.S_ISDIR(mode):
        entry(relative, mode)
    elif stat.S_ISLNK(mode):
        entry(relative, mode, os.readlink(path).encode())
    elif stat.S_ISREG(mode):
        if path.name == 'client_key' or 'PRIVATE KEY' in path.name:
            raise RuntimeError('Unexpected private key filename in rootfs')
        entry(relative, mode, path.read_bytes())
    else:
        raise RuntimeError(f'Unexpected filesystem object: {relative}')
    file_count += 1
for name, major, minor, permissions in (
    ('console', 5, 1, 0o600), ('null', 1, 3, 0o666), ('tty', 5, 0, 0o666),
    ('zero', 1, 5, 0o666), ('random', 1, 8, 0o666), ('urandom', 1, 9, 0o666)):
    if (root / 'dev' / name).exists():
        raise RuntimeError('Unexpected preexisting device node')
    entry('dev/' + name, stat.S_IFCHR | permissions, rdev_major=major, rdev_minor=minor)
entry('TRAILER!!!', 0)
cpio.write(b'\0' * (-cpio.tell() % 512))
raw_cpio = cpio.getvalue()
with (base / 'initramfs.cpio.gz').open('wb') as stream:
    with gzip.GzipFile(filename='', mode='wb', fileobj=stream, mtime=0) as compressed:
        compressed.write(raw_cpio)
if b'BEGIN OPENSSH PRIVATE KEY' in raw_cpio or b'BEGIN DROPBEAR' in raw_cpio:
    raise RuntimeError('Private key material unexpectedly embedded')

cmdline = ('console=ttyMSM0,115200n8 console=tty0 earlycon=null '
           'androidboot.hardware=qcom androidboot.usbcontroller=a600000.dwc3 '
           'msm_rtb.filter=0x237 ehci-hcd.park=3 lpm_levels.sleep_disabled=1 '
           'service_locator.enable=1 swiotlb=1 loop.max_part=7 '
           'rdinit=/init selinux=0 loglevel=7 panic=0')
image = out / 'astro-linux-diagnostic-ram.img'
subprocess.run([sys.executable, str(inspection / 'aosp-tools/mkbootimg.py'),
    '--kernel', str(kernel_build / 'arch/arm64/boot/Image.gz'),
    '--ramdisk', str(base / 'initramfs.cpio.gz'),
    '--dtb', str(kernel_build / 'arch/arm64/boot/dts/qcom/sdm710-astro-base.dtb'),
    '--header_version', '2', '--pagesize', '4096', '--base', '0x00000000',
    '--kernel_offset', '0x00008000', '--ramdisk_offset', '0x01000000',
    '--second_offset', '0x00000000', '--tags_offset', '0x00000100',
    '--dtb_offset', '0x01f00000', '--os_version', '11.0.0',
    '--os_patch_level', '2022-06', '--cmdline', cmdline, '--output', str(image)], check=True)
if image.stat().st_size >= 64 * 1024**2:
    raise RuntimeError('Image exceeds confirmed boot partition size')

unpacked = base / 'roundtrip-boot'
result = subprocess.run([sys.executable, str(inspection / 'aosp-tools/unpack_bootimg.py'),
    '--boot_img', str(image), '--out', str(unpacked)], check=True, capture_output=True, text=True)
(out / 'cabecalho-verificado.txt').write_text(result.stdout)
checks = {
    'kernel_roundtrip': (unpacked / 'kernel').read_bytes() == (kernel_build / 'arch/arm64/boot/Image.gz').read_bytes(),
    'ramdisk_roundtrip': (unpacked / 'ramdisk').read_bytes() == (base / 'initramfs.cpio.gz').read_bytes(),
    'dtb_roundtrip': (unpacked / 'dtb').read_bytes() == (kernel_build / 'arch/arm64/boot/dts/qcom/sdm710-astro-base.dtb').read_bytes(),
    'ramdisk_gzip': gzip.decompress((base / 'initramfs.cpio.gz').read_bytes()) == raw_cpio,
}
if not all(checks.values()):
    raise RuntimeError('Image roundtrip verification failed')
manifest = {
    'purpose': 'RAM-only Linux diagnostic, not a complete Nura/Jellyfin installation',
    'tested_on_phone': False,
    'bootloader_unlock_or_flash_performed': False,
    'kernel_release': (kernel_build / 'include/config/kernel.release').read_text().strip(),
    'rootfs': json.loads((base / 'sources.json').read_text()),
    'image_bytes': image.stat().st_size,
    'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
    'ramdisk_files': file_count,
    'ramdisk_uncompressed_bytes': len(raw_cpio),
    'cmdline': cmdline,
    'checks': checks,
    'ssh': {'address': '172.16.42.1', 'authentication': 'dedicated public key only',
            'private_key_in_image': False, 'host_private_key_generated_in_ram_at_boot': True},
    'storage': 'No disk mount in startup; discovered block devices marked read-only at runtime',
    'debug_selinux_disabled': True,
    'original_dtbo_partition': 'Preserved; no replacement image or command provided',
}
(out / 'manifesto.json').write_text(json.dumps(manifest, indent=2) + '\n')
(out / 'SHA256SUMS.txt').write_text(manifest['image_sha256'] + '  ' + image.name + '\n')
print(json.dumps(manifest, indent=2))
