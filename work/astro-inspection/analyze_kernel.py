from pathlib import Path
import logging
import sys

sys.path.insert(0, '/home/USER/nura/pmbootstrap')
from pmb.core import Config, Context
from pmb.core.arch import Arch
from pmb.core.context import set_context
import pmb.parse.kconfig
import pmb.parse.kconfigcheck

base = Path(__file__).resolve().parent
config = Config()
config.aports = Path('/home/USER/nura/pmaports')
config.work = Path('/home/USER/nura/build-work')
set_context(Context(config))
logging.basicConfig(level=logging.INFO, format='%(message)s', stream=sys.stdout)

print('Stock kernel: default requirements')
passed = pmb.parse.kconfig.check_file(base / 'kernel.config', details=True)
print(f'Default check passed: {passed}')
resolved = base / 'kernel-nura-resolved.config'
if resolved.exists():
    print('\nResolved experimental kernel: default requirements')
    result = pmb.parse.kconfig.check_file(resolved, details=True)
    print(f'Resolved default check passed: {result}')
    if not result:
        raise SystemExit(1)
rules = pmb.parse.kconfigcheck.read_categories(['default'])
fragment = pmb.parse.kconfig.create_fragment_from_rules(
    {'pkgver': '4.9.227'}, rules, Arch.from_str('aarch64'))
(base / 'nura-required.fragment').write_text(
    '# Draft requirements for a separate experimental Linux build.\n'
    '# Not validated by Kconfig or compilation; never flash as-is.\n' + fragment)
