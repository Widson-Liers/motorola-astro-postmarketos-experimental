"""Verify boot structure, preserved ramdisk payloads and module signatures offline."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/instalacao-astro/ncm-signature-fix'
BUILD = Path('/home/USER/nura/kernel-build-ncm-signature')
spec = importlib.util.spec_from_file_location('package', ROOT/'work/astro-inspection/package-ncm-kernel.py')
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


def unpack(path):
    image = path.read_bytes()
    header = image[:4096]
    assert image[:8] == b'ANDROID!' and struct.unpack_from('<II',header,36)==(4096,2)
    cursor, parts = 4096, []
    for field in (8,16,24,1632,1648):
        n = struct.unpack_from('<I',header,field)[0]
        parts.append(image[cursor:cursor+n])
        cursor += (n+4095)//4096*4096
    assert cursor == len(image)
    identity = hashlib.sha1()
    for p in parts:
        identity.update(p+struct.pack('<I',len(p)))
    assert header[576:596] == identity.digest()
    archive = gzip.decompress(parts[1])
    cursor, entries = 0, {}
    while True:
        h = archive[cursor:cursor+110]
        assert h[:6] == b'070701'
        n,l = int(h[54:62],16),int(h[94:102],16)
        name = archive[cursor+110:cursor+109+l].decode()
        start = (cursor+110+l+3)&~3
        assert name not in entries
        entries[name] = archive[start:start+n]
        cursor = (start+n+3)&~3
        if name == 'TRAILER!!!': break
    return parts,entries


manifest = json.loads((OUT/'candidate-image.json').read_text())
candidate = ROOT/'outputs/instalacao-astro'/manifest['image']
assert hashlib.sha256(candidate.read_bytes()).hexdigest() == manifest['sha256']
old,a = unpack(package.BASE)
new,b = unpack(candidate)
assert set(a)==set(b)
assert all(old[i]==new[i] for i in (2,3,4))
certificate = (BUILD/'certs/signing_key.x509').read_bytes()
assert certificate in gzip.decompress(new[0]), 'Signing certificate not embedded in kernel'
pem = OUT/'kernel-signing-public.pem'
subprocess.run(['openssl','x509','-inform','DER','-in',str(BUILD/'certs/signing_key.x509'),'-out',str(pem)],check=True)
magic = b'~Module signature appended~\n'
verified = []
for name in a:
    if not name.endswith('.ko'):
        assert a[name]==b[name],name
        continue
    assert package.sections(a[name])==package.sections(b[name]), 'Module ELF changed: '+name
    data = b[name]
    assert data.endswith(magic)
    footer = data[-len(magic)-12:-len(magic)]
    siglen = struct.unpack_from('>I',footer,8)[0]
    pos = len(data)-len(magic)-12-siglen
    payload = OUT/'module-signature-content.bin'
    signature = OUT/'module-signature.der'
    payload.write_bytes(data[:pos])
    signature.write_bytes(data[pos:pos+siglen])
    result = subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in',str(signature),
                            '-content',str(payload),'-certfile',str(pem),'-noverify','-out','/dev/null'],capture_output=True)
    assert result.returncode==0,(name,result.stderr.decode())
    verified.append(name)
report = {'boot_id_gzip_cpio':'passed','dtb_dtbo_second_stage':'unchanged',
          'non_module_ramdisk_files':'unchanged','module_elf_sections':'unchanged',
          'module_signatures_verified':verified,'signer_certificate_embedded':True,
          'phone_boot_tested':False,'sha256':manifest['sha256'],'bytes':candidate.stat().st_size}
(OUT/'packaging-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
