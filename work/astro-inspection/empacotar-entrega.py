"""Create a private continuation ZIP and a separately reviewed public repository."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
DELIVERY=ROOT/'ENTREGA-20261207'
PUBLIC=DELIVERY/'github-publico'
DATE='2026-12-07'
PUBLIC.mkdir(parents=True,exist_ok=True)
known=[]
for p in (ROOT/'work/astro-inspection').glob('device*.json'):
    try:
        data=json.loads(p.read_text(encoding='utf-8-sig'))
        for k,v in data.items():
            if isinstance(v,str) and any(s in k.lower() for s in ('serial','imei')) and len(v)>5:known.append(v)
    except (OSError,ValueError,AttributeError):pass

def clean(text):
    for value in known:text=text.replace(value,'REDACTED_DEVICE_ID')
    text=re.sub(r'(?i)(androidboot\.serialno=|serialno:REDACTED_DEVICE_ID"\s:=]+)[^\s\"\r\n]+',r'\1REDACTED_DEVICE_ID',text)
    text=re.sub(r'(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b','02:00:00:00:00:01',text)
    text=re.sub(r'\b192\.168\.\d{1,3}\.\d{1,3}\b','192.0.2.1',text)
    text=text.replace('C:\\Users\\Liers','C:\\workspace').replace('C:/workspace','C:/workspace')
    text=text.replace('/home/USER/','/home/USER/')
    return text

def public_copy(src,relative):
    if src.stat().st_size>2*2**20:return
    text=src.read_text(encoding='utf-8-sig',errors='strict')
    text=clean(text)
    dst=PUBLIC/relative;dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(text,encoding='utf-8')

# Preserve the legacy tooling as source; never publish embedded images or keys.
suffixes={'.py','.sh','.ps1','.c','.h','.S','.patch','.config','.cfg','.fragment','.conf','.rc','.qcom'}
for src in (ROOT/'work/astro-inspection').rglob('*'):
    if not src.is_file() or src.suffix not in suffixes:continue
    rel=src.relative_to(ROOT)
    if any(p in ('__pycache__','xfce-partes') for p in rel.parts):continue
    if any(x in src.name.lower() for x in ('private','credential','unlock-code')):continue
    public_copy(src,rel)
for src in ROOT.glob('*.md'):public_copy(src,src.name)
public_copy(ROOT/'astro.ps1','astro.ps1')
for name in ('complete-source.patch','kernel.config','module-abi.json','config-delta.json','packaging-validation.json','compiler-compat-code-after.json'):
    p=ROOT/'outputs/instalacao-astro/ncm-signature-fix'/name
    if p.is_file():public_copy(p,Path('kernel')/name)
allowed={'resumo.md','execucao.json','status.txt','audio-validation.json','jellyfin-validation.json','hub-validation.json','buttons.txt'}
for run in (ROOT/'outputs/instalacao-astro/testes').iterdir():
    if not run.is_dir():continue
    for name in allowed:
        p=run/name
        if p.is_file():public_copy(p,Path('reports/runs')/run.name/name)
for name in ('conclusao.json','signed-partition-verification.json','partition-comparison.json','oem-firmware-comparison.json'):
    p=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129'/name
    if p.exists():public_copy(p,Path('reports/audit-20261129')/name)
for name in ('result.json','oem-lock-first.txt','locked-state.txt','reboot-android.txt'):
    p=ROOT/'outputs/firmware-android-original-astro/auditoria-20261129/relock'/name
    if p.exists():public_copy(p,Path('reports/relock-20261129')/name)

readme='''# Motorola One Fusion (astro): experimental native postmarketOS research

**Project paused. Not a supported installation guide or a ready-to-flash ROM.**

**Critical unresolved incident:** on 2026-11-29, after the bootloader was
relocked, the owner reported that the phone stopped powering on. The last PC
check detected neither ADB, fastboot nor Motorola/Qualcomm USB. Recovery and
the cause have not been established. The preceding stock/AVB audit did NOT
establish that relocking was safe. **Do not repeat relocking based on these
scripts or reports.** No new phone testing was performed for this publication.

This repository shares the investigation, code and evidence for public review
and controlled testing by experienced contributors. Device: Motorola One Fusion
XT2073-2, `astro`, Holitech/Himax HX83102D panel. Other panel variants are not
validated. Goal: native Linux/Xfce with Jellyfin, USB Ethernet and USB storage.

## What was demonstrated before the incident

| Function | Evidence and scope |
|---|---|
| Native Linux/Xfce and touch | Physically confirmed in temporary boots |
| USB NCM/DHCP/SSH | Authenticated live connection with corrected kernel |
| USB hub Ethernet/storage/power | Ethernet and read-only storage tested; charging indicated |
| Jellyfin | Original clip streamed via Ethernet and played in browser |
| Power button | Screen blank/unblank and touch shield; **not password locking or suspend** |
| Speaker and volume buttons | Physically heard/confirmed after live driver/firmware/service setup |
| Wi-Fi | Driver loaded; no working WLAN interface; session lost after radio bring-up |
| Bluetooth | Not operational/validated; HCI UART disabled in saved kernel config |
| Permanent installation | Not completed and not supported by this publication |

Audio changes were applied live and were not integrated in the saved Power-test
boot image. The latest artifact manifest alone is not evidence of a complete
working image. See `RETOMADA-20261207.md`, `ESTADO.md` and `reports/`.

## Contents and reproducibility

- `work/astro-inspection/`: historical diagnostic, build and live setup sources.
- `kernel/complete-source.patch`, `kernel/kernel.config`: corrected NCM kernel.
- `sources.lock.json`: upstream repository, exact commit and patch checksum.
- `scripts/build-kernel-public.sh`: source-only build recipe (no phone access).
- `PROCEDIMENTO.md`: economical evidence-driven workflow; never repeat a boot
  without a hypothesis, a change/missing observation, and appropriate consent.
- `reports/`: selected anonymized evidence, including the relock incident.

Start with offline inspection and syntax checks. Legacy scripts use example
paths (`/home/USER/nura`, `C:/workspace`) and expect private local artifacts.
They are not portable one-click installers. Do not substitute an arbitrary boot
image for a missing base. Firmware and modules must come from a lawful matching
device/official package; verify ABI and signatures before loading.

The complete kernel source is available from the pinned Motorola upstream;
apply the included patch to that commit. A kernel/module signing identity must
be generated by each tester. Regenerate SSH keys and device-specific config.
Never use shared private keys or assume a successful compilation means the
result boots safely. No firmware, raw device dumps, private keys or boot images
containing embedded credentials are distributed here.

## Safe contribution scope

Useful work: offline review of the relock failure, Wi-Fi subsystem dependencies,
WCN3990 support, integration of already demonstrated live audio fixes, and
reducing manual test steps. Describe hypotheses and validation limits in issues.
Do not post serial numbers, unlock data, passwords, tokens or private images.

Kernel patches retain the upstream GPL-2.0 obligations. AOSP tools retain their
license notices. See `THIRD_PARTY.md`; no blanket relicense of third-party work
is implied. The owner requests public review/testing; a general license for
project-authored tooling remains to be selected by the owner.

Português: leia `RETOMADA-20261207.md` antes de qualquer procedimento.
'''
(PUBLIC/'README.md').write_text(readme,encoding='utf-8')
(PUBLIC/'THIRD_PARTY.md').write_text('''# Licenses and omitted materials

Motorola kernel upstream and derivative kernel patches: retain GPL-2.0 and the
upstream COPYING file. AOSP Python tools retain their Apache-2.0 notices.
Other copied source keeps its original headers. Proprietary Motorola/Qualcomm
firmware, device dumps, OS images, installers, binaries, private SSH/module
signing keys and user credentials are deliberately omitted. Obtain required
firmware through official channels for your own device. No blanket project
license has been assigned; this repository must not be interpreted as a
relicense of material owned by others.
''',encoding='utf-8')
(PUBLIC/'.gitignore').write_text('''__pycache__/
*.pyc
*.img
*.ext4
*.ko
*.pem
*.der
*.key
*.private.*
*credentials*
keys/
downloads/
build/
local-artifacts/
*.zip
*.tar.gz
''')
source={'kernel':{'url':'https://github.com/MotorolaMobilityLLC/kernel-msm.git','commit':'5f40e7777c3bd6a0106bd8b67f91b27d0c3f18e5','patch':'kernel/complete-source.patch','patch_sha256':hashlib.sha256((PUBLIC/'kernel/complete-source.patch').read_bytes()).hexdigest()},'compiler_observed':'aarch64-linux-gnu-gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0','target_kernel_release':'4.9.227-perf+','build_host_observed':'Ubuntu 26.04.1 LTS WSL2; Python 3.14','phone_status':'unresolved no-power/no-USB report after relock; paused','publication_date':DATE}
(PUBLIC/'sources.lock.json').write_text(json.dumps(source,indent=2)+'\n')
scripts=PUBLIC/'scripts';scripts.mkdir(exist_ok=True)
(scripts/'build-kernel-public.sh').write_text('''#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:?Usage: build-kernel-public.sh NEW_BUILD_DIRECTORY}
test ! -e "$dest" || { echo "Choose a new directory" >&2; exit 1; }
mkdir -p "$dest"
git clone --filter=blob:none --no-checkout https://github.com/MotorolaMobilityLLC/kernel-msm.git "$dest/src"
git -C "$dest/src" checkout 5f40e7777c3bd6a0106bd8b67f91b27d0c3f18e5
git -C "$dest/src" apply --check "$repo/kernel/complete-source.patch"
git -C "$dest/src" apply "$repo/kernel/complete-source.patch"
mkdir "$dest/out"
cp "$repo/kernel/kernel.config" "$dest/out/.config"
dest=$(cd "$dest" && pwd)
make -C "$dest/src" O="$dest/out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 KERNELRELEASE=4.9.227-perf+ olddefconfig
make -C "$dest/src" O="$dest/out" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc DTC_EXT=/usr/bin/dtc PYTHON=python3 KERNELRELEASE=4.9.227-perf+ -j"${JOBS:-4}" Image.gz modules
echo "Build finished. No phone operations performed; boot compatibility NOT established."
''')
workflow=PUBLIC/'.github/workflows';workflow.mkdir(parents=True,exist_ok=True)
(workflow/'source-checks.yml').write_text('''name: Source syntax checks
on: [push, pull_request]
jobs:
  syntax:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.14'
      - run: python -m compileall -q work/astro-inspection
      - run: find scripts work/astro-inspection -type f -name '*.sh' -print0 | xargs -0 -n1 bash -n
''')
shutil.copyfile(Path('/home/USER/nura/kernel-src-ncm-signature/COPYING'),PUBLIC/'kernel/COPYING')
# Assert no sensitive containers or token/key content passed the public allowlist.
findings=[]
patterns=[r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----',r'\bgh[pousr]_[A-Za-z0-9_]{20,}',r'\bgithub_pat_[A-Za-z0-9_]{20,}',r'\bAKIA[A-Z0-9]{16}\b']
for p in PUBLIC.rglob('*'):
    if not p.is_file():continue
    text=p.read_text(errors='strict')
    for pattern in patterns:
        # Scanner source contains pattern strings, never an actual secret.
        if re.search(pattern,text):findings.append(str(p.relative_to(PUBLIC)))
    if any(value in text for value in known):findings.append(str(p.relative_to(PUBLIC)))
assert not findings, 'Sensitive content detected in: '+str(sorted(set(findings)))
manifest=[{'path':str(p.relative_to(PUBLIC)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(PUBLIC.rglob('*')) if p.is_file()]
(DELIVERY/'public-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(DELIVERY/'astro-codigo-publico-20261207.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
    for entry in manifest:z.write(PUBLIC/entry['path'],entry['path'])
print('PUBLIC_READY',len(manifest),'files',flush=True)

# Private backup: latest workspace plus original Linux/microSD snapshots, no
# duplicate old Windows/full ZIP archives, no recursion into this delivery.
entries=[]
for p in ROOT.iterdir():
    if p.is_file():entries.append((p,Path('projeto')/p.name))
for top in ('outputs','work'):
    for directory,dirs,files in os.walk(ROOT/top):
        dirs[:]=[d for d in dirs if d not in ('.git','__pycache__')]
        for name in files:
            p=Path(directory)/name
            if p.suffix in ('.part','.partial','.pyc'):continue
            entries.append((p,Path('projeto')/p.relative_to(ROOT)))
for p in (ROOT/'CONTINUIDADE-ASTRO').iterdir():
    if p.is_file() and p.suffix not in ('.zip','.gz','.partial'):
        entries.append((p,Path('projeto/CONTINUIDADE-ASTRO')/p.name))
for name in ('ambiente-linux.tar.gz','microsd-projeto.tar.gz'):
    p=ROOT/'CONTINUIDADE-ASTRO'/name
    assert p.is_file();entries.append((p,Path('ambiente-linux/base-20261116')/name))
for p in (DELIVERY/'ambiente-linux').glob('*.tar.gz'):
    entries.append((p,Path('ambiente-linux/atual-20261207')/p.name))
private_manifest=[]
target=DELIVERY/'astro-projeto-completo-PRIVADO-20261207.zip'
with zipfile.ZipFile(target,'w',allowZip64=True) as z:
    z.writestr('LEIA-PRIMEIRO-PRIVADO.txt',(ROOT/'RETOMADA-20261207.md').read_text())
    last=time.monotonic()
    for index,(p,name) in enumerate(entries):
        info=zipfile.ZipInfo.from_file(p,str(name).replace('\\','/'))
        info.compress_type=zipfile.ZIP_STORED if p.suffix.lower() in ('.gz','.zip','.xz','.mp4','.png','.jpg','.exe') else zipfile.ZIP_DEFLATED
        info._compresslevel=1
        digest=hashlib.sha256();size=0
        with p.open('rb') as src,z.open(info,'w',force_zip64=True) as dst:
            while data:=src.read(2**20):digest.update(data);size+=len(data);dst.write(data)
        private_manifest.append({'path':str(name),'bytes':size,'sha256':digest.hexdigest()})
        if time.monotonic()-last>25:
            print(f'PRIVATE_PROGRESS {index+1}/{len(entries)} {name}',flush=True);last=time.monotonic()
    z.writestr('MANIFESTO-ARQUIVOS-SHA256.json',json.dumps(private_manifest,indent=2))
(DELIVERY/'private-manifest.json').write_text(json.dumps(private_manifest,indent=2)+'\n')
print('PRIVATE_READY',target.stat().st_size,'bytes',len(private_manifest),'files',flush=True)
for archive in (target,DELIVERY/'astro-codigo-publico-20261207.zip'):
    with zipfile.ZipFile(archive) as z:
        bad=z.testzip();assert bad is None,(archive,bad)
    digest=hashlib.sha256()
    with archive.open('rb') as f:
        while data:=f.read(2**20):digest.update(data)
    (DELIVERY/(archive.name+'.sha256')).write_text(digest.hexdigest()+'  '+archive.name+'\n')
    print('ZIP_VERIFIED',archive.name,flush=True)
