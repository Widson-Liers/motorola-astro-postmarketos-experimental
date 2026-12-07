from pathlib import Path, PurePosixPath
import hashlib
import json
import sys
import zipfile

base = Path(__file__).resolve().parent
workspace = base.parents[1]
archive = workspace / 'outputs/firmware-android-original-astro/XT2073-2_ASTRO_RETBR_11_RPLS31.Q2-63-10-2-9_CFC.xml.zip'
destination = Path('/home/USER/nura/stock-firmware-astro')
destination.mkdir(parents=True, exist_ok=True)

sha = hashlib.sha256()
with archive.open('rb') as stream:
    for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
        sha.update(chunk)
print('Archive SHA-256:', sha.hexdigest(), flush=True)

selected = {'boot.img', 'dtbo.img', 'vbmeta.img', 'recovery.img',
            'flashfile.xml', 'servicefile.xml', 'android-info.txt'}
manifest = {'archive': archive.name, 'bytes': archive.stat().st_size,
            'sha256': sha.hexdigest(), 'entries': [], 'extracted': {}}
with zipfile.ZipFile(archive) as package:
    total = 0
    for info in package.infolist():
        path = PurePosixPath(info.filename)
        if path.is_absolute() or '..' in path.parts or '\\' in info.filename:
            raise RuntimeError('Unsafe archive path')
        total += info.file_size
        manifest['entries'].append({'name': info.filename, 'bytes': info.file_size,
                                     'crc32': f'{info.CRC:08x}'})
    if total > 20 * 1024**3:
        raise RuntimeError('Unexpected expanded archive size')
    print('Checking ZIP CRC for all entries...', flush=True)
    bad = package.testzip()
    if bad:
        raise RuntimeError(f'ZIP CRC failed: {bad}')
    manifest['zip_crc_all_entries'] = 'passed'
    for info in package.infolist():
        name = PurePosixPath(info.filename).name
        if name not in selected:
            continue
        if name in manifest['extracted']:
            raise RuntimeError('Ambiguous duplicate image name')
        content = package.read(info)
        (destination / name).write_bytes(content)
        manifest['extracted'][name] = {'bytes': len(content),
            'sha256': hashlib.sha256(content).hexdigest()}
        print('Extracted', name, len(content), flush=True)
(base / 'firmware-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('All ZIP CRC checks passed. No archive scripts executed.', flush=True)
