from pathlib import Path
import hashlib
import json
import subprocess
import sys

inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
v2_dir = workspace / 'outputs/imagem-diagnostico-astro-v2'
v2 = json.loads((v2_dir / 'manifesto.json').read_text())
base = Path('/home/USER/nura/diagnostic-v3')
base.mkdir(exist_ok=True)
parts = base / 'from-v2'
subprocess.run([sys.executable, str(inspection / 'aosp-tools/unpack_bootimg.py'),
    '--boot_img', str(v2_dir / 'astro-diagnostic-v2-stock-kernel.img'),
    '--out', str(parts)], check=True, capture_output=True)
stock = Path('/home/USER/nura/stock-firmware-astro')
merged = base / 'sdm710-astro-dvt1a-merged.dtb'
subprocess.run(['fdtoverlay', '-i', str(stock / 'unpacked-boot/dtb'),
    '-o', str(merged), str(stock / 'dtbo-entries/1.dtbo')], check=True)
out = workspace / 'outputs/imagem-diagnostico-astro-v3'
out.mkdir(exist_ok=True)
image = out / 'astro-diagnostic-v3-merged-dtb.img'
subprocess.run([sys.executable, str(inspection / 'aosp-tools/mkbootimg.py'),
    '--kernel', str(parts / 'kernel'), '--ramdisk', str(parts / 'ramdisk'),
    '--dtb', str(merged), '--header_version', '2', '--pagesize', '4096',
    '--base', '0x00000000', '--kernel_offset', '0x00008000',
    '--ramdisk_offset', '0x01000000', '--second_offset', '0x00000000',
    '--tags_offset', '0x00000100', '--dtb_offset', '0x01f00000',
    '--os_version', '11.0.0', '--os_patch_level', '2022-06',
    '--cmdline', v2['cmdline'], '--output', str(image)], check=True)
roundtrip = base / 'roundtrip'
header = subprocess.check_output([sys.executable, str(inspection / 'aosp-tools/unpack_bootimg.py'),
    '--boot_img', str(image), '--out', str(roundtrip)], text=True)
checks = {
    'kernel_identical_to_v2': (roundtrip / 'kernel').read_bytes() == (parts / 'kernel').read_bytes(),
    'ramdisk_identical_to_v2': (roundtrip / 'ramdisk').read_bytes() == (parts / 'ramdisk').read_bytes(),
    'merged_dtb_roundtrip': (roundtrip / 'dtb').read_bytes() == merged.read_bytes(),
    'under_64_mib': image.stat().st_size < 64 * 1024**2,
}
if not all(checks.values()): raise RuntimeError('Verification failed')
manifest = {
    'purpose': 'Controlled comparison: v2 unchanged except pre-applied DVT1A hardware overlay',
    'image_bytes': image.stat().st_size,
    'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
    'merged_dtb_bytes': merged.stat().st_size,
    'merged_dtb_sha256': hashlib.sha256(merged.read_bytes()).hexdigest(),
    'checks': checks, 'cmdline': v2['cmdline'],
    'usb': 'Same transmit-only serial marker and two-minute userspace timer as v2',
    'hypothesis': 'Temporary boot may omit applying the separate DTBO partition; not yet confirmed',
    'tested_on_phone': False,
}
(out / 'manifesto.json').write_text(json.dumps(manifest, indent=2) + '\n')
(out / 'cabecalho.txt').write_text(header)
(out / 'SHA256SUMS.txt').write_text(manifest['image_sha256'] + '  ' + image.name + '\n')
print(json.dumps(manifest, indent=2))
