python3 - <<'PY'
from pathlib import Path
for root in ('/sys/class/rfkill','/sys/class/tty','/run/vendor-audio/firmware','/vendor/firmware_mnt/image','/sys/bus/platform/drivers'):
 print(root)
 for p in Path(root).iterdir():
  if root.endswith('rfkill'):
   print(p.name, {k:(p/k).read_text().strip() for k in ('name','type','state') if (p/k).exists()})
  elif any(x in p.name.lower() for x in ('wlan','wcn','cnss','rampatch','nvm','crbt','crnv','bluetooth','ttymsm','btpower','qca')): print(p.name)
print('net:',[p.name for p in Path('/sys/class/net').iterdir()])
PY
