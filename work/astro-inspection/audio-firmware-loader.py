"""Supply whitelisted audio firmware from the read-only Android firmware mounts."""
import hashlib
from pathlib import Path
import re
import time

sources={}
for path in Path('/vendor/firmware_mnt/image').iterdir():
    if re.fullmatch(r'adsp\.(mdt|b[0-9]{2})',path.name): sources[path.name]=path
for name in ('aw882xx_afe_params.bin','aw882xx_spk_reg.bin'):
    sources[name]=Path('/run/vendor-audio/firmware')/name
hashes={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in sources.items()}
print('Audio firmware whitelist:', ','.join(sorted(sources)),flush=True)
deadline=time.monotonic()+1800
while time.monotonic()<deadline:
    for request in Path('/sys/class/firmware').glob('*'):
        name=request.name
        if name not in sources or not (request/'loading').exists(): continue
        try:
            payload=sources[name].read_bytes()
            assert hashlib.sha256(payload).hexdigest()==hashes[name]
            (request/'loading').write_text('1\n')
            with (request/'data').open('wb',buffering=0) as output:
                view=memoryview(payload)
                while view:
                    count=output.write(view)
                    assert count
                    view=view[count:]
            (request/'loading').write_text('0\n')
            print(f'Delivered {name} bytes={len(payload)} sha256={hashes[name]}',flush=True)
        except OSError as exc:
            print(name,repr(exc),flush=True)
    time.sleep(.05)
