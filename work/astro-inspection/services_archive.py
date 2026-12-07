from pathlib import Path
import os, stat, subprocess

def services_archive(here,gui=False):
    root=Path('/home/USER/nura/gui-root-path' if gui else '/home/USER/nura/services-root-path').read_text().strip()
    root=Path(root)
    bb=root/'bin/busybox'
    cmd=['qemu-aarch64','-L',str(root),str(bb)]
    for app in subprocess.check_output(cmd+['--list-full'],text=True).splitlines():
        p=root/app
        if not os.path.lexists(p):
            p.parent.mkdir(exist_ok=True,parents=True)
            p.symlink_to(os.path.relpath(bb,p.parent))
    for name in ['proc','sys','run','dev','tmp','etc/runlevels/sysinit']:
        (root/name).mkdir(exist_ok=True,parents=True)
    assert not list((root/'etc/runlevels/sysinit').iterdir())
    (root/'etc/fstab').write_text('')
    src=Path('/home/USER/nura/pmaports/main/postmarketos-base/rootfs-etc-init.d-tmpfs')
    for target,data in [('etc/init.d/tmpfs',src.read_bytes()),('init',(here/('gui-init.sh' if gui else 'services-init.sh')).read_bytes())]:
        p=root/target
        p.write_bytes(data.replace(b'\r\n',b'\n'))
        p.chmod(0o755)
    (root/'etc/conf.d/tmpfs').write_text('tmpfs_size=16m\n')
    subprocess.run(cmd+['sh','-n',str(root/'init')],check=True)
    raw=bytearray()
    def add(name,mode,data=b'',major=0,minor=0):
        n=name.encode()+b'\0'
        fields=(len(raw)+1,mode,0,0,1,0,len(data),0,0,major,minor,len(n),0)
        raw.extend(b'070701'+''.join(f'{i:08x}' for i in fields).encode()+n)
        raw.extend(bytes(-len(raw)%4));raw.extend(data);raw.extend(bytes(-len(raw)%4))
    for p in sorted(root.rglob('*')):
        if gui and (p.name.startswith(('libLLVM','libgallium','libpython')) or 'python3.12' in p.parts or '100dpi' in p.parts or '75dpi' in p.parts):
            continue
        mode=p.lstat().st_mode
        data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes() if stat.S_ISREG(mode) else b''
        add(str(p.relative_to(root)),mode,data)
    for name,major,minor in [('console',5,1),('null',1,3),('zero',1,5),('tty',5,0)]:
        if not (root/'dev'/name).exists(): add('dev/'+name,stat.S_IFCHR|0o600,b'',major,minor)
    add('TRAILER!!!',0)
    return bytes(raw)
