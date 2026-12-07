python3 - <<'PY'
from pathlib import Path
for p in Path('/sys/class/block').glob('*'):
 try:
  text=(p/'uevent').read_text()
  if any(x in text for x in ('modem','dsp','super','vendor')): print(text)
 except OSError: pass
for path in ('/sys/kernel/boot_adsp/boot','/opt/astro','/vendor/firmware'):
 p=Path(path)
 print(path, p.exists())
 if p.is_dir(): print([v.name for v in p.iterdir()][:15])
PY
