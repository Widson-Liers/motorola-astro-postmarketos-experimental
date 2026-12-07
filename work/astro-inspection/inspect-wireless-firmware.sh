python3 - <<'PY'
from pathlib import Path
for root in ('/run/vendor-audio/firmware/wlan','/run/vendor-audio/etc/wifi','/run/vendor-audio/bt_firmware'):
 p=Path(root);print(root,p.exists())
 if p.exists():
  for f in p.rglob('*'):
   if f.is_file() or f.is_symlink(): print(str(f), '-> '+str(f.readlink()) if f.is_symlink() else f.stat().st_size)
print('firmware pending:',[p.name for p in Path('/sys/class/firmware').iterdir()])
PY
