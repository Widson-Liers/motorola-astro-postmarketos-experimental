from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tarfile

inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
kernel = Path('/home/USER/nura/kernel-build-astro')
source = Path('/home/USER/nura/kernel-astro')
stock = Path('/home/USER/nura/stock-firmware-astro')
stage = Path('/home/USER/nura/port-draft-motorola-astro')
stage.mkdir(exist_ok=True)
release = (kernel / 'include/config/kernel.release').read_text().strip()
modules = Path('/home/USER/nura/staging-kernel-astro/lib/modules') / release

copies = {
    kernel / 'arch/arm64/boot/Image.gz': 'boot/Image.gz',
    kernel / 'arch/arm64/boot/dts/qcom/sdm710-astro-base.dtb': 'boot/dtbs/qcom/sdm710-astro-base.dtb',
    kernel / 'arch/arm64/boot/dts/qcom/sdm710-astro-dvt1a-overlay.dtbo': 'boot/dtbs/qcom/sdm710-astro-dvt1a-overlay.dtbo',
    kernel / 'arch/arm64/boot/dts/qcom/sdm710-astro-evb-overlay.dtbo': 'boot/dtbs/qcom/sdm710-astro-evb-overlay.dtbo',
    kernel / '.config': 'kernel.config',
    inspection / 'config-changes.json': 'config-changes.json',
}
for original, relative in copies.items():
    destination = stage / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(original, destination)
for original in modules.rglob('*'):
    if original.is_file() and not original.is_symlink():
        destination = stage / 'lib/modules' / release / original.relative_to(modules)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, destination)

deviceinfo = '''# Rascunho local; ainda não registrado no pmbootstrap.
# Não é uma receita de gravação nem um port inicializável completo.
# Valores de cabeçalho extraídos do boot.img verificado contra o aparelho.
deviceinfo_format_version="0"
deviceinfo_name="Motorola One Fusion"
deviceinfo_manufacturer="Motorola"
deviceinfo_codename="motorola-astro"
deviceinfo_year="2020"
deviceinfo_arch="aarch64"
deviceinfo_chassis="handset"
deviceinfo_screen_width="720"
deviceinfo_screen_height="1600"
deviceinfo_dtb="qcom/sdm710-astro-base"
deviceinfo_generate_bootimg="true"
deviceinfo_header_version="2"
deviceinfo_append_dtb="false"
deviceinfo_flash_pagesize="4096"
deviceinfo_flash_offset_base="0x00000000"
deviceinfo_flash_offset_kernel="0x00008000"
deviceinfo_flash_offset_ramdisk="0x01000000"
deviceinfo_flash_offset_second="0x00000000"
deviceinfo_flash_offset_tags="0x00000100"
deviceinfo_flash_offset_dtb="0x01f00000"
# Índices informados pelo Android: dtb_idx=0, dtbo_idx=1 (DVT1A).
# Método/destinos de flash, rootfs, cmdline Linux e initramfs ainda pendentes.
'''
(stage / 'deviceinfo.draft').write_text(deviceinfo)

report = {
    'status': 'compiled-kernel-and-draft-only-not-a-boot-image',
    'kernel_release': release,
    'source_commit': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
    'source_tree_clean': not subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain'], text=True).strip(),
    'compiler': 'GCC 15.2.0 (Ubuntu), AArch64 cross compiler',
    'dtc': '1.7.2 external',
    'build_targets': ['Image.gz', 'dtbs', 'modules'],
    'modules': len(list((stage / 'lib/modules').rglob('*.ko'))),
    'hardware_dtb_index': 0,
    'hardware_dtbo_index': 1,
    'dtb_matches_stock_exactly': (stage / 'boot/dtbs/qcom/sdm710-astro-base.dtb').read_bytes() == (stock / 'unpacked-boot/dtb').read_bytes(),
    'dvt1a_overlay_matches_stock_exactly': (stage / 'boot/dtbs/qcom/sdm710-astro-dvt1a-overlay.dtbo').read_bytes() == (stock / 'dtbo-entries/1.dtbo').read_bytes(),
    'files': {},
}
for path in sorted(stage.rglob('*')):
    if path.is_file() and path.name not in {'build-manifest.json', 'README.md'}:
        report['files'][str(path.relative_to(stage))] = {
            'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        }
(stage / 'build-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
(stage / 'README.md').write_text('''# Materiais experimentais do Motorola One Fusion XT2073-2

Este pacote contém um kernel ARM64 compilado, seus módulos assinados, árvores
de hardware e um rascunho de deviceinfo. Não contém uma imagem de boot pronta,
initramfs, rootfs, instalação do Nura ou servidor Jellyfin configurado.

A compilação e verificações em arquivos passaram. A árvore base e a sobreposição
DVT1A são idênticas, byte a byte, às do firmware Android verificado no aparelho.
Isso não comprova que o kernel compilado inicialize ou opere corretamente.

Não grave estes arquivos em partições. O fluxo de teste e os destinos de
armazenamento ainda precisam ser definidos. O bootloader continua bloqueado.
Nenhum comando de gravação, desbloqueio, apagamento ou troca de slot foi executado.

O compilador usado é diferente do Clang 10 original da Motorola. A compilação
apresentou avisos, incluindo avisos do linker sobre segmentos RWX. Os sete
módulos foram assinados com a chave gerada nessa compilação; nenhuma chave
privada foi incluída neste pacote.

Próximas etapas: consultar capacidades e tamanhos pelo bootloader, definir
initramfs/rootfs e linha de comando Linux, revisar requisitos de segurança,
montar uma imagem de teste e só então discutir o teste no aparelho.
''')
destination = workspace / 'outputs/artefatos-experimentais-astro.tar.gz'
if destination.exists():
    raise RuntimeError('Refusing to replace an existing deliverable archive')
with tarfile.open(destination, 'w:gz') as archive:
    archive.add(stage, arcname='astro-experimental', filter=lambda member: None if member.issym() or member.islnk() else member)
print(json.dumps({key: value for key, value in report.items() if key != 'files'}, indent=2))
print('Archive:', destination, destination.stat().st_size)
