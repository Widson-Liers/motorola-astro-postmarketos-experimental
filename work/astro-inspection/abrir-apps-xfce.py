from pathlib import Path
import subprocess
import re
import time
for proc in Path("/proc").glob("[0-9]*"):
    try:
        if (proc/"comm").read_text().strip() != "xfce4-panel":
            continue
        env = dict(v.split("=", 1) for v in (proc/"environ").read_bytes().decode().split("\0") if "=" in v)
        if env.get("DISPLAY") == ":1":
            break
    except FileNotFoundError:
        continue
else:
    raise SystemExit("Painel indisponivel")
apps = Path(env["HOME"])/".local/share/applications"
apps.mkdir(parents=True,exist_ok=True)
for app, title, args in [("netsurf","Navegador NetSurf",["https://example.org/"]),("galculator","Calculadora Galculator",[])]:
    filename = app + ".desktop"
    entry = (Path("/usr/share/applications")/filename).read_text()
    entry = re.sub(r"^Name=.*$", "Name="+title,entry,count=1,flags=re.M)
    (apps/filename).write_text(entry)
    subprocess.run(["desktop-file-validate",str(apps/filename)],env=env,check=True)
    subprocess.run(["gtk-launch",app,*args],env=env,check=True)
    time.sleep(1)
