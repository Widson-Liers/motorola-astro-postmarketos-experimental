import importlib.util,json,hashlib
from pathlib import Path
root=Path.cwd();source=Path('/home/USER/nura/kernel-src-ncm-signature');build=Path('/home/USER/nura/kernel-build-ncm-signature');out=root/'outputs/instalacao-astro/ncm-signature-fix'
spec=importlib.util.spec_from_file_location('package',root/'work/astro-inspection/package-ncm-kernel.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
report={}
for relative in ['kernel/panic.o','kernel/printk/printk.o']:
 sections=m.sections((build/relative).read_bytes())
 report[relative]={name:hashlib.sha256(data).hexdigest() for name,data in sections.items() if name.startswith('.text')}
(out/'compiler-compat-code-before.json').write_text(json.dumps(report,indent=2))
header=source/'scripts/genksyms/astro-clang-abi.h'
header.write_text('''/* Preserve the original Clang ABI type description with GCC builds.
 * Only optimization/visibility annotations differ; never change real C code.
 * The ordinary compiler pass sees an empty header.
 */
#ifdef __GENKSYMS__
#include <linux/compiler.h>
#undef __cold
#define __cold
#undef __visible
#define __visible
#endif
''')
for relative,target in [('kernel/Makefile','panic'),('kernel/printk/Makefile','printk')]:
 p=source/relative;line='CFLAGS_'+target+'.o += -include $(srctree)/scripts/genksyms/astro-clang-abi.h\n';text=p.read_text()
 if line not in text:p.write_text(text+'\n# Match original Clang symbol type descriptions, not optimization behavior.\n'+line)
print('Per-object metadata compatibility prepared; machine-code section hashes preserved for comparison.')
