from pathlib import Path
import struct,subprocess
base=Path('outputs/instalacao-astro')
b=(base/'astro-build-5f461090967a163fd4c53610fbaf70d463033161cff70f79b20c03fc6faf7ba6.img').read_bytes()
p=struct.unpack_from('<I',b,36)[0];n=struct.unpack_from('<I',b,8)[0]
out=base/'usb-kernel-real';out.mkdir(exist_ok=True)
path=out/'kernel.bin';path.write_bytes(b[p:p+n])
r=subprocess.run(['bash','/home/USER/nura/kernel-astro/scripts/extract-ikconfig',str(path)],capture_output=True,check=True)
(out/'config.txt').write_bytes(r.stdout)
for line in r.stdout.decode().splitlines():
 if any(x in line for x in ('CONFIG_USB_CONFIGFS','CONFIG_USB_F_ACM','CONFIG_USB_F_ECM','CONFIG_USB_F_RNDIS','CONFIG_USB_GSI','CONFIG_USB_F_FS')):print(line)
