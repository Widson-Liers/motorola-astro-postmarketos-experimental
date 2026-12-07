"""Launch a fresh Jellyfin test instance using RAM data and read-only hub media."""
import os
from pathlib import Path
import pwd
import subprocess
import xml.etree.ElementTree as ET

base = Path('/run/jellyfin-hub')
base.mkdir(exist_ok=True)
if not os.path.ismount(base):
    subprocess.run(['/bin/busybox','mount','-t','tmpfs','-o','size=2560m,nosuid,nodev','tmpfs',str(base)],check=True)
account = pwd.getpwnam('jellyfin')
for name in ('data','config','cache','log','tmp'):
    folder=base/name
    folder.mkdir(exist_ok=True)
    os.chown(folder,account.pw_uid,account.pw_gid)
    folder.chmod(0o750)
network = base/'config/network.xml'
if not network.exists():
    config = ET.Element('NetworkConfiguration')
    for name,value in [('EnableIPv4','true'),('EnableIPv6','false'),('EnableHttps','false'),
                       ('RequireHttps','false'),('EnableRemoteAccess','false'),('InternalHttpPort','8096')]:
        ET.SubElement(config,name).text=value
    addresses=ET.SubElement(config,'LocalNetworkAddresses')
    ET.SubElement(addresses,'string').text='192.0.2.1'
    ET.ElementTree(config).write(network,encoding='utf-8',xml_declaration=True)
    os.chown(network,account.pw_uid,account.pw_gid)
web=Path('/usr/share/webapps/jellyfin-web')
if not (web/'index.html').exists():
    web=Path('/usr/lib/jellyfin/wwwroot')
assert (web/'index.html').exists(), 'Web client unavailable'
assert Path('/media/Hub-sda1/Jellyfin-Teste/Teste-Motorola.mp4').is_file()
os.setgroups([3003])
os.setgid(account.pw_gid)
os.setuid(account.pw_uid)
os.chdir(base)
env={'HOME':str(base),'PATH':'/usr/bin:/bin:/sbin','TMPDIR':str(base/'tmp'),
     'LANG':'C.UTF-8','DOTNET_PROCESSOR_COUNT':'2'}
os.execve('/usr/bin/jellyfin',['jellyfin','--datadir',str(base/'data'),
    '--configdir',str(base/'config'),'--cachedir',str(base/'cache'),
    '--logdir',str(base/'log'),'--webdir',str(web),
    '--ffmpeg','/usr/lib/jellyfin-ffmpeg/ffmpeg','--published-server-url','http://192.0.2.1:8096'],env)
