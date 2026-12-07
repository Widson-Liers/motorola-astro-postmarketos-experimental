"""Live hub checks: LAN SSH, read-only media and power telemetry, no formatting."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import signal
import subprocess
import threading
import time
import urllib.request

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

parser = argparse.ArgumentParser()
parser.add_argument('--epoch', type=float)
parser.add_argument('--minutes', type=int, default=120)
args = parser.parse_args()
assert 1 <= args.minutes <= 120
record = Path('/run/astro-record')
assert (record/'run-id.txt').is_file()


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ''


def log(message):
    with (record/'hub.txt').open('a') as stream:
        stream.write(time.strftime('%Y-%m-%d %H:%M:%S')+' '+message+'\n')


def busy(*argv, timeout=10):
    return subprocess.run(['/bin/busybox', *argv], capture_output=True, text=True, timeout=timeout)


def usb_path(path):
    return any(p.name.startswith('usb') and p.name[3:].isdigit() for p in path.resolve().parents)


def synchronize_clock():
    if args.epoch is None:
        return
    guards = []
    try:
        for proc in Path('/proc').glob('[0-9]*'):
            try:
                cmd = (proc/'cmdline').read_bytes().split(b'\0')
                if b'/astro-maint-watchdog.py' in cmd:
                    pid = int(proc.name)
                    os.kill(pid, signal.SIGSTOP)
                    guards.append(pid)
            except (OSError, ValueError):
                pass
        if not guards:
            log('Clock unchanged: maintenance watchdog not found')
            return
        time.clock_settime(time.CLOCK_REALTIME, args.epoch)
        Path('/run/astro-maint-heartbeat').touch()
        log('Clock synchronized with PC; watchdog preserved')
    finally:
        for pid in guards:
            os.kill(pid, signal.SIGCONT)


lease_script = Path('/run/hub-lease.sh')
lease_script.write_text('#!/bin/sh\ncase "$1" in bound|renew) echo "LEASE|$ip|$subnet|$router|$dns";; esac\n')
lease_script.chmod(0o700)
servers = {}
mounts = {}


def start_lan_ssh(address):
    if address in servers and servers[address].poll() is None:
        return
    runtime = Path('/run/astro-maint')
    with (record/'hub-ssh.txt').open('ab') as output:
        servers[address] = subprocess.Popen([
            str(runtime/'lib/ld-musl-aarch64.so.1'), '--library-path',
            f'{runtime}/lib:{runtime}/usr/lib:/lib:/usr/lib',
            str(runtime/'usr/sbin/dropbear'), '-F', '-E', '-s', '-j', '-k',
            '-p', address+':2222', '-r', '/astro-maint-host-key'],
            stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
    log('LAN SSH requested at '+address+':2222')


def storage():
    result = []
    busy('mdev', '-s')
    for name, destination in list(mounts.items()):
        if not Path('/sys/class/block',name).exists():
            if busy('umount',destination).returncode == 0:
                del mounts[name]
    for block in sorted(Path('/sys/class/block').glob('*')):
        if not usb_path(block):
            continue
        device = '/dev/'+block.name
        item = {'device': device, 'bytes': int(read(block/'size') or '0')*512}
        if not (block/'partition').exists() and list(block.glob(block.name+'[0-9]*')):
            continue
        fs = busy('blkid', device).stdout
        import re
        found = re.search(r'TYPE="([a-zA-Z0-9_]+)"', fs)
        kind = found.group(1) if found else ''
        item['filesystem'] = kind or 'unknown'
        if block.name not in mounts and kind in ('vfat', 'ext2', 'ext3', 'ext4', 'ntfs', 'exfat'):
            destination = Path('/media')/('Hub-'+block.name)
            destination.mkdir(parents=True, exist_ok=True)
            options = 'ro,noatime,nodev,nosuid,noexec'
            if kind in ('ext3', 'ext4'):
                options += ',noload'
            mounted = busy('mount', '-t', kind, '-o', options, device, str(destination))
            if mounted.returncode == 0:
                mounts[block.name] = str(destination)
                log('Read-only mount: '+device+' -> '+str(destination))
            else:
                item['mount_error'] = mounted.stderr.strip()[:220]
        if block.name in mounts:
            item['mount'] = mounts[block.name]
            try:
                entries = list(os.scandir(item['mount']))[:64]
                item['directory_read'] = True
                sample = next((e for e in entries if e.is_file(follow_symlinks=False)), None)
                if sample:
                    fd = os.open(sample.path, os.O_RDONLY | os.O_NOFOLLOW)
                    try:
                        chunk = os.read(fd, 65536)
                    finally:
                        os.close(fd)
                    item['sample_bytes_read'] = len(chunk)
                    item['sample_sha256'] = hashlib.sha256(chunk).hexdigest()
            except OSError as exc:
                item['read_error'] = str(exc)
        result.append(item)
    return result


def power():
    return {p.name: {key: read(p/key) for key in ('status','capacity','online','current_now','voltage_now','charge_counter','typec_mode') if (p/key).exists()}
            for p in Path('/sys/class/power_supply').glob('*')}


def monitor():
    synchronize_clock()
    deadline = time.monotonic()+args.minutes*60
    last, next_try, network = None, {}, {}
    next_kernel = 0
    while time.monotonic() < deadline:
        try:
            Path('/run/astro-maint-heartbeat').touch()
            devices = [p for p in Path('/sys/bus/usb/devices').glob('*') if (p/'idVendor').exists()]
            state = {'usb': [{'vendor':read(p/'idVendor'),'product_id':read(p/'idProduct'),'name':read(p/'product')} for p in devices],
                     'ethernet': [], 'disks': storage(), 'power': power()}
            for port in Path('/sys/class/net').glob('*'):
                if not usb_path(port) or read(port/'type') != '1':
                    continue
                iface = port.name
                busy('ip','link','set','dev',iface,'up')
                item = {'interface':iface,'carrier':read(port/'carrier')}
                if item['carrier'] == '1' and time.monotonic() >= next_try.get(iface,0):
                    next_try[iface] = time.monotonic()+45
                    answer = busy('udhcpc','-f','-n','-q','-i',iface,'-s',str(lease_script),'-t','2','-T','2',timeout=12)
                    lease = next((line.split('|') for line in answer.stdout.splitlines() if line.startswith('LEASE|')),[])
                    if len(lease) == 5:
                        addr = ipaddress.IPv4Interface(lease[1]+'/'+lease[2])
                        configured = busy('ip','addr','replace',str(addr),'dev',iface)
                        if configured.returncode:
                            raise RuntimeError(configured.stderr)
                        network[iface] = {'ip':str(addr.ip), 'prefix':addr.network.prefixlen}
                        start_lan_ssh(str(addr.ip))
                        if lease[3].strip():
                            gateway = str(ipaddress.IPv4Address(lease[3].split()[0]))
                            busy('ip','route','replace','default','via',gateway,'dev',iface)
                            network[iface]['gateway'] = gateway
                        dns = [str(ipaddress.IPv4Address(v)) for v in lease[4].split()][:3]
                        if dns:
                            Path('/etc/resolv.conf').write_text(''.join('nameserver '+value+'\n' for value in dns))
                        network[iface]['dns'] = dns
                        try:
                            request = urllib.request.Request('https://www.google.com/generate_204', headers={'User-Agent':'Mozilla/5.0'})
                            with urllib.request.urlopen(request,timeout=5) as response:
                                network[iface]['https'] = response.status in (200, 204)
                        except Exception as exc:
                            network[iface]['https'] = False
                            network[iface]['https_error'] = str(exc)[:160]
                    else:
                        network.setdefault(iface, {})['dhcp'] = 'pending'
                item.update(network.get(iface,{}))
                state['ethernet'].append(item)
            encoded = json.dumps(state,ensure_ascii=False,indent=2)
            temporary = record/'hub-state.json.partial'
            temporary.write_text(encoded+'\n')
            temporary.replace(record/'hub-state.json')
            lines = ['USB: '+(', '.join(v['name'] or v['vendor']+':'+v['product_id'] for v in state['usb']) or 'aguardando hub')]
            for item in state['ethernet']:
                lines.append('Ethernet: '+item.get('ip','aguardando IP')+ (' · HTTPS OK' if item.get('https') else ''))
            if not state['ethernet']:
                lines.append('Ethernet: aguardando adaptador')
            for item in state['disks']:
                lines.append('Disco '+item['device']+': '+('leitura OK em '+item['mount'] if item.get('directory_read') else item.get('mount_error','detectado ('+item['filesystem']+')')))
            if not state['disks']:
                lines.append('Disco: aguardando armazenamento USB')
            for name, item in state['power'].items():
                if 'capacity' in item and 'status' in item:
                    lines.append('Bateria: '+item.get('capacity','?')+'% · '+item.get('status','?'))
            message='\n\n'.join(lines)
            GLib.idle_add(label.set_text,message)
            if message != last:
                log(message.replace('\n',' | '))
                last = message
            if time.monotonic() >= next_kernel:
                next_kernel = time.monotonic()+10
                with (record/'hub-kernel.txt').open('wb') as output:
                    subprocess.run(['/bin/busybox','dmesg'],stdout=output)
        except Exception as exc:
            log('Monitor error: '+repr(exc))
            GLib.idle_add(label.set_text,'Diagnóstico em andamento: '+str(exc))
        time.sleep(2)
    log('Bounded hub monitoring completed')


window = Gtk.Window(title='Teste do hub')
window.set_default_size(610,650)
window.set_border_width(18)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14)
label = Gtk.Label(label='Preparando teste do hub…')
label.set_line_wrap(True)
label.set_xalign(0)
box.pack_start(label,True,True,0)
button = Gtk.Button(label='Abrir disco')
button.connect('clicked',lambda *_: subprocess.Popen(['thunar',next(iter(mounts.values()))]) if mounts else None)
box.pack_start(button,False,False,0)
window.add(box)
window.connect('delete-event',lambda *_: (window.hide() or True))
window.show_all()
log('Hub window shown')
threading.Thread(target=monitor,daemon=True).start()
Gtk.main()
