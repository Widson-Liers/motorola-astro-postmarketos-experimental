"""Validate each slot's signed AVB descriptors against read-only device bytes."""
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
KEYS=ROOT/'outputs/instalacao-astro/maintenance/keys'
sys.path.insert(0,str(Path(__file__).resolve().parent/'aosp-tools'))
import avbtool
avb=avbtool.Avb()
partitions=json.loads((OUT/'partition-map.json').read_text())
report={'slots':{},'scope':'signed boot/hash and logical dm-verity descriptors; excludes userdata, RPMB and OEM lock eligibility'}

def save():
    (OUT/'signed-partition-verification.json').write_text(json.dumps(report,indent=2)+'\n')

def parse(path):
    image=avbtool.ImageHandler(str(path),read_only=True)
    footer,h,descriptors,_=avb._parse_image(image)
    start=footer.vbmeta_offset if footer else 0
    image.seek(start);blob=image.read(h.SIZE+h.authentication_data_block_size+h.auxiliary_data_block_size)
    image.seek(start+h.SIZE+h.authentication_data_block_size+h.public_key_offset)
    key=image.read(h.public_key_size)
    return image,h,descriptors,blob,key

original=parse(Path('/home/USER/nura/stock-firmware-astro/vbmeta.img'))
trusted_key=original[4]
with tempfile.TemporaryDirectory(prefix='astro-audit-verify-') as temporary:
    identity=Path(temporary)/'identity';shutil.copyfile(KEYS/'id_ed25519',identity);identity.chmod(0o600)
    prefix=['ssh','-i',str(identity),'-p','2222','-o','BatchMode=yes','-o','ConnectTimeout=8',
        '-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','-o','StrictHostKeyChecking=yes',
        '-o',f'UserKnownHostsFile={KEYS/"known_hosts"}','-o','HostKeyAlias=[172.16.42.1]:2222','root@172.16.42.1']
    def remote(command):
        return subprocess.check_output(prefix+[command],timeout=30)
    def copy_range(device,offset,size,out):
        assert device in partitions.values() and offset>=0 and size>0
        unit=4096 if offset%4096==0 else 512
        assert offset%unit==0
        count=math.ceil(size/unit)
        command=f'test "$(blockdev --getro {device})" = 1 && dd if={device} bs={unit} skip={offset//unit} count={count} 2>/dev/null'
        proc=subprocess.Popen(prefix+[command],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        remaining=size;received=0;started=time.monotonic();last=started
        while remaining:
            data=proc.stdout.read(min(2**20,remaining))
            if not data:break
            out.write(data);received+=len(data);remaining-=len(data)
            if time.monotonic()-last>25:
                print(f'  read {received//2**20}/{size//2**20} MiB',flush=True);last=time.monotonic()
        # Drain alignment padding before waiting so the producer cannot block.
        tail=proc.stdout.read();error=proc.stderr.read();code=proc.wait(timeout=30)
        assert code==0 and remaining==0 and len(tail)<unit,(code,remaining,error)
    raw=remote('head -c 1048576 '+partitions['super'])
    geometry=raw[4096:8192];magic,gs=struct.unpack_from('<II',geometry)
    assert magic==0x616c4467 and 52<=gs<=4096
    check=bytearray(geometry[:gs]);check[8:40]=bytes(32)
    assert hashlib.sha256(check).digest()==geometry[8:40]
    maximum,slots=struct.unpack_from('<II',geometry,40)
    assert slots>=2 and 0<maximum<=2**18
    metadata=raw[12288+maximum:12288+2*maximum]
    magic,major,minor,hsize=struct.unpack_from('<IHHI',metadata)
    assert magic==0x414c5030 and major==10 and minor<=2
    check=bytearray(metadata[:hsize]);check[12:44]=bytes(32)
    assert hashlib.sha256(check).digest()==metadata[12:44]
    tsize=struct.unpack_from('<I',metadata,44)[0];tables=metadata[hsize:hsize+tsize]
    assert hashlib.sha256(tables).digest()==metadata[48:80]
    poff,pcount,psize=struct.unpack_from('<III',metadata,80)
    eoff,ecount,esize=struct.unpack_from('<III',metadata,92)
    assert psize==52 and esize==24
    logical={}
    for i in range(pcount):
        entry=tables[poff+i*psize:poff+(i+1)*psize]
        name=entry[:36].split(b'\0')[0].decode()
        _,first,count,_=struct.unpack_from('<IIII',entry,36)
        assert first+count<=ecount
        extents=[]
        for j in range(first,first+count):
            sectors,kind,target,source=struct.unpack_from('<QIQI',tables,eoff+j*esize)
            assert kind in (0,1) and source==0
            extents.append((sectors*512,kind,target*512))
        logical[name]=extents
    (OUT/'logical-map.json').write_text(json.dumps(logical,indent=2)+'\n')
    for slot in ('b','a'):
        image,h,descriptors,blob,key=parse(OUT/f'vbmeta_{slot}.img')
        item={'signature_valid':avbtool.verify_vbmeta_signature(h,blob),'manufacturer_key_matches':key==trusted_key,
              'flags':h.flags,'rollback_index':h.rollback_index,'properties':{},'partitions':{}}
        report['slots'][slot]=item;save()
        assert item['signature_valid'] and item['manufacturer_key_matches'] and h.flags==0
        for d in descriptors:
            if isinstance(d,avbtool.AvbPropertyDescriptor):item['properties'][str(d.key)]=str(d.value)
        directory=OUT/f'slot-{slot}';directory.mkdir(exist_ok=True)
        for d in descriptors:
            if not isinstance(d,(avbtool.AvbHashDescriptor,avbtool.AvbHashtreeDescriptor)):continue
            name=d.partition_name;assert re.fullmatch(r'[a-zA-Z0-9_]+',name)
            print('Verifying',slot,name,flush=True)
            if isinstance(d,avbtool.AvbHashDescriptor) and slot=='b' and name in ('boot','dtbo','recovery'):
                prior=json.loads((OUT/'partition-comparison.json').read_text())['partitions'][name+'_b']
                assert prior['matches_original_package']
                assert d.verify('/home/USER/nura/stock-firmware-astro','.img',{},image,False)
                item['partitions'][name]={'verified':True,'method':'device bytes match original package; original matches identical signed vbmeta'}
                save();continue
            target=directory/(name+'.img')
            needed=d.image_size if isinstance(d,avbtool.AvbHashDescriptor) else max(d.image_size,d.tree_offset+d.tree_size)
            if not target.exists() or target.stat().st_size!=needed:
                assert shutil.disk_usage(directory).free>needed+512*2**20
                partial=target.with_suffix('.partial')
                with partial.open('wb') as output:
                    if name+'_'+slot in partitions:
                        copy_range(partitions[name+'_'+slot],0,needed,output)
                    else:
                        extents=logical[name+'_'+slot];remaining=needed
                        for length,kind,offset in extents:
                            size=min(remaining,length)
                            if size<=0:break
                            if kind==0:copy_range(partitions['super'],offset,size,output)
                            else:output.seek(size,1)
                            remaining-=size
                        assert remaining==0
                        output.truncate(needed)
                partial.replace(target)
            passed=d.verify(str(directory),'.img',{},image,False)
            item['partitions'][name]={'verified':bool(passed),'bytes_checked':needed,'method':type(d).__name__}
            save()
            if not passed:raise RuntimeError(f'Signed partition verification failed: {name}_{slot}')
        item['all_descriptors_verified']=True;save()
    print('Both slots signed descriptors verified; no lock/flash/erase performed',flush=True)
