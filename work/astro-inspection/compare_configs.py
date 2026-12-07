from pathlib import Path
import json

base = Path(__file__).resolve().parent

def parse(path):
    result = {}
    for line in path.read_text().splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            key, value = line.split('=', 1)
            result[key] = value
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            result[line[2:-11]] = 'n'
    return result

stock = parse(base / 'kernel.config')
resolved = parse(base / 'kernel-nura-resolved.config')
changes = {
    key: {'stock': stock.get(key, 'absent'), 'experimental': resolved.get(key, 'absent')}
    for key in sorted(stock.keys() | resolved.keys())
    if stock.get(key) != resolved.get(key)
}
(base / 'config-changes.json').write_text(json.dumps(changes, indent=2) + '\n')
for key, values in changes.items():
    print(f"{key}: {values['stock']} -> {values['experimental']}")
print(f'{len(changes)} differences')
