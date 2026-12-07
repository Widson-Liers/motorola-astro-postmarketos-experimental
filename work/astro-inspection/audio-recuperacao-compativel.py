import gzip, hashlib, struct
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[1]/"outputs/twrp-astro"
parts=Path.home()/"nura/twrp/publicado"
image=bytearray((out/"astro-audio-stock-kernel.img").read_bytes())
assert hashlib.sha256(image).hexdigest()=="a029b228a8f977d40942b2a8b8eff02363752d3d0e4fd27066f215cb25a61d69"
archive=gzip.decompress((parts/"ramdisk").read_bytes())
new=bytearray()
align=lambda value,size: (-value)%size
pos=0
changed=[]
while archive[pos:pos+6]==b"070701":
    hdr=bytearray(archive[pos:pos+110])
    size=int(hdr[54:62],16)
    namelen=int(hdr[94:102],16)
    name=archive[pos+110:pos+110+namelen]
    begin=pos+110+namelen
    begin+=align(begin,4)
    data=archive[begin:begin+size]
    path=name.rstrip(b"\0").decode()
    if path.startswith("vendor/lib/modules/1.1/") and path.endswith(".ko"):
        data=(here/"xfce-partes"/Path(path).name).read_bytes()
        changed.append(path)
    hdr[54:62]=f"{len(data):08x}".encode()
    new.extend(hdr+name)
    new.extend(bytes(align(len(new),4)))
    new.extend(data)
    new.extend(bytes(align(len(new),4)))
    pos=begin+size+align(begin+size,4)
    if path=="TRAILER!!!":break
assert len(changed)==3 and path=="TRAILER!!!"
new.extend(bytes(align(len(new),512)))
rd=gzip.compress(new,compresslevel=6,mtime=0)
page=4096
def pad(data):return data+bytes(align(len(data),page))
kernel=(Path.home()/"nura/stock-firmware-astro/unpacked-boot/kernel").read_bytes()
dtbo=(parts/"recovery_dtbo").read_bytes()
dtb=(parts/"dtb").read_bytes()
header=image[:page]
struct.pack_into("<I",header,16,len(rd))
struct.pack_into("<Q",header,1636,page+len(pad(kernel))+len(pad(rd)))
h=hashlib.sha1()
for part in [kernel,rd,b"",dtbo,dtb]:
    h.update(part);h.update(struct.pack("<I",len(part)))
header[576:596]=h.digest()
result=header+pad(kernel)+pad(rd)+pad(dtbo)+pad(dtb)
dest=out/"astro-audio-kernel-e-modulos.img"
dest.write_bytes(result)
print("Tamanho e SHA256",len(result),hashlib.sha256(result).hexdigest())
