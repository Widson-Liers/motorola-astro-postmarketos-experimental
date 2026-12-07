from pathlib import Path, PurePosixPath
import base64
import hashlib
import json
import os
import tarfile
import urllib.request

base = Path('/home/USER/nura/diagnostic')
base.mkdir(exist_ok=True)
root = base / 'rootfs'
if root.exists():
    raise RuntimeError('Refusing to replace an existing rootfs')
name = 'alpine-minirootfs-3.23.8-aarch64.tar.gz'
url = f'https://dl-cdn.alpinelinux.org/alpine/v3.23/releases/aarch64/{name}'
expected = '3f1bd6811370264cc363bb991ff15ac67621b239ea6e25ff2eb22af3d0641473'
with urllib.request.urlopen(url, timeout=60) as response:
    content = response.read()
actual = hashlib.sha256(content).hexdigest()
if actual != expected:
    raise RuntimeError('Official rootfs checksum mismatch')
(base / name).write_bytes(content)
root.mkdir()
with tarfile.open(base / name) as archive:
    def safe_filter(member, destination):
        path = PurePosixPath(member.name)
        if path.is_absolute() or '..' in path.parts:
            raise RuntimeError('Unsafe member path')
        if member.issym() and member.linkname.startswith('/'):
            member = member.replace(linkname=os.path.relpath(
                root / member.linkname.lstrip('/'), root / path.parent))
        return tarfile.data_filter(member, destination)
    archive.extractall(root, filter=safe_filter)

inspection = Path(__file__).resolve().parent
tool_url = 'https://android.googlesource.com/platform/system/tools/mkbootimg/+/refs/heads/android11-release/mkbootimg.py?format=TEXT'
with urllib.request.urlopen(tool_url, timeout=60) as response:
    tool = base64.b64decode(response.read())
(inspection / 'aosp-tools/mkbootimg.py').write_bytes(tool)
manifest = {'rootfs_url': url, 'rootfs_sha256': actual,
            'rootfs_expected_sha256_source': 'https://dl-cdn.alpinelinux.org/alpine/v3.23/releases/aarch64/latest-releases.yaml',
            'mkbootimg_url': tool_url, 'mkbootimg_sha256': hashlib.sha256(tool).hexdigest()}
(base / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
