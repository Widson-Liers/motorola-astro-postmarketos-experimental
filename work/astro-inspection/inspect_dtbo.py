from pathlib import Path
import json
import struct
import subprocess

base = Path('/home/USER/nura/stock-firmware-astro')
blob = (base / 'dtbo.img').read_bytes()
magic, total, header_size, entry_size, count, entries_offset, page_size, version = struct.unpack_from('>8I', blob)
if magic != 0xd7b7ab1e or total > len(blob) or count > 32 or entry_size < 32:
    raise RuntimeError('Unexpected DTBO table')
out = base / 'dtbo-entries'
out.mkdir(exist_ok=True)
report = {'total_size': total, 'page_size': page_size, 'version': version, 'entries': []}
for index in range(count):
    size, offset, dt_id, rev, *custom = struct.unpack_from('>8I', blob, entries_offset + index * entry_size)
    if offset + size > total:
        raise RuntimeError('DTBO entry out of bounds')
    path = out / f'{index}.dtbo'
    path.write_bytes(blob[offset:offset + size])
    record = {'index': index, 'bytes': size, 'id': dt_id, 'revision': rev,
              'custom': custom, 'properties': {}}
    for prop in ('model', 'compatible', 'qcom,msm-id', 'qcom,board-id', 'qcom,pmic-id'):
        kind = 's' if prop in ('model', 'compatible') else 'x'
        result = subprocess.run(['fdtget', '-t', kind, str(path), '/', prop],
                                capture_output=True, text=True)
        if result.returncode == 0:
            record['properties'][prop] = result.stdout.strip()
    report['entries'].append(record)
(Path(__file__).resolve().parent / 'stock-dtbo.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
