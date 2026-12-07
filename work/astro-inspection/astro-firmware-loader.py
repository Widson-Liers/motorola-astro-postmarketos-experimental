"""Supply only the known HLT firmware to a pending kernel sysfs request."""
import hashlib
from pathlib import Path
import time


def supply(request, firmware, expected):
    if request.name not in ('hlt_Himax_firmware.bin', 'Himax_firmware.bin'):
        return False
    payload = firmware.read_bytes()
    if len(payload) != 393216 or hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError('HLT firmware integrity mismatch')
    loading, data = request / 'loading', request / 'data'
    if not loading.exists() or not data.exists():
        return False
    loading.write_text('1\n')
    try:
        with data.open('wb', buffering=0) as stream:
            view = memoryview(payload)
            while view:
                size = stream.write(view)
                if not size:
                    raise OSError('Short firmware write')
                view = view[size:]
        loading.write_text('0\n')
    except Exception:
        try:
            loading.write_text('-1\n')
        except OSError:
            pass
        raise
    print(f'Firmware delivered: {request.name} bytes={len(payload)} sha256={expected}', flush=True)
    return True


def main():
    firmware = Path('/vendor/firmware/hlt_Himax_firmware.bin')
    expected = Path('/astro-himax-firmware.sha256').read_text().strip()
    print('HLT firmware helper started', flush=True)
    served = set()
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        for request in Path('/sys/class/firmware').glob('*'):
            if request.name in served:
                continue
            try:
                if supply(request, firmware, expected):
                    served.add(request.name)
            except (OSError, ValueError) as exc:
                print(f'Firmware helper error: {request.name}: {exc}', flush=True)
                served.add(request.name)
        time.sleep(0.1)
    print(f'Firmware helper completed; requests served={len(served)}', flush=True)


if __name__ == '__main__':
    main()
