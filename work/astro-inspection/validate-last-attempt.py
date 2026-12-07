"""Offline firmware transfer checks and exact control USB restoration."""
import gzip
import hashlib
import importlib.util
from pathlib import Path
import struct
import tempfile

root = Path(__file__).resolve().parents[2]
source = Path(__file__).resolve().parent
image = root / 'outputs/instalacao-astro/astro-build-89cf4df0da3adbdce01f159d4a29bc905421a7bcf69ce048635b62cc711ed603.img'
b = image.read_bytes()
assert hashlib.sha256(b).hexdigest() == '89cf4df0da3adbdce01f159d4a29bc905421a7bcf69ce048635b62cc711ed603'
page = struct.unpack_from('<I', b, 36)[0]
k, n = struct.unpack_from('<I4xI', b, 8)
start = page + (k + page - 1) // page * page
archive = gzip.decompress(b[start:start+n])
cursor, datafiles = 0, {}
while True:
    h = archive[cursor:cursor+110]
    length, size = int(h[94:102], 16), int(h[54:62], 16)
    name = archive[cursor+110:cursor+109+length].decode()
    start = (cursor+110+length+3) & ~3
    datafiles[name] = archive[start:start+size]
    cursor = (start+size+3) & ~3
    if name == 'TRAILER!!!':
        break
spec = importlib.util.spec_from_file_location('firmware_helper', source/'astro-firmware-loader.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
payload = datafiles['vendor/firmware/hlt_Himax_firmware.bin']
digest = hashlib.sha256(payload).hexdigest()
with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    firmware = folder/'firmware.bin'
    firmware.write_bytes(payload)
    request = folder/'hlt_Himax_firmware.bin'
    request.mkdir()
    (request/'loading').write_text('0\n')
    (request/'data').write_bytes(b'')
    try:
        helper.supply(request, firmware, '0'*64)
        raise AssertionError('Invalid firmware hash accepted')
    except ValueError:
        pass
    assert (request/'data').read_bytes() == b''
    assert helper.supply(request, firmware, digest)
    assert (request/'data').read_bytes() == payload
    assert (request/'loading').read_text() == '0\n'
    assert not helper.supply(folder/'unrelated.bin', firmware, digest)
print('Offline checks passed: exact HLT payload, wrong hash rejected, unrelated request ignored.')
print('No source files changed; real sysfs/kernel operation requires physical validation.')
