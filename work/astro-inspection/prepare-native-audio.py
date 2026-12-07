"""Validate original audio module ABI, then sign with the current kernel key."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[2]
SRC=Path(__file__).resolve().parent
OUT=ROOT/'outputs/instalacao-astro/audio-nativo'
BUILD=Path('/home/USER/nura/kernel-build-ncm-signature')
spec=importlib.util.spec_from_file_location('package',SRC/'package-ncm-kernel.py')
package=importlib.util.module_from_spec(spec);spec.loader.exec_module(package)
order=(SRC/'xfce-partes/audio-order.txt').read_text().splitlines()
assert len(order)==29
original={}
with tarfile.open(OUT/'vendor-modules.tar.gz') as archive:
    for item in archive.getmembers():
        if item.isfile() and item.name.startswith('lib/modules/') and Path(item.name).name in order:
            original[Path(item.name).name]=archive.extractfile(item).read()
assert set(original)==set(order)
symvers={line.split()[1]:int(line.split()[0],16) for line in (BUILD/'Module.symvers').read_text().splitlines()}
for data in original.values():
    for name,crc in package.external_exports(data).items():
        assert name not in symvers or symvers[name]==crc, name
        symvers[name]=crc
report=[]
for name in order:
    data=original[name]
    sections=package.sections(data)
    vermagic=next(item.decode().split('=',1)[1] for item in sections['.modinfo'].split(b'\0') if item.startswith(b'vermagic='))
    assert vermagic.split()[0]=='4.9.227-perf+'
    versions=sections['__versions']
    mismatch=[]
    for pos in range(0,len(versions),64):
        crc=struct.unpack_from('<Q',versions,pos)[0]&0xffffffff
        symbol=versions[pos+8:pos+64].split(b'\0')[0].decode()
        if symvers.get(symbol)!=crc:
            mismatch.append({'symbol':symbol,'module_crc':hex(crc),'kernel_crc':hex(symvers.get(symbol,0))})
    report.append({'name':name,'sha256_original':hashlib.sha256(data).hexdigest(),'mismatches':mismatch})
(OUT/'module-abi.json').write_text(json.dumps(report,indent=2)+'\n')
assert not any(item['mismatches'] for item in report),'Audio ABI incompatible; nothing signed or loaded'
signed=OUT/'signed';signed.mkdir(exist_ok=True)
certificate=BUILD/'certs/signing_key.x509'
kernel=(BUILD/'arch/arm64/boot/Image.gz').read_bytes()
import gzip
assert certificate.read_bytes() in gzip.decompress(kernel)
pem=OUT/'signer-public.pem'
subprocess.run(['openssl','x509','-inform','DER','-in',str(certificate),'-out',str(pem)],check=True)
for item in report:
    name=item['name'];target=signed/name;target.write_bytes(original[name])
    subprocess.run([str(BUILD/'scripts/sign-file'),'sha512',str(BUILD/'certs/signing_key.pem'),str(certificate),str(target)],check=True)
    data=target.read_bytes()
    # sign-file appends a signature. Compare the entire original byte sequence;
    # SHT_NOBITS (.bss) has no bytes and must not be sliced as file content.
    assert data.startswith(original[name])
    magic=b'~Module signature appended~\n'
    assert data.endswith(magic)
    footer=data[-len(magic)-12:-len(magic)]
    length=struct.unpack_from('>I',footer,8)[0];pos=len(data)-len(magic)-12-length
    (OUT/'content.bin').write_bytes(data[:pos]);(OUT/'signature.der').write_bytes(data[pos:pos+length])
    subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in',str(OUT/'signature.der'),'-content',str(OUT/'content.bin'),'-certfile',str(pem),'-noverify','-out','/dev/null'],check=True,capture_output=True)
    item['sha256_signed']=hashlib.sha256(data).hexdigest()
    item['signature_verified']=True
with tarfile.open(OUT/'audio-signed.tar.gz','w:gz') as archive:
    for name in order: archive.add(signed/name,arcname=name)
(OUT/'validation.json').write_text(json.dumps({'kernel_sha256':hashlib.sha256(kernel).hexdigest(),'module_count':len(report),'modules':report},indent=2)+'\n')
print(f'{len(report)} audio modules: ABI and signatures verified; ELF sections unchanged; not loaded yet')
