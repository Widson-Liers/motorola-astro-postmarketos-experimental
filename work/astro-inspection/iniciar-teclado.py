import os
from pathlib import Path
for proc in Path("/proc").glob("[0-9]*"):
    try:
        if (proc/"comm").read_text().strip() != "xfce4-panel":
            continue
        env = dict(v.split("=",1) for v in (proc/"environ").read_bytes().decode().split("\0") if "=" in v)
        if env.get("DISPLAY") == ":1":
            os.execve("/usr/bin/onboard", ["onboard","--layout=Phone","--size=700x385","-x","10","-y","1200"],env)
    except FileNotFoundError:
        continue
raise RuntimeError("Painel Xfce indisponivel")
