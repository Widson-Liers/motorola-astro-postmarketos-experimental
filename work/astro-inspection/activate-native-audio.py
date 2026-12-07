"""Load verified audio drivers; Android firmware partitions remain read-only."""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import time

def run(*args):
    print('+',*args,flush=True)
    return subprocess.run(args,check=True,text=True,timeout=25)

validation=json.loads(Path('/run/audio-validation.json').read_text())
directory=Path('/run/audio-modules');directory.mkdir(exist_ok=True)
with tarfile.open('/run/audio-signed.tar.gz') as archive:
    items={item.name:item for item in archive.getmembers()}
    for module in validation['modules']:
        name=module['name'];assert Path(name).name==name
        item=items[name];assert item.isfile()
        data=archive.extractfile(item).read()
        assert hashlib.sha256(data).hexdigest()==module['sha256_signed']
        (directory/name).write_bytes(data)
for part,label,target in ((34,'modem_b','/vendor/firmware_mnt'),(38,'dsp_b','/vendor/dsp')):
    assert 'PARTNAME='+label in Path(f'/sys/class/block/mmcblk0p{part}/uevent').read_text()
    Path(target).mkdir(parents=True,exist_ok=True)
    run('mount','-t','ext4','-o','ro,noload,nosuid,nodev,noexec',f'/dev/mmcblk0p{part}',target)
for firmware in Path('/vendor/firmware_mnt/image').iterdir():
    link=Path('/vendor/firmware')/firmware.name
    if firmware.is_file() and not link.exists(): link.symlink_to(firmware)
for name in ('aw882xx_afe_params.bin','aw882xx_spk_reg.bin'):
    link=Path('/vendor/firmware')/name
    if not link.exists(): link.symlink_to(Path('/run/vendor-audio/firmware')/name)
helper_log=open('/run/astro-record/audio-firmware.txt','a')
subprocess.Popen(['python3','-u','/run/audio-firmware-loader.py'],stdout=helper_log,stderr=subprocess.STDOUT,start_new_session=True)
time.sleep(1)
for module in validation['modules']:
    run('insmod',str(directory/module['name']))
    Path('/run/astro-maint-heartbeat').touch()
boot=Path('/sys/kernel/boot_adsp/boot')
if boot.exists(): boot.write_text('1')
for _ in range(20):
    subprocess.run(['/bin/busybox','mdev','-s'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=10)
    if Path('/dev/snd/controlC0').exists(): break
    time.sleep(1)
print(Path('/proc/asound/cards').read_text(),flush=True)
run('amixer','-c','0','scontrols')
