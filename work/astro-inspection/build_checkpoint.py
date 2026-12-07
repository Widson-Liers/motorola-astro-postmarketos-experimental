from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, sys, gzip, hashlib

here = Path(__file__).resolve().parent
tools = here/'aosp-tools'
dest = here.parents[1]/'outputs/imagem-checkpoint-astro'
dest.mkdir(exist_ok=True)
serial = sys.argv[1:] == ['--serial']
image = dest/('astro-checkpoint-serial.img' if serial else 'astro-checkpoint.img')
vibrator = sys.argv[1:] == ['--vibrator']
if vibrator:
    image = dest/'astro-checkpoint-vibrator.img'
gui=sys.argv[1:] == ['--gui']
panel=sys.argv[1:] == ['--panel']
if panel: image=dest/'astro-panel.img'
kms=sys.argv[1:] == ['--kms']
if kms: image=dest/'astro-kms.img'
services=gui or sys.argv[1:] == ['--services']
if services:
    image=dest/'astro-services.img'
    if gui: image=dest/'astro-gui.img'
def run(*args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, **kwargs).stdout
with TemporaryDirectory() as tmp:
    d = Path(tmp)
    original = Path('/home/USER/nura/stock-firmware-astro/recovery.img')
    header = run(sys.executable, tools/'unpack_bootimg.py', '--boot_img', original, '--out', d, text=True)
    cmdline = header.split('command line args: ',1)[1].splitlines()[0]
    run('aarch64-linux-gnu-gcc','-nostdlib','-static','-Wl,--build-id=none','-o',d/'init',here/'checkpoint.S')
    def entry(name,mode,data):
        fields=(1,mode,0,0,1,0,len(data),0,0,0,0,len(name)+1,0)
        head=b'070701'+''.join(f'{n:08x}' for n in fields).encode()+name+b'\0'
        return head+b'\0'*(-len(head)%4)+data+b'\0'*(-len(data)%4)
    archive=entry(b'init',0o100755,(d/'init').read_bytes())+entry(b'TRAILER!!!',0,b'')
    assert run('qemu-aarch64',here/'busybox-diagnostic-arm64','cpio','-it',input=archive).strip()==b'init'
    if vibrator:
        script = here/'vibra-init.sh'
        bb = (here/'busybox-diagnostic-arm64').read_bytes()
        assert hashlib.sha256(bb).hexdigest()=='198f6f675a49ac734082e054b823d3e2e947180ca2f632852ae1c09e950fd676'
        run('qemu-aarch64',here/'busybox-diagnostic-arm64','sh','-n',script)
        archive = entry(b'bin',0o40755,b'')+entry(b'sys',0o40755,b'')+entry(b'bin/busybox',0o100755,bb)+entry(b'init',0o100755,script.read_bytes().replace(b'\r\n',b'\n'))+entry(b'TRAILER!!!',0,b'')
        assert run('qemu-aarch64',here/'busybox-diagnostic-arm64','cpio','-it',input=archive).splitlines()==[b'bin',b'sys',b'bin/busybox',b'init']
    if serial:
        v2 = here.parents[1]/'outputs/imagem-diagnostico-astro-v2/astro-diagnostic-v2-stock-kernel.img'
        assert hashlib.sha256(v2.read_bytes()).hexdigest() == '8f76ea1af83e931d9dbd636316410e0fccfa128b44263a7cb64e8768c166f228'
        run(sys.executable, tools/'unpack_bootimg.py', '--boot_img', v2, '--out', d/'v2')
        archive = gzip.decompress((d/'v2/ramdisk').read_bytes())
        for old,new in [(b'ASTRO_DIAG_V2_USERSPACE_ALIVE',b'ASTRO_DIAG_R4_USERSPACE_ALIVE'),(b'astro-diag-v2',b'astro-diag-r4')]:
            assert archive.count(old)==1 and len(old)==len(new)
            archive=archive.replace(old,new)
        assert b'bin/busybox' in run('qemu-aarch64',here/'busybox-diagnostic-arm64','cpio','-it',input=archive)
    if services:
        from services_archive import services_archive
        archive=services_archive(here,gui=gui)
        names=run('qemu-aarch64',here/'busybox-diagnostic-arm64','cpio','-it',input=archive).splitlines()
        assert all(name in names for name in [b'init',b'etc/init.d/tmpfs',b'sbin/openrc',b'dev/console'])
    if panel or kms:
        run('aarch64-linux-gnu-gcc','-Os','-static','-s','-o',d/'panel',here/('kms.c' if kms else 'panel.c'))
        archive=b''.join(entry(name,0o40755,b'') for name in (b'dev',b'bin',b'sys'))
        archive+=entry(b'bin/busybox',0o100755,(here/'busybox-diagnostic-arm64').read_bytes())
        archive+=entry(b'init',0o100755,(here/('kms-init.sh' if kms else 'panel-init.sh')).read_bytes().replace(b'\r\n',b'\n'))
        archive+=entry(b'panel',0o100755,(d/'panel').read_bytes())+entry(b'TRAILER!!!',0,b'')
        assert b'panel' in run('qemu-aarch64',here/'busybox-diagnostic-arm64','cpio','-it',input=archive).splitlines()
    (d/'ramdisk').write_bytes(gzip.compress(archive,mtime=0))
    run(sys.executable,tools/'mkbootimg.py','--kernel',d/'kernel','--ramdisk',d/'ramdisk','--dtb',d/'dtb','--recovery_dtbo',d/'recovery_dtbo','--header_version','2','--pagesize','4096','--base','0','--kernel_offset','0x8000','--ramdisk_offset','0x1000000','--second_offset','0','--tags_offset','0x100','--dtb_offset','0x1f00000','--os_version','11.0.0','--os_patch_level','2022-06','--cmdline',cmdline,'--output',image)
    run(sys.executable,tools/'avbtool.py','add_hash_footer','--image',image,'--partition_name','recovery','--partition_size',str(original.stat().st_size),'--algorithm','NONE')
    extracted=d/'check'
    run(sys.executable,tools/'unpack_bootimg.py','--boot_img',image,'--out',extracted)
    for name in ['kernel','ramdisk','dtb','recovery_dtbo']:
        assert (d/name).read_bytes()==(extracted/name).read_bytes()
    assert image.stat().st_size==original.stat().st_size
    print(hashlib.sha256(image.read_bytes()).hexdigest())
