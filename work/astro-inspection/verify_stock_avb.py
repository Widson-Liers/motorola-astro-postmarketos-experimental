from pathlib import Path
import hashlib
import io
import json
import sys

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base / 'aosp-tools'))
import avbtool

images = Path('/home/USER/nura/stock-firmware-astro')
device = json.loads((base / 'device-vbmeta.json').read_text(encoding='utf-8-sig'))
tool = avbtool.Avb()
result = io.StringIO()
tool.calculate_vbmeta_digest(str(images / 'vbmeta.img'), 'sha256', result)
actual = result.getvalue().strip()
expected = device['ro.boot.vbmeta.digest']
report = {'package_vbmeta_digest': actual, 'device_vbmeta_digest': expected,
          'vbmeta_digest_match': actual == expected, 'image_hashes': {}}
image = avbtool.ImageHandler(str(images / 'vbmeta.img'), read_only=True)
footer, header, descriptors, _ = tool._parse_image(image)
size = header.SIZE + header.authentication_data_block_size + header.auxiliary_data_block_size
image.seek(footer.vbmeta_offset if footer else 0)
blob = image.read(size)
report['vbmeta_signed'] = header.algorithm_type != 0
report['vbmeta_signature_valid'] = avbtool.verify_vbmeta_signature(header, blob)
report['vbmeta_flags'] = header.flags
report['rollback_index'] = header.rollback_index
report['chain_partitions'] = [d.partition_name for d in descriptors
                             if isinstance(d, avbtool.AvbChainPartitionDescriptor)]
for descriptor in descriptors:
    if not isinstance(descriptor, avbtool.AvbHashDescriptor):
        continue
    name = descriptor.partition_name
    if name not in {'boot', 'dtbo', 'recovery'}:
        continue
    path = images / (name + '.img')
    with path.open('rb') as stream:
        data = stream.read(descriptor.image_size)
    digest = hashlib.new(descriptor.hash_algorithm, descriptor.salt + data).digest()
    report['image_hashes'][name] = {
        'bytes_checked': descriptor.image_size,
        'hash_algorithm': descriptor.hash_algorithm,
        'match': len(data) == descriptor.image_size and bool(descriptor.digest)
                 and digest == descriptor.digest,
    }
(base / 'stock-avb-verification.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
if not (report['vbmeta_digest_match'] and report['vbmeta_signed']
        and report['vbmeta_signature_valid'] and report['vbmeta_flags'] == 0):
    raise SystemExit('Package metadata not confirmed against the running locked device')
for name in ('boot', 'dtbo'):
    if not report['image_hashes'].get(name, {}).get('match'):
        raise SystemExit(f'{name} not verified against root vbmeta')
