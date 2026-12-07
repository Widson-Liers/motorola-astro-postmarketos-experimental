import hashlib,struct,json
from pathlib import Path
base=Path('outputs/instalacao-astro')
manifest=json.loads((base/'active-image.json').read_text())
paths=[Path('outputs/twrp-astro/astro-audio-kernel-e-modulos.img'),base/manifest['image']]
for p in paths:
 b=p.read_bytes(); page=struct.unpack_from('<I',b,36)[0]; n=struct.unpack_from('<I',b,8)[0]
 print(p.name, 'kernel_bytes',n,'kernel_sha256',hashlib.sha256(b[page:page+n]).hexdigest())
