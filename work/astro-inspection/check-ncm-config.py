from pathlib import Path
import json
base=Path('outputs/instalacao-astro/ncm-signature-fix')
def cfg(path):
 d={}
 for line in path.read_text().splitlines():
  if line.startswith('CONFIG_') and '=' in line:
   k,v=line.split('=',1);d[k]=v
 return d
a=cfg(Path('outputs/instalacao-astro/usb-kernel-real/config.txt'))
b=cfg(Path('/home/USER/nura/kernel-build-ncm-signature/.config'))
delta={k:[a.get(k,'n'),b.get(k,'n')] for k in a.keys()|b.keys() if a.get(k,'n')!=b.get(k,'n')}
(base/'config-delta.json').write_text(json.dumps(delta,indent=2))
print(json.dumps(delta,indent=2))
