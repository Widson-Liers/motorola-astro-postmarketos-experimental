from pathlib import Path
import hashlib, json, subprocess, sys
p=Path(__file__).resolve().parent
workspace=p.parents[1]
base=Path('/home/USER/nura/stock-firmware-astro')
parts=base/'unpacked-boot'
out=Path('/home/USER/nura/stock-repack-control.img')
header=subprocess.check_output([sys.executable,str(p/'aosp-tools/unpack_bootimg.py'),'--boot_img',str(base/'boot.img'),'--out',str(parts)],text=True)
cmdline=header.split('command line args: ',1)[1].splitlines()[0]
subprocess.run([sys.executable,str(p/'aosp-tools/mkbootimg.py'),'--kernel',str(parts/'kernel'),'--ramdisk',str(parts/'ramdisk'),'--dtb',str(parts/'dtb'),'--header_version','2','--pagesize','4096','--base','0x0','--kernel_offset','0x8000','--ramdisk_offset','0x1000000','--second_offset','0x0','--tags_offset','0x100','--dtb_offset','0x1f00000','--os_version','11.0.0','--os_patch_level','2022-06','--cmdline',cmdline,'--output',str(out)],check=True)
old=(base/'boot.img').read_bytes()
new=out.read_bytes()
diff=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
report={'original_size':len(old),'repacked_size':len(new),'matches_original_prefix':old[:len(new)]==new,'different_byte_count':len(diff),'first_different_offsets':diff[:20],'repacked_sha256':hashlib.sha256(new).hexdigest(),'tail_excluded':'Original AVB padding, metadata and footer excluded from repacked image; not flashed.'}
(workspace/'outputs/investigacao-inicializacao-astro/reempacotamento-original.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
