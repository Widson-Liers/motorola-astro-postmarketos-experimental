import gzip,hashlib,json,struct
from pathlib import Path
base=Path('outputs/instalacao-astro')
manifest=json.loads((base/'active-image.json').read_text())
def unpack(path):
 b=path.read_bytes();p=struct.unpack_from('<I',b,36)[0];k,n=struct.unpack_from('<I4xI',b,8);s=p+(k+p-1)//p*p;raw=gzip.decompress(b[s:s+n]);pos=0;files={}
 while True:
  h=raw[pos:pos+110];l=int(h[94:102],16);n=int(h[54:62],16);name=raw[pos+110:pos+109+l].decode();s=(pos+110+l+3)&~3;files[name]=raw[s:s+n];pos=(s+n+3)&~3
  if name=='TRAILER!!!':break
 return b[p:p+k],files
ka,a=unpack(base/'astro-build-5f461090967a163fd4c53610fbaf70d463033161cff70f79b20c03fc6faf7ba6.img')
kb,b=unpack(base/manifest['image'])
assert ka==kb
for name in ('astro-firmware-loader.py','astro-himax-firmware.sha256','vendor/firmware/hlt_Himax_firmware.bin','astro-modesetting.so'):
 assert a[name]==b[name],name
assert b'astro-usb-repair.sh' in b['init']
assert b['astro-usb-repair.sh']==Path('work/astro-inspection/usb-reparar.sh').read_bytes().replace(b'\r\n',b'\n')
print('Kernel, firmware HLT, helper de toque e driver de video identicos a base funcional. Script USB incluido e transportado pela rotina init.')

