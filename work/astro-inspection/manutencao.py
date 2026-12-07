"""Cliente de manutenção USB; executar no WSL, com verificação da chave do telefone."""
import argparse
import io
import json
import ipaddress
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

root = Path(__file__).resolve().parents[2]
keys = root / 'outputs/instalacao-astro/maintenance/keys'
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('acao', choices=['estado', 'renovar', 'manter', 'executar', 'enviar', 'coletar', 'voltar-android'])
cli.add_argument('comando', nargs='?')
cli.add_argument('--host', default='172.16.42.1')
cli.add_argument('--destino', help='arquivo de destino em /run para enviar')
cli.add_argument('--arquivo-comando', type=Path, help='comando remoto lido de arquivo local, evitando escapes de shell no Windows')
args = cli.parse_args()
address = ipaddress.IPv4Address(args.host)
if not address.is_private:
    cli.error('O acesso de manutenção exige endereço IPv4 privado.')
commands = {
    'estado': 'uname -r; ip addr show dev usb0; pidof Xorg xfce4-panel',
    'renovar': 'echo "Prazo renovado por cinco minutos"',
    'voltar-android': 'sync; reboot -f',
}
if args.acao == 'executar' and not (args.comando or args.arquivo_comando):
    cli.error('Informe o comando remoto como um único argumento.')
if args.acao == 'enviar':
    if not args.comando or not args.destino or not re.fullmatch(r'/run/[A-Za-z0-9_.-]+', args.destino):
        cli.error('Enviar exige arquivo local e --destino /run/NOME.')
    upload = Path(args.comando).read_bytes()
    command = 'cat > ' + args.destino
elif args.acao == 'coletar':
    if not args.comando or not re.fullmatch('[0-9a-f]{32}', args.comando):
        cli.error('Informe o ID da sessão para coletar por SSH.')
    import diagnostico as d
    import projeto
    run = d.RUNS / args.comando
    if not run.is_dir():
        cli.error('Execução desconhecida.')
    command = 'dmesg > /run/astro-record/kernel-live.txt; { ip addr show; ip route; cat /proc/net/dev; netstat -lntp; } > /run/astro-record/network-live.txt 2>&1; tar -cf - -C /run/astro-record .'
elif args.acao == 'manter':
    minutes = int(args.comando or '30')
    if not 1 <= minutes <= 120:
        cli.error('Prazo deve ficar entre 1 e 120 minutos.')
    command = f'echo "Manutencao mantida por ate {minutes} minutos"; for iteration in $(seq 1 {minutes*2}); do touch /run/astro-maint-heartbeat; sleep 30; done'
else:
    command = (args.arquivo_comando.read_text(encoding='utf-8-sig') if args.arquivo_comando else args.comando) if args.acao == 'executar' else commands[args.acao]
with tempfile.TemporaryDirectory(prefix='astro-ssh-') as directory:
    key = Path(directory) / 'identity'
    shutil.copyfile(keys / 'id_ed25519', key)
    key.chmod(0o600)
    ssh_command = ['ssh', '-i', str(key), '-p', '2222',
        '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3',
        '-o', 'StrictHostKeyChecking=yes', '-o', f'UserKnownHostsFile={keys / "known_hosts"}',
        '-o', 'HostKeyAlias=[172.16.42.1]:2222',
        'root@'+str(address),
        'touch /run/astro-maint-heartbeat; export DISPLAY=:1; ' + command]
    if args.acao == 'enviar':
        raise SystemExit(subprocess.run(ssh_command, input=upload, timeout=30).returncode)
    if args.acao != 'coletar':
        raise SystemExit(subprocess.run(ssh_command).returncode)
    result = subprocess.run(ssh_command, capture_output=True, check=True, timeout=45)
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        members = {item.name.removeprefix('./'): item for item in archive.getmembers() if item.isfile()}
        assert 'run-id.txt' in members
        assert archive.extractfile(members['run-id.txt']).read().decode().strip() == run.name
        for name in d.REPORTS:
            if name not in members:
                continue
            data = archive.extractfile(members[name]).read()
            temporary = run / (name+'.partial')
            temporary.write_bytes(data)
            temporary.replace(run/name)
    metadata_path = run / 'execucao.json'
    metadata = json.loads(metadata_path.read_text())
    metadata['ssh_confirmado'] = True
    projeto.save(metadata_path, metadata)
    projeto.register(run, next_step='SSH USB autenticado; registros recolhidos ao vivo; preservar esta sessão e a imagem corrigida')
