from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

tools = Path(__file__).resolve().parent / 'aosp-tools'
stock = Path('/home/USER/nura/stock-firmware-astro/recovery.img')
with TemporaryDirectory() as directory:
    parts = Path(directory)
    header = subprocess.check_output([sys.executable, tools/'unpack_bootimg.py',
        '--boot_img', stock, '--out', parts], text=True)
    cmdline = header.split('command line args: ', 1)[1].splitlines()[0]
    image = parts/'reproduced.img'
    subprocess.run([sys.executable, tools/'mkbootimg.py', '--kernel', parts/'kernel',
        '--ramdisk', parts/'ramdisk', '--dtb', parts/'dtb', '--recovery_dtbo',
        parts/'recovery_dtbo', '--header_version', '2', '--pagesize', '4096',
        '--base', '0', '--kernel_offset', '0x8000', '--ramdisk_offset', '0x1000000',
        '--second_offset', '0', '--tags_offset', '0x100', '--dtb_offset', '0x1f00000',
        '--os_version', '11.0.0', '--os_patch_level', '2022-06', '--cmdline',
        cmdline, '--output', image], check=True)
    rebuilt = image.read_bytes()
    assert stock.read_bytes()[:len(rebuilt)] == rebuilt
    print(f'Recovery payload reproduced: {len(rebuilt)} bytes identical.')
