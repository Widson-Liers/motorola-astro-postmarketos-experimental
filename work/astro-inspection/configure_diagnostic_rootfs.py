from pathlib import Path
import os
import shutil
import subprocess

base = Path('/home/USER/nura/diagnostic')
root = base / 'rootfs'
inspection = Path(__file__).resolve().parent
key = base / 'client_key'
if not key.exists():
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C',
                    'astro-diagnostic-only', '-f', str(key)], check=True)
for path in (key, key.with_suffix('.pub')):
    os.chown(path, 1000, 1000)
key.chmod(0o600)
ssh = root / 'root/.ssh'
ssh.mkdir(parents=True, exist_ok=True)
ssh.chmod(0o700)
shutil.copyfile(key.with_suffix('.pub'), ssh / 'authorized_keys')
(ssh / 'authorized_keys').chmod(0o600)

# A valid, discarded random password hash avoids locked-account ambiguity.
# SSH still rejects every password because dropbear is started with -s.
password_hash = subprocess.check_output(['openssl', 'passwd', '-6', '-stdin'],
                                       input=os.urandom(48).hex().encode()).decode().strip()
shadow_path = root / 'etc/shadow'
shadow = shadow_path.read_text().splitlines()
shadow = [':'.join([fields[0], password_hash, *fields[2:]])
          if fields[0] == 'root' else ':'.join(fields)
          for fields in (line.split(':') for line in shadow)]
shadow_path.write_text('\n'.join(shadow) + '\n')
shadow_path.chmod(0o600)

(root / 'init').write_text('#!/bin/sh\nexport PATH=/usr/sbin:/usr/bin:/sbin:/bin\nexec /sbin/init\n')
(root / 'init').chmod(0o755)
startup = root / 'usr/local/sbin/astro-start'
startup.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(inspection / 'astro-start.sh', startup)
startup.chmod(0o755)
(root / 'etc/inittab').write_text('''::sysinit:/usr/local/sbin/astro-start
tty1::respawn:/sbin/getty -n -l /bin/sh 115200 tty1
::ctrlaltdel:/sbin/reboot -f
::shutdown:/bin/sync
''')
(root / 'etc/motd').write_text('''Astro Linux diagnostic (Alpine, RAM-only).
Not a finished Nura port. No Jellyfin service.
USB SSH: key authentication only. Local physical console: root shell.
No disk filesystem is mounted automatically. Logs: /run/astro/.
''')
for name in ('proc', 'sys', 'dev', 'run', 'tmp'):
    (root / name).mkdir(exist_ok=True)
print('Diagnostic rootfs configured; private client key remains outside the image.')
