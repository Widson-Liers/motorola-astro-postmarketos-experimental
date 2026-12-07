"""Compare original OEM firmware components; never executes package recipes."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'
KEYS=ROOT/'outputs/instalacao-astro/maintenance/keys'
partitions=json.loads((OUT/'partition-map.json').read_text())
archive=ROOT/'outputs/firmware-android-original-astro/XT2073-2_ASTRO_RETBR_11_RPLS31.Q2-63-10-2-9_CFC.xml.zip'
def unpack(blob):
    assert blob.startswith(b'SINGLE_N_LONELY\0')
    pos=256;files={}
    while pos+256<=len(blob):
        name=blob[pos:pos+248].split(b'\0')[0].decode()
        size=struct.unpack_from('<Q',blob,pos+248)[0]
        if name=='LONELY_N_SINGLE':
            assert size==0 and pos+256==len(blob)
            break
        assert re.fullmatch(r'[a-zA-Z0-9_.-]+',name) and 0<size<=len(blob)-pos-256
        assert name not in files
        files[name]=blob[pos+256:pos+256+size]
        pos+=256+((size+4095)//4096)*4096
    return files
expected={}
with zipfile.ZipFile(archive) as package:
    for container,recipe in (('bootloader.img','bootloader.default.xml'),('radio.img','radio.default.xml')):
        files=unpack(package.read(container))
        assert recipe in files
        for step in ET.fromstring(files[recipe]).findall('flash'):
            name=step.attrib['partition'];filename=step.attrib['filename']
            if name not in ('xbl','xbl_config','abl','qupfw','aop','tz','hyp','devcfg','cmnlib','cmnlib64','keymaster','modem'):
                continue
            assert filename in files
            expected[name]=files[filename]
    expected.update(bluetooth=package.read('BTFM.bin'),dsp=package.read('dspso.bin'),logo=package.read('logo.bin'))
report={'scope':'OEM bootloader/radio/BT/DSP/logo payload bytes; excludes per-device provisioning and calibration','partitions':{}}
with tempfile.TemporaryDirectory(prefix='astro-oem-audit-') as directory:
    identity=Path(directory)/'identity';shutil.copyfile(KEYS/'id_ed25519',identity);identity.chmod(0o600)
    prefix=['ssh','-i',str(identity),'-p','2222','-o','BatchMode=yes','-o','ConnectTimeout=8',
        '-o','StrictHostKeyChecking=yes','-o',f'UserKnownHostsFile={KEYS/"known_hosts"}',
        '-o','HostKeyAlias=[172.16.42.1]:2222','root@172.16.42.1']
    for name,data in expected.items():
        digest=hashlib.sha256(data).hexdigest()
        for slot in ('b','a'):
            label=name+'_'+slot
            if label not in partitions:
                if name in partitions and slot=='b':label=name
                else:continue
            device=partitions[label];assert re.fullmatch(r'/dev/mmcblk0p[0-9]+',device)
            command=f'test "$(blockdev --getro {device})" = 1 && test "$(blockdev --getsize64 {device})" -ge {len(data)} && head -c {len(data)} {device} | sha256sum'
            result=subprocess.check_output(prefix+[command],timeout=120,text=True).strip()
            assert re.fullmatch(r'[0-9a-f]{64}  -',result)
            actual=result.split()[0]
            report['partitions'][label]={'bytes_compared':len(data),'matches_original':actual==digest,'expected_sha256':digest,'device_sha256':actual}
            (OUT/'oem-firmware-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
            print(label,'MATCH' if actual==digest else 'DIFFERS',flush=True)
