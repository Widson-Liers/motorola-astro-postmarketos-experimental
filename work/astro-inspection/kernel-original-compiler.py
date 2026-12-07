from pathlib import Path
import struct,gzip,re
b=Path('outputs/instalacao-astro/astro-build-3c9e875ec0a121a9ea889d8c3322bddb7d1eb23cff66f9013b9658f42a68cfcf.img').read_bytes();p=struct.unpack_from('<I',b,36)[0];n=struct.unpack_from('<I',b,8)[0];raw=gzip.decompress(b[p:p+n]);m=re.search(b'Linux version [^\0]+',raw);print(m.group().decode(errors='replace') if m else 'banner absent')
