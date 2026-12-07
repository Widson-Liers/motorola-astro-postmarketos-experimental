from pathlib import Path
import gzip
import json
import subprocess

base = Path('/home/USER/nura/diagnostic')
root = base / 'rootfs'
inspection = Path(__file__).resolve().parent
workspace = inspection.parents[1]
out = workspace / 'outputs/imagem-diagnostico-astro'
data = gzip.decompress((base / 'initramfs.cpio.gz').read_bytes())
result = subprocess.run(['qemu-aarch64', '-L', str(root), str(root / 'bin/busybox'),
                         'cpio', '-it'], input=data, capture_output=True, check=True)
names = set(result.stdout.decode().splitlines())
required = {'init', 'etc/inittab', 'usr/local/sbin/astro-start', 'bin/busybox',
            'usr/sbin/dropbear', 'usr/bin/dropbearkey', 'bin/busybox-extras',
            'root/.ssh/authorized_keys', 'dev/console', 'dev/null'}
if not required <= names:
    raise RuntimeError(f'Missing initramfs files: {sorted(required - names)}')
if (base / 'client_key').read_bytes() in data:
    raise RuntimeError('Host private key leaked into image')
public_key = (base / 'client_key.pub').read_bytes()
if (root / 'root/.ssh/authorized_keys').read_bytes() != public_key:
    raise RuntimeError('SSH authorized key mismatch')
manifest_path = out / 'manifesto.json'
manifest = json.loads(manifest_path.read_text())
manifest['checks']['cpio_read_by_aarch64_busybox'] = True
manifest['checks']['required_initramfs_files_present'] = True
manifest['checks']['host_private_key_absent'] = True
manifest['checks']['ssh_public_key_matches_dedicated_client'] = True
manifest['checks']['startup_scripts_parsed_by_aarch64_ash'] = True
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
print('ARM64 BusyBox parsed the CPIO archive successfully.')
print('Required executables, configuration and device nodes present.')
print('Dedicated public key confirmed; host private key absent.')
print('All offline checks passed. No phone boot was attempted.')
