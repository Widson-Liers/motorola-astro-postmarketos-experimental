import os
import subprocess
from pathlib import Path

for proc in Path("/proc").glob("[0-9]*"):
    try:
        if (proc / "comm").read_text().strip() != "xfce4-panel":
            continue
        env = dict(v.split("=", 1) for v in (proc / "environ").read_bytes().decode().split("\0") if "=" in v)
    except (FileNotFoundError, PermissionError):
        continue
    if env.get("DISPLAY") == ":1":
        break
else:
    raise SystemExit("Painel da tela do telefone indisponivel")

def setting(key, kind, value):
    args = ["xfconf-query", "-c", "xfce4-panel", "-p", key]
    if subprocess.run(args, env=env, capture_output=True).returncode:
        args += ["-n", "-t", kind]
    subprocess.run(args + ["-s", value], env=env, check=True)

setting("/panels/panel-1/size", "uint", "52")
setting("/plugins/plugin-1/button-title", "string", "Aplicativos")
setting("/plugins/plugin-1/show-button-title", "bool", "true")
setting("/plugins/plugin-1/custom-menu-file", "string", "/etc/xdg/menus/xfce-applications.menu")
setting("/plugins/plugin-1/custom-menu", "bool", "true")
subprocess.run(["xfce4-popup-applicationsmenu"], env=env, check=True)
print("Painel de 52 pixels; pedido de abertura entregue.")
