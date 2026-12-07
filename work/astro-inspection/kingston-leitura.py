from pathlib import Path
import os, re, stat, subprocess, time
root=Path("/media/Kingston")
root.mkdir(parents=True, exist_ok=True)
shortcut=Path("/tmp/portrait-home/Desktop/Pendrive Kingston")
if not shortcut.exists():
    shortcut.symlink_to(root)
nodes=Path("/dev/kingston-teste")
nodes.mkdir(exist_ok=True)
since={}
attempt={}
def run(*args):
    return subprocess.run(args,capture_output=True,text=True,timeout=8)
def loop():
    active=set()
    for disk in Path("/sys/class/block").glob("sd*"):
        if (disk/"partition").exists() or not any(re.fullmatch(r"usb\d+", p.name) for p in disk.resolve().parents):
            continue
        vendor=(disk/"device/vendor").read_text().strip().lower()
        model=(disk/"device/model").read_text().strip().lower()
        if vendor!="kingston" or "datatraveler" not in model:
            continue
        for part in disk.resolve().glob(disk.name+"*"):
            if not (part/"partition").exists(): continue
            dev=(part/"dev").read_text().strip()
            marker=(part.name,dev,(disk/"device").resolve().as_posix())
            active.add(marker)
            if time.monotonic()-since.setdefault(marker,time.monotonic())<6: continue
            if time.monotonic()<attempt.get(marker,0): continue
            mount=root/("Particao-"+(part/"partition").read_text().strip())
            if os.path.ismount(mount): continue
            attempt[marker]=time.monotonic()+30
            node=nodes/part.name
            major,minor=map(int,dev.split(":"))
            if node.exists() and node.stat().st_rdev!=os.makedev(major,minor): node.unlink()
            if not node.exists(): os.mknod(node,stat.S_IFBLK|0o600,os.makedev(major,minor))
            fsline=run("/sbin/blkid",str(node)).stdout
            m=re.search(r'\bTYPE="([^"]+)"',fsline)
            fs=m.group(1) if m else "desconhecido"
            print(part.name,fs,flush=True)
            if fs not in ("vfat","ext2","ext3","ext4","exfat","ntfs","iso9660"): continue
            mount.mkdir(exist_ok=True)
            opts="ro,nosuid,nodev,noexec"+(",noload" if fs in ("ext3","ext4") else "")
            result=run("/bin/busybox","mount","-t",fs,"-o",opts,str(node),str(mount))
            print("Leitura OK" if result.returncode==0 else result.stderr.strip(),flush=True)
    for key in set(since)-active:
        since.pop(key,None)
        attempt.pop(key,None)
while True:
    try: loop()
    except (OSError,subprocess.TimeoutExpired) as e: print(e,flush=True)
    time.sleep(1)
