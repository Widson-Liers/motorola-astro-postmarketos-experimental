"""Provide only the original Wi-Fi board/configuration firmware requested by kernel."""
import hashlib
import re
from pathlib import Path
import time

sources={}
modem=Path('/vendor/firmware_mnt/image')
for p in modem.iterdir():
    if p.name.startswith('bdwlan') or p.name in ('wlanmdsp.mbn','qwlan30.bin','otp30.bin','utf30.bin','mba.mbn') or re.fullmatch(r'modem\.(mdt|b[0-9]{2})',p.name):
        sources[p.name]=p
config=Path('/run/vendor-audio/etc/wifi/WCNSS_qcom_cfg.ini')
for name in ('WCNSS_qcom_cfg.ini','wlan/qca_cld/WCNSS_qcom_cfg.ini'):
    sources[name]=config
hashes={name:hashlib.sha256(p.read_bytes()).hexdigest() for name,p in sources.items()}
print('Wi-Fi firmware whitelist prepared',flush=True)
deadline=time.monotonic()+7200
while time.monotonic()<deadline:
    for request in Path('/sys/class/firmware').glob('*'):
        name=request.name.replace('!','/')
        if name not in sources or not (request/'loading').exists(): continue
        try:
            data=sources[name].read_bytes()
            assert hashlib.sha256(data).hexdigest()==hashes[name]
            (request/'loading').write_text('1\n')
            with (request/'data').open('wb',buffering=0) as output:
                view=memoryview(data)
                while view:
                    size=output.write(view);assert size;view=view[size:]
            (request/'loading').write_text('0\n')
            print('Delivered',name,len(data),flush=True)
        except OSError as exc: print(name,repr(exc),flush=True)
    time.sleep(.05)
