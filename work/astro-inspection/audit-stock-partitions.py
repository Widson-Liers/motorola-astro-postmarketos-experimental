"""Read-only partition comparison through pinned SSH in the audit RAM image."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
KEYS=ROOT/'outputs/instalacao-astro/maintenance/keys'
IMAGES=Path('/home/USER/nura/stock-firmware-astro')
sys.path.insert(0,str(Path(__file__).resolve().parent/'aosp-tools'))
import avbtool

def save(report):
    (OUT/'partition-comparison.json').write_text(json.dumps(report,indent=2)+'\n')

with tempfile.TemporaryDirectory(prefix='astro-audit-ssh-') as directory:
    identity=Path(directory)/'identity';shutil.copyfile(KEYS/'id_ed25519',identity);identity.chmod(0o600)
    prefix=['ssh','-i',str(identity),'-p','2222','-o','BatchMode=yes','-o','ConnectTimeout=8',
        '-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','-o','StrictHostKeyChecking=yes',
        '-o',f'UserKnownHostsFile={KEYS/"known_hosts"}','-o','HostKeyAlias=[172.16.42.1]:2222','root@172.16.42.1']
    def remote(command,timeout=180):
        result=subprocess.run(prefix+[command],capture_output=True,timeout=timeout,check=True)
        return result.stdout
    initial=remote('touch /run/audit-connected; cat /proc/mounts; for path in /sys/class/block/mmcblk0*/uevent; do echo --PART--; cat "$path"; name=$(sed -n "s/^DEVNAME=//p" "$path"); blockdev --getro "/dev/$name"; done').decode()
    (OUT/'readonly-preflight.txt').write_text(initial)
    assert not any('/dev/mmcblk' in line or '/dev/loop' in line for line in initial.split('--PART--')[0].splitlines())
    partitions={}
    for block in initial.split('--PART--')[1:]:
        values=dict(line.split('=',1) for line in block.splitlines() if '=' in line)
        if values.get('DEVNAME')=='mmcblk0rpmb':
            continue # Authenticated RPMB transport is not a firmware partition.
        assert block.strip().splitlines()[-1]=='1', 'Storage not read-only'
        if 'PARTNAME' in values:
            assert re.fullmatch(r'mmcblk0p[0-9]+',values['DEVNAME'])
            partitions[values['PARTNAME']]='/dev/'+values['DEVNAME']
    report={'readonly_confirmed':True,'no_storage_mounts_confirmed':True,'partitions':{},'scope':'critical boot partitions; logical system partitions pending'}
    save(report)
    def hash_remote(device,size):
        assert device in partitions.values() and size>0
        answer=remote(f'test "$(blockdev --getro {device})" = 1 && test "$(blockdev --getsize64 {device})" -ge {size} && head -c {size} {device} | sha256sum').decode().strip()
        assert re.fullmatch(r'[0-9a-f]{64}  -',answer), answer
        return answer.split()[0]
    for name in ('vbmeta','boot','dtbo','recovery'):
        original=(IMAGES/(name+'.img')).read_bytes()
        expected=hashlib.sha256(original).hexdigest()
        for slot in ('b','a'):
            label=name+'_'+slot
            if label not in partitions:
                report['partitions'][label]={'present':False};save(report);continue
            actual=hash_remote(partitions[label],len(original))
            item={'present':True,'bytes_compared':len(original),'expected_sha256':expected,'device_sha256':actual,'matches_original_package':actual==expected}
            report['partitions'][label]=item
            if name=='vbmeta':
                data=remote(f'head -c {len(original)} {partitions[label]}')
                assert len(data)==len(original) and hashlib.sha256(data).hexdigest()==actual
                target=OUT/(label+'.img');target.write_bytes(data)
                handler=avbtool.ImageHandler(str(target),read_only=True)
                footer,header,descriptors,_=avbtool.Avb()._parse_image(handler)
                size=header.SIZE+header.authentication_data_block_size+header.auxiliary_data_block_size
                handler.seek(footer.vbmeta_offset if footer else 0);blob=handler.read(size)
                item.update(signature_valid=avbtool.verify_vbmeta_signature(header,blob),flags=header.flags,rollback_index=header.rollback_index)
                item['descriptors']=[{'type':type(d).__name__,'partition':getattr(d,'partition_name',None),'image_size':getattr(d,'image_size',None)} for d in descriptors]
            save(report)
            print(label,'MATCH' if actual==expected else 'DIFFERS',flush=True)
    (OUT/'partition-map.json').write_text(json.dumps(partitions,indent=2)+'\n')
    print('Critical partition comparison saved; no writes or locks performed',flush=True)
