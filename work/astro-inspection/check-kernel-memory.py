from pathlib import Path
import struct,gzip
p=Path('outputs/instalacao-astro/astro-build-3c9e875ec0a121a9ea889d8c3322bddb7d1eb23cff66f9013b9658f42a68cfcf.img')
b=p.read_bytes();page=struct.unpack_from('<I',b,36)[0];size=struct.unpack_from('<I',b,8)[0];raw=gzip.decompress(b[page:page+size]);print('original_kernel_bytes',len(raw),'image_size',struct.unpack_from('<Q',raw,16)[0],'kernel_addr',hex(struct.unpack_from('<I',b,12)[0]),'dtb_addr',hex(struct.unpack_from('<Q',b,1652)[0]),'ramdisk_addr',hex(struct.unpack_from('<I',b,20)[0]))
