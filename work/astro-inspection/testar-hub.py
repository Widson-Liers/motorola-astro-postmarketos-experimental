import ipaddress
import urllib.request
import os
import subprocess
import threading
import time
from pathlib import Path
from gi.repository import GLib
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk

sysfs=Path("/sys")
output=Path("/run/hub-astro.log")
def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""

def usb_path(path):
    return any(parent.name.startswith("usb") and parent.name[3:].isdigit() for parent in path.resolve().parents)

def busy(*args, timeout=5):
    return subprocess.run(["/bin/busybox",*args],capture_output=True,text=True,timeout=timeout)

lease_script=Path("/run/hub-lease.sh")
lease_script.write_text('#!/bin/sh\ncase "$1" in bound|renew) echo "LEASE|$ip|$subnet|$router|$dns";; esac\n')
lease_script.chmod(0o700)
def monitor():
    previous=None
    last={}
    next_try={}
    while True:
        devices=[p for p in (sysfs/"bus/usb/devices").glob("*") if "-" in p.name and ":" not in p.name and (p/"idVendor").exists()]
        lines=["USB: "+(", ".join(read(p/"product") or (read(p/"idVendor")+":"+read(p/"idProduct")) for p in devices) or "aguardando hub")]
        ports=[p for p in (sysfs/"class/net").glob("*") if usb_path(p) and read(p/"type")=="1"]
        if not ports:
            lines.append("Ethernet USB: aguardando adaptador")
            last.clear()
            next_try.clear()
        for port in ports:
            iface=port.name
            busy("ip","link","set","dev",iface,"up")
            if read(port/"carrier")!="1":
                lines.append("Ethernet "+iface+": sem sinal do cabo")
                last.pop(iface,None)
                next_try.pop(iface,None)
                continue
            if time.monotonic()>=next_try.get(iface,0):
                next_try[iface]=time.monotonic()+35
                try:
                    result=busy("udhcpc","-f","-n","-q","-i",iface,"-s",str(lease_script),"-t","2","-T","2",timeout=12)
                    lease=next((l.split("|") for l in result.stdout.splitlines() if l.startswith("LEASE|")),[])
                    if len(lease)==5:
                        addr=ipaddress.IPv4Interface(lease[1]+"/"+lease[2])
                        gateway=str(ipaddress.IPv4Address(lease[3].split()[0])) if lease[3].strip() else None
                        dns=[str(ipaddress.IPv4Address(v)) for v in lease[4].split()][:3]
                        configured=busy("ip","addr","replace",str(addr),"dev",iface)
                        if not gateway or configured.returncode:
                            last[iface]="IP recebido; falta configurar endereco ou gateway"
                        elif busy("ip","route","replace","default","via",gateway,"dev",iface).returncode:
                            last[iface]="IP recebido; falha ao configurar rota"
                        elif not dns:
                            last[iface]="IP recebido; roteador nao informou DNS"
                        else:
                            resolver=Path("/etc/resolv.conf")
                            resolver.write_text("".join("nameserver "+v+"\n" for v in dns))
                            msg=str(addr.ip)+"; rota e DNS do roteador ativos"
                            try:
                                with urllib.request.urlopen("https://example.org/",timeout=5) as response:
                                    if response.read(1): msg+="; internet HTTPS OK"
                            except OSError:
                                msg+="; teste HTTPS pendente"
                            last[iface]=msg
                    else:
                        last[iface]="cabo ativo; aguardando IP do roteador"
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    last[iface]="cabo ativo; consulta DHCP pendente"
            lines.append("Ethernet "+iface+": "+last.get(iface,"cabo ativo"))
        disks=[p for p in (sysfs/"class/block").glob("*") if usb_path(p) and not (p/"partition").exists()]
        lines.append("Disco USB: "+(", ".join(p.name+" ("+str(int(read(p/"size") or 0)*512//10**9)+" GB)" for p in disks) or "aguardando SSD"))
        battery=sysfs/"class/power_supply/qcom_battery"
        lines.append("Bateria: "+(read(battery/"capacity") or "?")+"% · "+(read(battery/"status") or "estado indisponível"))
        state="\n\n".join(lines)
        if state!=previous:
            with output.open("a") as f:
                f.write(time.strftime("%H:%M:%S")+"\n"+state+"\n\n")
            GLib.idle_add(label.set_text,state)
            previous=state
        time.sleep(2)

window=Gtk.Window(title="Teste do hub")
window.set_default_size(580,480)
window.set_border_width(18)
label=Gtk.Label(label="Iniciando leitura")
label.set_line_wrap(True)
label.set_xalign(0)
window.add(label)
window.show_all()
window.connect("delete-event",lambda *args: (window.hide() or True))
threading.Thread(target=monitor,daemon=True).start()
Gtk.main()
