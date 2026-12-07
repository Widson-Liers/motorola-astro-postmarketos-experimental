"""Etapas locais reproduzíveis do projeto astro. Não oferece gravação de partições."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

import diagnostico as d

HERE = Path(__file__).resolve().parent
CACHE = d.FILES / 'pipeline'


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.partial')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def inputs(maintenance=False):
    # Conservative source list: extra rebuilds are preferable to stale images.
    paths = list(HERE.glob('*.py')) + list(HERE.glob('*.sh'))
    paths.append(HERE / 'busybox-diagnostic-arm64')
    environment = d.ROOT / 'CONTINUIDADE-ASTRO/AMBIENTE.txt'
    if environment.is_file():
        paths.append(environment)
    if maintenance:
        paths += [d.FILES / 'maintenance' / name for name in
                  ('runtime.tar.gz', 'keys/id_ed25519.pub', 'keys/host_ed25519')]
    paths += [d.ROOT / name for name in (
        'outputs/twrp-astro/astro-audio-kernel-e-modulos.img',
        'outputs/instalacao-astro/astro-diagnostico-xorg-ram.img',
        'outputs/instalacao-astro/xorg-himax/modesetting-panel.so',
        'outputs/instalacao-astro/jellyfin-microsd.sh',
        'outputs/instalacao-astro/montar-interna.sh',
        'outputs/instalacao-astro/iniciar-interna.sh',
        'outputs/instalacao-astro/audio-interno.py')]
    return {str(p.relative_to(d.ROOT)): sha(p) for p in sorted(set(paths))}


def build(maintenance=False):
    active_path = d.FILES / 'active-image.json'
    if active_path.is_file() and json.loads(active_path.read_text()).get('kernel_sha256'):
        raise ValueError('Kernel NCM corrigido ativo. O build genérico usa o kernel antigo e foi bloqueado para não perder a correção. Use o procedimento KERNEL-NCM.md.')
    CACHE.mkdir(parents=True, exist_ok=True)
    inventory = inputs(maintenance)
    key = hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()
    receipt = CACHE / (key + '.json')
    if receipt.exists():
        data = json.loads(receipt.read_text())
        artifact = d.FILES / data['image']
        if artifact.is_file() and sha(artifact) == data['sha256']:
            save(d.FILES / 'active-image.json', data)
            print('Compilação reaproveitada; imagem e fontes conferidas. ' + data['sha256'])
            return
    # Preserve previous fixed-name output before the existing builder runs.
    output = d.FILES / ('astro-himax-maintenance-ram.img' if maintenance else 'astro-himax-early-record-ram.img')
    if output.exists():
        backup = CACHE / (sha(output) + '.img')
        if not backup.exists():
            shutil.copyfile(output, backup)
    log = CACHE / (key + '.log')
    with log.open('w') as stream:
        result = subprocess.run([sys.executable, str(HERE / 'build-internal-boot.py'),
                                 '--xorg-sd', '--himax'] + (['--maintenance'] if maintenance else []), cwd=d.ROOT, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'Build falhou. Registro completo: {log}')
    digest = sha(output)
    artifact = d.FILES / ('astro-build-' + digest + '.img')
    if not artifact.exists():
        shutil.copyfile(output, artifact)
    elif sha(artifact) != digest:
        raise ValueError('Artefato existente com conteúdo inesperado.')
    data = {'image': artifact.name, 'sha256': digest, 'inputs': inventory,
            'maintenance': maintenance, 'scope': 'ramdisk; kernel e rootfs preservados', 'build_log': str(log.relative_to(d.ROOT))}
    save(receipt, data)
    save(d.FILES / 'active-image.json', data)
    print('Imagem gerada e preservada por hash: ' + digest)


def run_path(value):
    if not value or not re.fullmatch('[0-9a-f]{32}', value):
        raise ValueError('Informe o ID da execução.')
    path = d.RUNS / value
    if not path.is_dir():
        raise ValueError('Execução desconhecida.')
    return path


def register(run, observation=None, next_step=None):
    report = d.summary(run)
    if (run / 'coleta-ausente.txt').exists():
        report += '\n' + (run / 'coleta-ausente.txt').read_text(encoding='utf-8').strip()
    meta_path = run / 'execucao.json'
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    if observation:
        meta['observacao_fisica'] = observation
    if next_step:
        meta['proximo_passo'] = next_step
    save(meta_path, meta)
    report += '\nObservação física: ' + meta.get('observacao_fisica', 'pendente')
    report += '\nPróximo passo: ' + meta.get('proximo_passo', 'analisar evidência faltante antes de repetir')
    (run / 'resumo.md').write_text(report + '\n', encoding='utf-8')
    state = d.ROOT / 'ESTADO.md'
    text = state.read_text(encoding='utf-8-sig')
    start, end = '<!-- EXECUCAO-ATUAL -->', '<!-- /EXECUCAO-ATUAL -->'
    block = start + '\n' + report + '\n' + end
    if start in text and end in text:
        begin, rest = text.split(start, 1)
        text = begin + block + rest.split(end, 1)[1]
    else:
        text = block + '\n\n' + text
    temporary = state.with_suffix('.md.partial')
    temporary.write_text(text, encoding='utf-8')
    temporary.replace(state)
    print(report)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('etapa', choices=['compilar', 'compilar-manutencao', 'verificar', 'preparar', 'testar', 'coletar', 'resumo', 'registrar', 'logs'])
    cli.add_argument('id', nargs='?')
    cli.add_argument('--hipotese')
    cli.add_argument('--mudanca')
    cli.add_argument('--esperado')
    cli.add_argument('--observacao')
    cli.add_argument('--proximo')
    cli.add_argument('--autorizado', action='store_true')
    cli.add_argument('--cartao', type=Path)
    cli.add_argument('--tema', choices=['inicio', 'toque', 'video'], default='inicio')
    args = cli.parse_args()
    if args.etapa in ('compilar', 'compilar-manutencao'):
        return build(args.etapa == 'compilar-manutencao')
    if args.etapa == 'verificar':
        d.check_files()
        print('Imagem e kit conferidos; nenhuma operação no telefone.')
        return
    if args.etapa == 'preparar':
        if not all((args.hipotese, args.mudanca, args.esperado)):
            cli.error('Preparar exige --hipotese, --mudanca e --esperado.')
        d.check_files()
        run = d.RUNS / uuid.uuid4().hex
        stage = run / 'ASTRODIAG'
        stage.mkdir(parents=True)
        shutil.copyfile(d.KIT, stage / 'stack.tar')
        (stage / 'request.txt').write_text(run.name + '\n', encoding='ascii')
        save(run / 'execucao.json', {'hipotese': args.hipotese, 'mudanca': args.mudanca,
             'esperado': args.esperado, 'image': d.IMAGE.name, 'sha256': d.IMAGE_HASH})
        print(f'ID {run.name}\nKit local: {stage}')
        return
    run = run_path(args.id)
    if args.etapa == 'testar':
        if not args.autorizado:
            cli.error('Testar exige autorização específica e --autorizado.')
        meta = json.loads((run / 'execucao.json').read_text())
        if (meta['image'], meta['sha256']) != (d.IMAGE.name, d.IMAGE_HASH):
            raise ValueError('A imagem mudou desde a preparação; prepare outra execução.')
        try:
            d.run_trial(run)
        except Exception as exc:
            d.note(run, str(exc))
            raise
        finally:
            register(run)
    elif args.etapa == 'coletar':
        d.collect(run, card=args.cartao, serial=None if args.cartao else d.phone())
        register(run)
    elif args.etapa in ('resumo', 'registrar'):
        register(run, args.observacao, args.proximo)
    else:
        pattern = {'inicio': r'astro-native|mount|mmc|sdhci|panic|stopped|error|fail',
                   'toque': r'himax|firmware|irq|raw |TOTAL_EVENTS|touch|input|error|fail',
                   'video': r'astro-drm|DSI|PANEL_DEAD|SetCrtc|AddFB|SIGSEGV|\(EE\)'}[args.tema]
        matches = []
        for name in d.REPORTS:
            path = run / name
            if path.is_file():
                for line in path.read_text(errors='replace').splitlines():
                    if re.search(pattern, line, re.I):
                        matches.append(f'{name}: {line[:400]}')
        print('\n'.join(matches[-50:]) or 'Nenhuma linha correspondente; registros originais preservados.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit('Projeto: ' + str(exc))
