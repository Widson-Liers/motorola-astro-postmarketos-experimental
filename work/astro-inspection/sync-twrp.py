import json, os, signal, subprocess, time
from pathlib import Path
from xml.etree import ElementTree as ET

base=Path('/home/USER/nura/twrp')
build=base/'build'
tree=base/'device-motorola-astro'
manifest=ET.Element('manifest')
ET.SubElement(manifest,'remote',name='astro-github',fetch='https://github.com/')
for dep in json.loads((tree/'twrp.dependencies').read_text()):
    if any(p.get('path')==dep['target_path'] for p in ET.parse(build/'.repo/manifests/twrp-extras.xml').iter('project')):
        continue
    ET.SubElement(manifest,'project',remote='astro-github',name=dep['remote']+'/'+dep['repository'],path=dep['target_path'],revision=dep['branch'])
local=build/'.repo/local_manifests'
local.mkdir(exist_ok=True)
ET.ElementTree(manifest).write(local/'astro.xml')
device=build/'device/motorola/astro'
device.parent.mkdir(parents=True,exist_ok=True)
if not device.exists():
    subprocess.run(['git','clone','--local',str(tree),str(device)],check=True)
with (base/'sync.log').open('w') as log:
    proc=subprocess.Popen([str(base/'repo-tool/repo'),'sync','-c','-j2','--fail-fast','--no-tags','--no-clone-bundle'],cwd=build,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    while proc.poll() is None:
        v=os.statvfs('/mnt/c')
        if v.f_bavail*v.f_frsize < 12*1024**3:
            os.killpg(proc.pid,signal.SIGTERM)
            raise SystemExit('Limite local de espaco para preservar o volume do Windows')
        time.sleep(3)
    if proc.returncode:
        print((base/'sync.log').read_text(errors='replace')[-2400:])
    raise SystemExit(proc.returncode)
