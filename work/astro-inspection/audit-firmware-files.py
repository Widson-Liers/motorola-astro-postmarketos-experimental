"""Distinguish firmware file changes from ext4 bookkeeping differences."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
KEYS=ROOT/'outputs/instalacao-astro/maintenance/keys'
parts=json.loads((OUT/'partition-map.json').read_text())
archive=ROOT/'outputs/firmware-android-original-astro/XT2073-2_ASTRO_RETBR_11_RPLS31.Q2-63-10-2-9_CFC.xml.zip'
target=OUT/'firmware-files';target.mkdir(exist_ok=True)
def listing(image):
    found={}
    pending=['/']
    while pending:
        directory=pending.pop()
        answer=subprocess.run(['debugfs','-R','ls -p '+directory,str(image)],capture_output=True,check=True,text=True)
        for line in answer.stdout.splitlines():
            if not line.startswith('/'):continue
            fields=line.split('/')
            if len(fields)<7:continue
            inode,mode,uid,gid,name,size=fields[1:7]
            if name in ('.','..','lost+found') or inode=='0':continue
            assert re.fullmatch(r'[a-zA-Z0-9_.+-]+',name),name
            path=directory.rstrip('/')+'/'+name
            if int(mode,8)&0o170000==0o040000:
                pending.append(path)
            elif int(mode,8)&0o170000==0o100000:
                data=subprocess.run(['debugfs','-R','cat '+path,str(image)],capture_output=True,check=True).stdout
                assert len(data)==int(size),(path,size,len(data))
                found[path]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'mode':mode}
            else:
                found[path]={'mode':mode,'stat':subprocess.run(['debugfs','-R','stat '+path,str(image)],capture_output=True,check=True,text=True).stdout}
    return found

result={}
with zipfile.ZipFile(archive) as package,tempfile.TemporaryDirectory(prefix='astro-audit-fw-') as directory:
    key=Path(directory)/'identity';shutil.copyfile(KEYS/'id_ed25519',key);key.chmod(0o600)
    prefix=['ssh','-i',str(key),'-p','2222','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
       '-o',f'UserKnownHostsFile={KEYS/"known_hosts"}','-o','HostKeyAlias=[172.16.42.1]:2222','root@172.16.42.1']
    for name,filename in (('bluetooth','BTFM.bin'),('dsp','dspso.bin')):
        original=package.read(filename);expected=target/(name+'-original.img');expected.write_bytes(original)
        source=listing(expected)
        for slot in ('b','a'):
            label=name+'_'+slot
            device=parts[label]
            path=target/(label+'.img')
            prior=json.loads((OUT/'oem-firmware-comparison.json').read_text())['partitions'][label]
            if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==prior['device_sha256']:
                actual=path.read_bytes()
            elif prior['matches_original']:
                actual=original
            else:
                actual=subprocess.check_output(prefix+[f'test "$(blockdev --getro {device})" = 1 && head -c {len(original)} {device}'],timeout=90)
            assert len(actual)==len(original)
            assert hashlib.sha256(actual).hexdigest()==prior['device_sha256']
            path.write_bytes(actual)
            files=listing(path)
            changed=[p for p in set(source)|set(files) if source.get(p)!=files.get(p)]
            result[label]={'file_count':len(files),'all_files_match_original':not changed,'changed_files':changed,'original_files':source,'device_files':files}
            (OUT/'firmware-file-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
            print(label,len(files),'files; content matches=',not changed,'differences=',changed,flush=True)
