"""Read and validate Android liblp metadata; optionally copy vendor_b into RAM."""
import hashlib
import json
from pathlib import Path
import struct
import sys

device = Path('/dev/mmcblk0p77')
assert 'PARTNAME=super' in Path('/sys/class/block/mmcblk0p77/uevent').read_text()
with device.open('rb', buffering=0) as disk:
    disk.seek(4096)
    geometry = disk.read(4096)
    magic, size = struct.unpack_from('<II',geometry)
    assert magic == 0x616c4467 and 52 <= size <= 4096
    checksum = bytearray(geometry[:size]); checksum[8:40]=bytes(32)
    assert hashlib.sha256(checksum).digest() == geometry[8:40]
    maximum, slots = struct.unpack_from('<II',geometry,40)
    assert 512 <= maximum <= 2**20 and 2 <= slots <= 3
    # Read the active B slot metadata, never change its mappings or attributes.
    disk.seek(12288+maximum)
    metadata = disk.read(maximum)
    magic,major,minor,hsize = struct.unpack_from('<IHHI',metadata)
    assert magic == 0x414c5030 and major == 10 and minor <= 2
    assert 128 <= hsize <= 256
    check = bytearray(metadata[:hsize]); check[12:44]=bytes(32)
    assert hashlib.sha256(check).digest() == metadata[12:44]
    tsize = struct.unpack_from('<I',metadata,44)[0]
    tables = metadata[hsize:hsize+tsize]
    assert hashlib.sha256(tables).digest() == metadata[48:80]
    poff,pcount,psize = struct.unpack_from('<III',metadata,80)
    eoff,ecount,esize = struct.unpack_from('<III',metadata,92)
    assert psize == 52 and esize == 24
    partitions = {}
    for i in range(pcount):
        entry=tables[poff+i*psize:poff+(i+1)*psize]
        name=entry[:36].split(b'\0')[0].decode()
        _,first,count,_=struct.unpack_from('<IIII',entry,36)
        assert first+count <= ecount
        extents=[]
        for j in range(first,first+count):
            sectors,kind,target,source=struct.unpack_from('<QIQI',tables,eoff+j*esize)
            assert kind in (0,1) and source == 0
            extents.append({'sectors':sectors,'type':kind,'target_sector':target})
        partitions[name]=extents
    print(json.dumps(partitions,indent=2),flush=True)
    if '--copy' in sys.argv:
        extents=partitions['vendor_b']
        total=sum(e['sectors']*512 for e in extents)
        assert 0 < total <= 1024**3
        with open('/run/vendor-audio.img','wb') as out:
            for e in extents:
                remaining=e['sectors']*512
                disk.seek(e['target_sector']*512)
                while remaining:
                    size=min(remaining,2**20)
                    block=disk.read(size) if e['type']==0 else bytes(size)
                    assert len(block)==size
                    out.write(block)
                    remaining-=size
        print('vendor_b copied read-only to RAM:',total,flush=True)
