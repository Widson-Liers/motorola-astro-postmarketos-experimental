"""Compare the exact preserved images associated with two run IDs; no USB access."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/instalacao-astro'


def inspect(run_id):
    if not re.fullmatch('[0-9a-f]{32}', run_id):
        raise ValueError('ID inválido')
    metadata = json.loads((OUT / 'testes' / run_id / 'execucao.json').read_text())
    path = OUT / metadata['image']
    assert path.parent == OUT
    image = path.read_bytes()
    assert hashlib.sha256(image).hexdigest() == metadata['sha256'], 'SHA256 divergente'
    assert image[:8] == b'ANDROID!'
    page, version = struct.unpack_from('<II', image, 36)
    assert version == 2 and page == 4096
    cursor, parts = page, []
    for field in (8, 16, 24, 1632, 1648):
        size = struct.unpack_from('<I', image, field)[0]
        part = image[cursor:cursor + size]
        assert len(part) == size
        parts.append(part)
        cursor += (size + page - 1) // page * page
    assert cursor == len(image)
    identity = hashlib.sha1()
    for part in parts:
        identity.update(part + struct.pack('<I', len(part)))
    assert image[576:596] == identity.digest(), 'Identificador do boot incorreto'
    archive = gzip.decompress(parts[1])
    cursor, entries, count = 0, {}, Counter()
    while True:
        header = archive[cursor:cursor + 110]
        assert header[:6] == b'070701'
        length, size = int(header[94:102], 16), int(header[54:62], 16)
        name = archive[cursor + 110:cursor + 109 + length].decode()
        begin = (cursor + 110 + length + 3) & ~3
        data = archive[begin:begin + size]
        assert len(data) == size
        entries[name] = {'sha256': hashlib.sha256(data).hexdigest(),
                         'mode': int(header[14:22], 16), 'size': size}
        count[name] += 1
        cursor = (begin + size + 3) & ~3
        if name == 'TRAILER!!!':
            break
    assert entries['init']['mode'] & 0o111, '/init sem permissão de execução'
    return image[:page], parts, entries, {k: v for k, v in count.items() if v > 1}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('controle')
    cli.add_argument('tentativa')
    args = cli.parse_args()
    old, new = inspect(args.controle), inspect(args.tentativa)
    headers = [bytearray(old[0]), bytearray(new[0])]
    for header in headers:
        for begin, end in ((16, 20), (576, 608), (1636, 1644)):
            header[begin:end] = bytes(end - begin)
    a, b = old[2], new[2]
    report = {
        'controle': args.controle, 'tentativa': args.tentativa,
        'sha256_boot_id_gzip_cpio_validos': True,
        'componentes_fora_ramdisk_identicos': all(old[1][i] == new[1][i] for i in (0, 2, 3, 4)),
        'cabecalhos_identicos': old[0] == new[0],
        'cabecalhos_iguais_exceto_tamanho_ramdisk_checksum_offset': headers[0] == headers[1],
        'arquivos_alterados': [k for k in a.keys() & b.keys() if a[k] != b[k]],
        'adicionados': sorted(b.keys() - a.keys()), 'removidos': sorted(a.keys() - b.keys()),
        'init_identico': a['init'] == b['init'],
        'coleta_inicial_identica': a.get('astro-mount-record.sh') == b.get('astro-mount-record.sh'),
        'duplicatas_controle': old[3], 'duplicatas_tentativa': new[3],
    }
    target = OUT / 'testes' / args.tentativa / 'auditoria-imagens.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(target.read_text())
