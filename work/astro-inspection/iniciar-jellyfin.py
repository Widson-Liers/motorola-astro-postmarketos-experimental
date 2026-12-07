import os
import pwd
from pathlib import Path
u=pwd.getpwnam("jellyfin")
home=Path(u.pw_dir)
for d in [home, home/"data", home/"cache", home/"config", home/"log"]:
    d.mkdir(exist_ok=True,parents=True)
    os.chown(d,u.pw_uid,u.pw_gid)
os.setgroups([3003])
os.setgid(u.pw_gid)
os.setuid(u.pw_uid)
os.chdir(home)
env=dict(HOME=str(home),PATH="/usr/bin:/bin",TMPDIR="/tmp",LANG="C.UTF-8",DOTNET_PROCESSOR_COUNT="2")
os.execve("/usr/bin/jellyfin",["jellyfin","--datadir",str(home/"data"),"--configdir",str(home/"config"),"--cachedir",str(home/"cache"),"--logdir",str(home/"log"),"--webdir","/usr/share/webapps/jellyfin-web","--ffmpeg","/usr/lib/jellyfin-ffmpeg/ffmpeg"],env)
