set -eu
export DISPLAY=:1 HOME=/tmp/portrait-home XDG_RUNTIME_DIR=/run/portrait
# Configure the running desktop's bus rather than starting a second xfconfd.
python3 - <<'PY'
import os
from pathlib import Path
import subprocess
for path in Path('/proc').glob('[0-9]*/comm'):
    try:
        if path.read_text().strip() != 'xfce4-session':
            continue
        for entry in path.with_name('environ').read_bytes().split(b'\0'):
            if entry.startswith(b'DBUS_SESSION_BUS_ADDRESS='):
                os.environ['DBUS_SESSION_BUS_ADDRESS'] = entry.split(b'=', 1)[1].decode()
        break
    except (OSError, ProcessLookupError):
        continue
if 'DBUS_SESSION_BUS_ADDRESS' not in os.environ:
    raise RuntimeError('Desktop bus missing')
for name in ('power-button-action', 'sleep-button-action'):
    key='/xfce4-power-manager/'+name
    cmd=['xfconf-query','-c','xfce4-power-manager','-p',key]
    previous=subprocess.run(cmd,capture_output=True,text=True)
    print(name,'previous=',previous.stdout.strip())
    subprocess.run(cmd+(['-s','0'] if previous.returncode == 0 else ['-n','-t','uint','-s','0']),check=True)
PY
python3 -m py_compile /run/astro-buttons.py
nohup python3 -u /run/astro-buttons.py >/run/astro-record/buttons.txt 2>&1 </dev/null &
echo "$!" >/run/astro-buttons.pid
sleep 2
cat /run/astro-record/buttons.txt
