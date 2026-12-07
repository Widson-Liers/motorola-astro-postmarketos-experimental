python3 - <<'PY'
from pathlib import Path
for root in ('/sys/kernel','/sys/bus/platform/devices','/sys/class/remoteproc','/sys/bus/msm_subsys/devices'):
 p=Path(root);print(root)
 if p.exists():
  for f in p.iterdir():
   if root.endswith('devices') and 'msm_subsys' in root: print(f.name,[(k,(f/k).read_text().strip()) for k in ('name','state') if (f/k).exists()])
   elif any(x in f.name.lower() for x in ('boot','wlan','icnss','mss','bluetooth','lpass')): print(f.name)
for p in Path('/sys/class/block').glob('*/uevent'):
 if 'bluetooth' in p.read_text():print(p.read_text())
PY
