import gzip,struct,hashlib,json
from pathlib import Path
base=Path('outputs/instalacao-astro')
def inspect(name):
 b=(base/name).read_bytes(); page=struct.unpack_from('<I',b,36)[0]; p=page; parts=[]
 for f in (8,16,24,1632,1648):
  n=struct.unpack_from('<I',b,f)[0]; parts.append(b[p:p+n]); p+=(n+page-1)//page*page
 raw=gzip.decompress(parts[1]); entries={}; pos=0
 while True:
  h=raw[pos:pos+110]; assert h[:6]==b'070701'; n=int(h[94:102],16); size=int(h[54:62],16)
  path=raw[pos+110:pos+109+n].decode(); start=(pos+110+n+3)&~3; data=raw[start:start+size]; pos=(start+size+3)&~3
  entries[path]=hashlib.sha256(data).hexdigest()
  if path=='TRAILER!!!':break
 return [hashlib.sha256(x).hexdigest() for x in parts],entries
old,a=inspect('astro-himax-firmware-ram.img'); new,b=inspect('astro-himax-capture-ram.img')
report={'non_ramdisk_parts_equal':all(old[i]==new[i] for i in (0,2,3,4)), 'changed_entries':[k for k in a if k in b and a[k]!=b[k]], 'added_entries':[k for k in b if k not in a], 'removed_entries':[k for k in a if k not in b], 'init_equal':a.get('init')==b.get('init')}
out=base/'testes/eca2695a63bb497bbbdf62171cd446d7/image-comparison.json';out.write_text(json.dumps(report,indent=2)); print(out.read_text())
