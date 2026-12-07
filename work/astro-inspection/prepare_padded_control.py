from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parent
source=p/'stock-repack-control.img'
original=p/'stock-boot-control.img'
target=p/'stock-padded-control.img'
data=source.read_bytes()
assert hashlib.sha256(data).hexdigest()=='d908f2d7f2b12e08e707484d4150a9873332fdb6bbde73b00e1c98c9f041562d'
assert original.read_bytes()[:len(data)]==data
assert len(data)<64*1024**2
with target.open('wb') as f:
    f.write(data)
    f.write(bytes(64*1024**2-len(data)))
result={'size':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'original_prefix_unchanged':True,'tail':'all zero; no AVB footer','tested_on_phone':False}
(p/'stock-padded-control.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
