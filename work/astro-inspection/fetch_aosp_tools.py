from pathlib import Path
import base64
import hashlib
import json
import urllib.request

base = Path(__file__).resolve().parent / 'aosp-tools'
base.mkdir(exist_ok=True)
urls = {
    'avbtool.py': 'https://android.googlesource.com/platform/external/avb/+/refs/heads/main/avbtool.py?format=TEXT',
    'unpack_bootimg.py': 'https://android.googlesource.com/platform/system/tools/mkbootimg/+/refs/heads/android11-release/unpack_bootimg.py?format=TEXT',
}
manifest = {}
for name, url in urls.items():
    with urllib.request.urlopen(url, timeout=60) as response:
        content = base64.b64decode(response.read())
    (base / name).write_bytes(content)
    manifest[name] = {'url': url, 'sha256': hashlib.sha256(content).hexdigest()}
    print(name, len(content), manifest[name]['sha256'])
(base / 'sources.json').write_text(json.dumps(manifest, indent=2) + '\n')
