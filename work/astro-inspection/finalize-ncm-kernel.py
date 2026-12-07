from pathlib import Path
import subprocess,difflib,json,hashlib,shutil
root=Path.cwd();tree=Path('/home/USER/nura/kernel-src-ncm-signature');out=root/'outputs/instalacao-astro/ncm-signature-fix';build=Path('/home/USER/nura/kernel-build-ncm-signature')
patch=subprocess.check_output(['git','-C',str(tree),'diff','--no-ext-diff']).decode()
relative='scripts/genksyms/astro-clang-abi.h'
patch+=''.join(difflib.unified_diff([], (tree/relative).read_text().splitlines(True),fromfile='/dev/null',tofile='b/'+relative))
file=out/'complete-source.patch';file.write_text(patch)
subprocess.run(['git','-C','/home/USER/nura/kernel-astro','apply','--check',str(file)],check=True)
for original,name in [(build/'.config','kernel.config'),(build/'Module.symvers','Module.symvers'),(build/'arch/arm64/boot/Image.gz','Image.gz')]:shutil.copyfile(original,out/name)
manifest=json.loads((out/'candidate-image.json').read_text())
manifest.update({'source_commit':subprocess.check_output(['git','-C',str(tree),'rev-parse','HEAD'],text=True).strip(),'source_patch_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'compiler':subprocess.check_output(['aarch64-linux-gnu-gcc','--version'],text=True).splitlines()[0],'config_delta':{},'validation':'outputs/instalacao-astro/ncm-signature-fix/packaging-validation.json'})
(out/'candidate-image.json').write_text(json.dumps(manifest,indent=2)+'\n')
active=root/'outputs/instalacao-astro/active-image.json'
backup=out/'previous-active-image.json'
if not backup.exists():shutil.copyfile(active,backup)
active.write_text(json.dumps(manifest,indent=2)+'\n')
print('Candidate selected for the next explicitly authorized boot; phone not restarted.')
