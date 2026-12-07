set -eu
python3 - <<'PY'
from pathlib import Path
import os,signal
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  args=p.read_bytes().split(b'\0')
  if len(args)>=3 and args[0] in (b'python3',b'/usr/bin/python3') and args[1]==b'-u' and args[2]==b'/astro-buttons.py':
   os.kill(int(p.parent.name),signal.SIGTERM)
 except (OSError,ProcessLookupError): pass
PY
sleep 1
nohup python3 -u /run/astro-buttons-updated.py >>/run/astro-record/buttons.txt 2>&1 </dev/null &
export DISPLAY=:1 HOME=/tmp/portrait-home XDG_RUNTIME_DIR=/run/portrait PULSE_SERVER=unix:/run/audio-pmos/native
nohup mpv --no-config --title='Teste de video e som corrigido' --vo=x11 --hwdec=no --ao=pulse --fullscreen --loop-file=6 --volume=100 --log-file=/run/astro-record/video-audio-mpv.txt /run/teste-motorola.mp4 </dev/null >/run/astro-record/video-audio-launch.txt 2>&1 &
sleep 3
head -n 9 /run/astro-record/video-audio-launch.txt
pactl --server=unix:/run/audio-pmos/native list short sink-inputs
tail -n 6 /run/astro-record/buttons.txt
