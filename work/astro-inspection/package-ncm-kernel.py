"""Package the isolated NCM kernel only if existing hardware modules match its ABI."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/instalacao-astro/ncm-signature-fix'
BUILD = Path('/home/USER/nura/kernel-build-ncm-signature')
BASE = ROOT / 'outputs/instalacao-astro/astro-build-3c9e875ec0a121a9ea889d8c3322bddb7d1eb23cff66f9013b9658f42a68cfcf.img'
EXPECTED = '3c9e875ec0a121a9ea889d8c3322bddb7d1eb23cff66f9013b9658f42a68cfcf'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sections(data):
    assert data[:5] == b'\x7fELF\x02' and data[5] == 1
    offset = struct.unpack_from('<Q', data, 40)[0]
    size, count, names_index = struct.unpack_from('<HHH', data, 58)
    headers = [struct.unpack_from('<IIQQQQIIQQ', data, offset+i*size) for i in range(count)]
    names = data[headers[names_index][4]:headers[names_index][4]+headers[names_index][5]]
    return {names[h[0]:].split(b'\0', 1)[0].decode(): data[h[4]:h[4]+h[5]] for h in headers}


def external_exports(data):
    sect = sections(data)
    strings = sect.get('.strtab', b'')
    symbols = sect.get('.symtab', b'')
    exported = {}
    for pos in range(0, len(symbols), 24):
        name, _, _, index, value, _ = struct.unpack_from('<IBBHQQ', symbols, pos)
        symbol = strings[name:].split(b'\0', 1)[0].decode()
        if symbol.startswith('__crc_') and index == 0xfff1:
            exported[symbol[6:]] = value & 0xffffffff
    return exported


def main():
    assert (OUT / 'kernel-build.exit').read_text().strip() == '0', 'Build not successful'
    release = (BUILD / 'include/config/kernel.release').read_text().strip()
    assert release == '4.9.227-perf+', release
    symvers = {}
    for line in (BUILD / 'Module.symvers').read_text().splitlines():
        crc, symbol, *_ = line.split()
        symvers[symbol] = int(crc, 16)
    image = BASE.read_bytes()
    assert digest(image) == EXPECTED
    header = bytearray(image[:4096])
    page = struct.unpack_from('<I', header, 36)[0]
    cursor, parts = page, []
    for field in (8, 16, 24, 1632, 1648):
        length = struct.unpack_from('<I', header, field)[0]
        parts.append(image[cursor:cursor+length])
        cursor += (length+page-1)//page*page
    archive = gzip.decompress(parts[1])
    cursor, entries, report = 0, [], []
    module_dir = OUT / 'signed-modules'
    module_dir.mkdir(exist_ok=True)
    while True:
        h = bytearray(archive[cursor:cursor+110])
        assert h[:6] == b'070701'
        size, name_size = int(h[54:62], 16), int(h[94:102], 16)
        name = archive[cursor+110:cursor+109+name_size].decode()
        begin = (cursor+110+name_size+3)&~3
        data = archive[begin:begin+size]
        cursor = (begin+size+3)&~3
        entries.append((h, name, data))
        if name == 'TRAILER!!!':
            break
    # Touch modules legitimately import symbols exported by one another.
    # They remain byte-identical except for signatures, so retain their ABI.
    for _, name, data in entries:
        if name.endswith('.ko'):
            for symbol, crc in external_exports(data).items():
                if symbol not in symvers:
                    symvers[symbol] = crc
    incompatible = False
    for _, name, data in entries:
        if name.endswith('.ko'):
            sect = sections(data)
            info = sect['.modinfo'].split(b'\0')
            vermagic = next(item.decode().split('=',1)[1] for item in info if item.startswith(b'vermagic='))
            versions = sect.get('__versions', b'')
            assert len(versions) % 64 == 0
            mismatches = []
            for pos in range(0, len(versions), 64):
                crc = struct.unpack_from('<Q', versions, pos)[0] & 0xffffffff
                symbol = versions[pos+8:pos+64].split(b'\0',1)[0].decode()
                if symvers.get(symbol) != crc:
                    mismatches.append({'symbol': symbol, 'module_crc': hex(crc), 'kernel_crc': hex(symvers[symbol]) if symbol in symvers else None})
            matching_release = vermagic.split()[0] == release
            report.append({'module': name, 'vermagic': vermagic, 'release_matches': matching_release,
                           'required_symbols': len(versions)//64, 'mismatches': mismatches})
            incompatible |= bool(mismatches) or not matching_release
    (OUT/'module-abi.json').write_text(json.dumps(report, indent=2)+'\n')
    if incompatible:
        raise RuntimeError('Hardware module ABI differs; image was NOT generated. See module-abi.json')
    rebuilt = bytearray()
    for h, name, data in entries:
        if name.endswith('.ko'):
            target = module_dir / Path(name).name
            target.write_bytes(data)
            subprocess.run([str(BUILD/'scripts/sign-file'), 'sha512', str(BUILD/'certs/signing_key.pem'),
                            str(BUILD/'certs/signing_key.x509'), str(target)], check=True)
            data = target.read_bytes()
        encoded = name.encode()+b'\0'
        h[54:62] = f'{len(data):08x}'.encode()
        rebuilt.extend(h+encoded)
        rebuilt.extend(bytes(-len(rebuilt)%4))
        rebuilt.extend(data)
        rebuilt.extend(bytes(-len(rebuilt)%4))
    rebuilt.extend(bytes(-len(rebuilt)%512))
    parts[0] = (BUILD/'arch/arm64/boot/Image.gz').read_bytes()
    parts[1] = gzip.compress(rebuilt, compresslevel=6, mtime=0)
    raw_kernel = gzip.decompress(parts[0])
    assert raw_kernel[56:60] == b'ARM\x64'
    kernel_span = max(len(raw_kernel), struct.unpack_from('<Q', raw_kernel, 16)[0])
    kernel_address = struct.unpack_from('<I', header, 12)[0]
    ramdisk_address = struct.unpack_from('<I', header, 20)[0]
    dtb_address = struct.unpack_from('<Q', header, 1652)[0]
    # These legacy load-address fields are not a complete physical memory map:
    # even the working control overlaps when interpreted as fixed addresses.
    # Preserve them, report the new span, and leave relocation to the same loader.
    struct.pack_into('<I', header, 8, len(parts[0]))
    struct.pack_into('<I', header, 16, len(parts[1]))
    struct.pack_into('<Q', header, 1636, page+sum((len(p)+page-1)//page*page for p in parts[:3]))
    identity = hashlib.sha1()
    for p in parts:
        identity.update(p+struct.pack('<I',len(p)))
    header[576:596] = identity.digest()
    result = header+b''.join(p+bytes(-len(p)%page) for p in parts)
    assert len(result) < 64*1024*1024
    sha = digest(result)
    target = ROOT/'outputs/instalacao-astro'/f'astro-kernel-ncm-{sha}.img'
    if target.exists():
        assert digest(target.read_bytes()) == sha
    else:
        target.write_bytes(result)
    manifest = {'image':target.name, 'sha256':sha, 'maintenance':True, 'kernel_release':release,
                'kernel_sha256':digest(parts[0]), 'base_sha256':EXPECTED,
                'kernel_memory_span':kernel_span, 'load_addresses':{'kernel':kernel_address, 'dtb':dtb_address, 'ramdisk':ramdisk_address},
                'module_abi_report':str((OUT/'module-abi.json').relative_to(ROOT)),
                'status':'locally built, not booted on phone'}
    (OUT/'candidate-image.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))


if __name__ == '__main__':
    main()
