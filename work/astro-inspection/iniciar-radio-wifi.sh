python3 - <<'PY'
from pathlib import Path
import os,signal
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  a=p.read_bytes().split(b'\0')
  if len(a)>2 and a[0]==b'python3' and a[2]==b'/run/wifi-firmware-loader.py': os.kill(int(p.parent.name),signal.SIGTERM)
 except OSError: pass
PY
nohup python3 -u /run/wifi-firmware-loader.py >>/run/astro-record/wifi-firmware.txt 2>&1 </dev/null &
sleep 1
nohup python3 -u -c 'import os,time; print("Opening radio subsystem",flush=True); fd=os.open("/dev/subsys_modem",os.O_RDONLY); print("Radio subsystem online",flush=True); time.sleep(7200)' >/run/astro-record/wifi-radio.txt 2>&1 </dev/null &
sleep 4
cat /run/astro-record/wifi-radio.txt
tail -n 5 /run/astro-record/wifi-firmware.txt
ip link | tail -n 8
