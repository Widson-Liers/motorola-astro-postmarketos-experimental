from pathlib import Path
import gzip, hashlib, json, struct, subprocess

inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
base = Path('/home/USER/nura/stock-firmware-astro')
report = {}
for label, image in [('stock', base / 'boot.img'), ('v2', workspace / 'outputs/imagem-diagnostico-astro-v2/astro-diagnostic-v2-stock-kernel.img'), ('v3', workspace / 'outputs/imagem-diagnostico-astro-v3/astro-diagnostic-v3-merged-dtb.img')]:
    data = image.read_bytes()
    values = struct.unpack_from('<10I', data, 8)
    ksize,kaddr,rsize,raddr,ssize,saddr,taddr,page,version,osversion = values
    offset = page + ((ksize+page-1)//page)*page
    ramdisk = gzip.decompress(data[offset:offset+rsize])
    pos = 0
    entries = {}
    while pos+110 <= len(ramdisk):
        assert ramdisk[pos:pos+6] == b'070701', (label,pos)
        fields=[int(ramdisk[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
        size,nsize=fields[6],fields[11]
        name=ramdisk[pos+110:pos+110+nsize-1].decode()
        start=(pos+110+nsize+3)&~3
        content=ramdisk[start:start+size]
        entries[name]=(fields, content)
        pos=(start+size+3)&~3
        if name=='TRAILER!!!': break
    init = entries.get('init', entries.get('./init'))
    info={'header': dict(zip(['kernel_size','kernel_addr','ramdisk_size','ramdisk_addr','second_size','second_addr','tags_addr','page_size','header_version','os_version'],values)), 'cpio_entries':len(entries)}
    if init:
        info['init_mode']=oct(init[0][1])
        info['init_size']=len(init[1])
        info['init_magic']=repr(init[1][:40])
        info['init_crlf_count']=init[1].count(b'\r\n')
        info['init_bom']=init[1].startswith(b'\xef\xbb\xbf')
    if label != 'stock':
        bb=entries['bin/busybox'][1]
        info['busybox_elf_machine']=struct.unpack_from('<H',bb,18)[0]
        info['busybox_mode']=oct(entries['bin/busybox'][0][1])
        info['busybox_sha256']=hashlib.sha256(bb).hexdigest()
        info['init_sha256']=hashlib.sha256(init[1]).hexdigest()
        assert init[1].startswith(b'#!/bin/busybox sh\n') and b'\r' not in init[1]
        assert info['busybox_elf_machine']==183
    report[label]=info
out=workspace/'outputs/investigacao-inicializacao-astro'
out.mkdir(exist_ok=True)
(out/'auditoria-imagens.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
