"""Prepare a separate, minimal RAM audit; does not select it or touch the phone."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SRC=Path(__file__).resolve().parent
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
FILES=ROOT/'outputs/instalacao-astro'
BASE=FILES/'astro-kernel-ncm-ba4feecd244ce7c93a41dc3cf56bed7da0523425f501498819f4bf9b83a7d420.img'
sha=lambda data:hashlib.sha256(data).hexdigest()
image=BASE.read_bytes()
assert sha(image)=='ba4feecd244ce7c93a41dc3cf56bed7da0523425f501498819f4bf9b83a7d420'
page=struct.unpack_from('<I',image,36)[0];assert page==4096
header=bytearray(image[:page]);parts=[];cursor=page
for field in (8,16,24,1632,1648):
    size=struct.unpack_from('<I',header,field)[0]
    parts.append(image[cursor:cursor+size]);cursor+=(size+page-1)//page*page
busybox=(SRC/'busybox-diagnostic-arm64').read_bytes()
applets=subprocess.check_output(['qemu-aarch64',str(SRC/'busybox-diagnostic-arm64'),'--list'],text=True).splitlines()
assert all(name in applets for name in ('blockdev','mdev','mount','sha256sum','reboot','sh','ip'))
init=(SRC/'audit-readonly-init.sh').read_bytes().replace(b'\r\n',b'\n')
usb=(SRC/'usb-reparar.sh').read_bytes().replace(b'\r\n',b'\n')
guard=b'''grep -qx 'ID="postmarketos"' /etc/os-release'''
assert usb.count(guard)==1
usb=usb.replace(guard,b'''grep -qx 'ID="astro-audit"' /etc/os-release''')
for script in (init,usb): subprocess.run(['sh','-n'],input=script,check=True)
content={
 'init':(0o100755,init),'busybox':(0o100755,busybox),
 'audit-usb.sh':(0o100755,usb),'etc/os-release':(0o100644,b'ID="astro-audit"\n'),
 'etc/passwd':(0o100644,b'root:x:0:0:root:/root:/bin/sh\n'),
 'etc/shadow':(0o100600,b'root::0:0:99999:7:::\n'),
 'etc/group':(0o100644,b'root:x:0:\n'),
 'astro-maint-runtime.tar.gz':(0o100600,(FILES/'maintenance/runtime.tar.gz').read_bytes()),
 'astro-maint-authorized.pub':(0o100600,(FILES/'maintenance/keys/id_ed25519.pub').read_bytes()),
 'astro-maint-host-key':(0o100600,(FILES/'maintenance/keys/host_ed25519').read_bytes()),
}
for path in ('bin','sbin','usr','usr/bin','usr/sbin','etc','proc','sys','dev','run','tmp','root','config'):
    content[path]=(0o040755,b'')
content['bin/sh']=(0o120777,b'/busybox')
archive=bytearray()
# The kernel's initramfs extractor needs each parent directory before its files.
ordered=sorted(content.items(),key=lambda item:(0 if item[1][0]&0o170000==0o040000 else 1,item[0].count('/'),item[0]))
seen={''}
for name,(mode,data) in ordered:
    parent=str(Path(name).parent)
    assert parent=='.' or parent in seen, ('Missing parent directory before file',name)
    if mode&0o170000==0o040000: seen.add(name)
for index,(name,(mode,data)) in enumerate(ordered+[('TRAILER!!!',(0,b''))]):
    encoded=name.encode()+b'\0'
    values=(index+1,mode,0,0,1,0,len(data),0,0,0,0,len(encoded),0)
    h=b'070701'+b''.join(f'{v:08x}'.encode() for v in values)
    assert len(h)==110
    archive.extend(h+encoded);archive.extend(bytes(-len(archive)%4))
    archive.extend(data);archive.extend(bytes(-len(archive)%4))
archive.extend(bytes(-len(archive)%512))
# Independent round-trip: validate CPIO lengths, paths, contents, and order.
position=0;unpacked={};parents={''}
while True:
    h=archive[position:position+110]
    assert h[:6]==b'070701'
    size=int(h[54:62],16);nsize=int(h[94:102],16);mode=int(h[14:22],16)
    name=archive[position+110:position+109+nsize].decode()
    start=(position+110+nsize+3)&~3
    data=bytes(archive[start:start+size]);position=(start+size+3)&~3
    if name=='TRAILER!!!':break
    assert str(Path(name).parent)=='.' or str(Path(name).parent) in parents,name
    if mode&0o170000==0o040000:parents.add(name)
    assert name not in unpacked
    unpacked[name]=(mode,data)
assert unpacked==content
parts[1]=gzip.compress(archive,compresslevel=6,mtime=0)
struct.pack_into('<I',header,16,len(parts[1]))
struct.pack_into('<Q',header,1636,page+sum((len(p)+page-1)//page*page for p in parts[:3]))
identity=hashlib.sha1()
for part in parts:identity.update(part+struct.pack('<I',len(part)))
header[576:596]=identity.digest()
result=header+b''.join(part+bytes(-len(part)%page) for part in parts)
target=OUT/f'audit-readonly-{sha(result)}.img'
target.write_bytes(result)
report={'image':target.name,'sha256':sha(result),'bytes':len(result),'kernel_sha256':sha(parts[0]),
        'kernel_dtb_dtbo_second_preserved':True,'no_storage_mounts':True,
        'block_devices_set_readonly_before_ssh':True,'connection_timeout_seconds':180,
        'maximum_session_seconds':1800,'shell_syntax_checked':True,'busybox_applets_checked':True,
        'cpio_roundtrip_and_parent_order_checked':True,
        'phone_boot_tested':False,'contains_private_host_key':True}
(OUT/'audit-image.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'.gitignore').write_text('audit-readonly-*.img\n')
print(json.dumps(report,indent=2))
