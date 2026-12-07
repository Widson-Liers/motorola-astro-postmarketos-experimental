from pathlib import Path
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import time

base = Path('/home/USER/nura/twrp')
build = base / 'build'
repo = str(base / 'repo-tool/repo')
inspection = Path(__file__).resolve().parent
out = inspection.parents[1] / 'outputs/twrp-astro'
out.mkdir(exist_ok=True)
status = out / 'estado.txt'

def phase(msg):
    status.write_text(msg + '\n')
    print(msg, flush=True)

def guarded(args, logfile):
    with (base/logfile).open('w') as log:
        proc = subprocess.Popen(args, cwd=build, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        while proc.poll() is None:
            if shutil.disk_usage('/mnt/c').free < 12*1024**3:
                os.killpg(proc.pid, signal.SIGTERM)
                raise RuntimeError('Espaço livre no volume do Windows inferior a 12 GiB')
            time.sleep(3)
        if proc.returncode:
            raise RuntimeError(f'{logfile}: código {proc.returncode}')

try:
    phase('Aguardando sincronização das fontes no WSL.')
    while subprocess.run(['pgrep','-f','^python3 .*sync-twrp[.]py$'],stdout=subprocess.DEVNULL).returncode == 0:
        time.sleep(5)
    phase('Verificando se os checkouts locais estão completos.')
    guarded([repo,'sync','--local-only','-j2','--fail-fast'],'checkout.log')
    phase('Compilando twrp_astro-eng recoveryimage.')
    guarded(['bash','-c','export ALLOW_MISSING_DEPENDENCIES=true; source build/envsetup.sh && lunch twrp_astro-eng && m -j1 recoveryimage'],'build.log')
    img = build/'out/target/product/astro/recovery.img'
    if not 0 < img.stat().st_size <= 67108864:
        raise RuntimeError('Tamanho incompatível com a recuperação do astro')
    parts = base/'recovery-check'
    header = subprocess.check_output([sys.executable,inspection/'aosp-tools/unpack_bootimg.py','--boot_img',img,'--out',parts],text=True)
    for unpacked, original in [('kernel','Image.gz'),('dtb','dtb.img')]:
        if (parts/unpacked).read_bytes() != (build/'device/motorola/astro/prebuilt'/original).read_bytes():
            raise RuntimeError(f'{unpacked} diverge do projeto do modelo')
    dest = out/'twrp-astro-recovery.img'
    shutil.copyfile(img,dest)
    (out/'cabecalho.txt').write_text(header)
    (out/'SHA256SUMS').write_text(hashlib.sha256(dest.read_bytes()).hexdigest()+'  '+dest.name+'\n')
    phase('Imagem compilada e conferida no PC. Teste no telefone pendente.')
except Exception as exc:
    phase('Interrompido: '+str(exc))
    raise
