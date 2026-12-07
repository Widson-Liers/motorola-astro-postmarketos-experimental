from pathlib import Path
import subprocess
proc = next(p for p in Path("/proc").glob("[0-9]*") if (p/"cmdline").exists() and (p/"cmdline").read_bytes().find(b"/usr/bin/onboard\0") >= 0)
env = dict(v.split("=",1) for v in (proc/"environ").read_bytes().decode().split("\0") if "=" in v)
for key in ["org.onboard.auto-show","org.onboard.window"]:
    keys=subprocess.check_output(["gsettings","list-keys",key],env=env,text=True).split()
    if "enabled" in keys: subprocess.run(["gsettings","set",key,"enabled","false"],env=env,check=True)
subprocess.run(["gdbus","call","--session","--dest","org.onboard.Onboard","--object-path","/org/onboard/Onboard/Keyboard","--method","org.onboard.Onboard.Keyboard.Show"],env=env,check=True)
