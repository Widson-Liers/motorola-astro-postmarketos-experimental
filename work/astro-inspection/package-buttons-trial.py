"""Derive a RAM-only trial from the validated NCM image, preserving its kernel."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
OUT = ROOT / 'outputs/instalacao-astro'
EXPECTED = 'ba4feecd244ce7c93a41dc3cf56bed7da0523425f501498819f4bf9b83a7d420'
base = OUT / f'astro-kernel-ncm-{EXPECTED}.img'
sha = lambda data: hashlib.sha256(data).hexdigest()
image = base.read_bytes()
assert sha(image) == EXPECTED
page = struct.unpack_from('<I', image, 36)[0]
assert page == 4096
header = bytearray(image[:page])
parts, cursor = [], page
for field in (8, 16, 24, 1632, 1648):
    length = struct.unpack_from('<I', header, field)[0]
    parts.append(image[cursor:cursor+length])
    cursor += (length+page-1)//page*page
assert cursor == len(image)
archive = gzip.decompress(parts[1])
entries, cursor = [], 0
while True:
    h = bytearray(archive[cursor:cursor+110])
    assert h[:6] == b'070701'
    length, namesize = int(h[54:62],16), int(h[94:102],16)
    name = archive[cursor+110:cursor+109+namesize].decode()
    start = (cursor+110+namesize+3)&~3
    entries.append((h,name,archive[start:start+length]))
    cursor = (start+length+3)&~3
    if name == 'TRAILER!!!': break
original = {name:data for _,name,data in entries}
replacement = {}
needle = b'cp /astro-firmware-loader.py "$r/astro-firmware-loader.py"'
assert original['init'].count(needle) == 1
replacement['init'] = original['init'].replace(needle, needle+b'\ncp /astro-buttons.py "$r/astro-buttons.py"')
needle = b'dbus-run-session -- xfce4-session >/run/xfce.log 2>&1 &'
assert original['astro-native-session'].count(needle) == 1
replacement['astro-native-session'] = original['astro-native-session'].replace(needle, needle+b'\npython3 -u /astro-buttons.py >/run/astro-record/buttons.txt 2>&1 &')
replacement['astro-maint-watchdog.py'] = (SRC/'astro-maint-watchdog.py').read_bytes().replace(b'\r\n',b'\n')
replacement['astro-buttons.py'] = (SRC/'astro-buttons.py').read_bytes().replace(b'\r\n',b'\n')
for name,data in replacement.items():
    if name.endswith('.py'):
        compile(data, name, 'exec')
    else:
        subprocess.run(['sh','-n'],input=data,check=True)
rebuilt = bytearray()
template = next(h for h,name,_ in entries if name == 'astro-firmware-loader.py')
entries.insert(-1,(bytearray(template),'astro-buttons.py',b''))
for h,name,data in entries:
    data = replacement.get(name,data)
    encoded = name.encode()+b'\0'
    h[54:62] = f'{len(data):08x}'.encode()
    h[94:102] = f'{len(encoded):08x}'.encode()
    rebuilt.extend(h+encoded)
    rebuilt.extend(bytes(-len(rebuilt)%4))
    rebuilt.extend(data)
    rebuilt.extend(bytes(-len(rebuilt)%4))
rebuilt.extend(bytes(-len(rebuilt)%512))
parts[1] = gzip.compress(rebuilt,compresslevel=6,mtime=0)
struct.pack_into('<I',header,16,len(parts[1]))
struct.pack_into('<Q',header,1636,page+sum((len(p)+page-1)//page*page for p in parts[:3]))
identity = hashlib.sha1()
for part in parts: identity.update(part+struct.pack('<I',len(part)))
header[576:596] = identity.digest()
result = header+b''.join(part+bytes(-len(part)%page) for part in parts)
assert len(result)<64*1024*1024
target = OUT/f'astro-buttons-{sha(result)}.img'
target.write_bytes(result)
# Read back and compare every preserved boot component and every CPIO payload.
verify = target.read_bytes()
assert sha(verify) == sha(result)
pos = page
for index,field in enumerate((8,16,24,1632,1648)):
    size = struct.unpack_from('<I',verify,field)[0]
    assert verify[pos:pos+size] == parts[index]
    pos += (size+page-1)//page*page
report = {'base_sha256':EXPECTED,'image':target.name,'sha256':sha(result),
          'kernel_unchanged':True,'kernel_sha256':sha(parts[0]),
          'changed_files':{name:sha(data) for name,data in replacement.items()},
          'unchanged_files':len(original)-3,'status':'validated on PC; not booted'}
active = OUT/'active-image.json'
previous = json.loads(active.read_text())
backup = OUT/'buttons-previous-active.json'
if not backup.exists(): backup.write_text(json.dumps(previous,indent=2)+'\n')
manifest = dict(previous)
manifest.update(report)
manifest.update(maintenance=True,base_image=base.name)
(OUT/'buttons-packaging-validation.json').write_text(json.dumps(report,indent=2)+'\n')
active.write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(report,indent=2))
