import importlib.util,json,hashlib
from pathlib import Path
root=Path.cwd();out=root/'outputs/instalacao-astro/ncm-signature-fix';build=Path('/home/USER/nura/kernel-build-ncm-signature')
spec=importlib.util.spec_from_file_location('package',root/'work/astro-inspection/package-ncm-kernel.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
before=json.loads((out/'compiler-compat-code-before.json').read_text());after={}
for relative in before:
 after[relative]={name:hashlib.sha256(data).hexdigest() for name,data in m.sections((build/relative).read_bytes()).items() if name.startswith('.text')}
(out/'compiler-compat-code-after.json').write_text(json.dumps(after,indent=2));assert before==after,'Executable text changed unexpectedly'
print('Both executable objects are byte-identical after metadata-only compatibility adjustment.')
