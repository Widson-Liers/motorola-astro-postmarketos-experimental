import subprocess
from pathlib import Path
exe='/home/USER/nura/kernel-build-ncm-signature/scripts/genksyms/genksyms'
for name,decl in [('__stack_chk_fail','void __stack_chk_fail(void);'),('printk','__attribute__((format(printf,1,2))) int printk(const char *fmt,...);')]:
 r=subprocess.run([exe],input=(decl+'\nEXPORT_SYMBOL('+name+');\n').encode(),capture_output=True,check=True)
 print(name,r.stdout.decode().strip(),r.stderr.decode().strip())

