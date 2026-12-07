"""Bounded, non-exclusive evdev capture; does not inject or grab input."""
import fcntl
import json
import os
from pathlib import Path
import select
import struct
import time

deadline = time.monotonic() + 140
event = struct.Struct('@llHHi')
target = None
while time.monotonic() < deadline:
    for candidate in Path('/sys/class/input').glob('event*'):
        name = (candidate / 'device/name').read_text().strip()
        if 'himax' in name.lower():
            target = candidate
            break
    if target:
        break
    time.sleep(1)
if target is None:
    raise SystemExit('No Himax device within capture window')
dev = (target / 'dev').read_text().strip().split(':')
node = '/dev/input/astro-capture'
os.mknod(node, 0o20600, os.makedev(*map(int, dev)))
print('Device', target.name, name, 'event_size', event.size, flush=True)
for capability in sorted((target / 'device/capabilities').glob('*')):
    print('capability', capability.name, capability.read_text().strip(), flush=True)
count = 0
with open(node, 'rb', buffering=0) as stream:
    for axis in (0, 1, 47, 53, 54, 57):
        values = bytearray(24)
        try:
            fcntl.ioctl(stream, 0x80184540 + axis, values, True)
            print('absinfo', axis, struct.unpack('6i', values), flush=True)
        except OSError as exc:
            print('absinfo unavailable', axis, exc.errno, flush=True)
    print('Capture ready; touch and drag', flush=True)
    while time.monotonic() < deadline:
        ready, _, _ = select.select([stream], [], [], min(2, max(0, deadline-time.monotonic())))
        if not ready:
            continue
        data = stream.read(event.size)
        if len(data) != event.size:
            raise RuntimeError('Short input_event')
        _, _, kind, code, value = event.unpack(data)
        count += 1
        if count <= 400:
            print('raw', kind, code, value, flush=True)
    print('TOTAL_EVENTS', count, flush=True)
