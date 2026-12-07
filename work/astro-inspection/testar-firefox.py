import os
import pwd
import subprocess
from pathlib import Path

name = "firefox-test"
try:
    user = pwd.getpwnam(name)
except KeyError:
    subprocess.run(["/usr/sbin/adduser", "-D",name],check=True)
    user = pwd.getpwnam(name)
runtime = Path("/run") / name
runtime.mkdir(mode=0o700,exist_ok=True)
os.chown(runtime,user.pw_uid,user.pw_gid)
os.setgroups([3003])
os.setgid(user.pw_gid)
os.setuid(user.pw_uid)
os.chdir(user.pw_dir)
env = dict(HOME=user.pw_dir, USER=name, LOGNAME=name, PATH="/usr/bin:/bin", TMPDIR="/tmp", LANG="C.UTF-8", DISPLAY=":1", XDG_RUNTIME_DIR=str(runtime), GDK_BACKEND="x11", LIBGL_ALWAYS_SOFTWARE="1")
os.execve("/usr/bin/dbus-run-session", ["dbus-run-session","--","firefox","--no-remote","--new-window","https://example.org/"], env)
