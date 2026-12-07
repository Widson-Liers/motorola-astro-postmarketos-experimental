"""Five-minute renewable maintenance lease, capped at two hours."""
import os
from pathlib import Path
import signal
import subprocess
import time

heartbeat = Path('/run/astro-maint-heartbeat')
heartbeat.touch()
started = time.monotonic()
# Only cancel the early watchdog after the replacement has its reboot handle.
with open('/proc/sysrq-trigger', 'w') as reboot:
    os.kill(int(os.environ['ASTRO_WATCHDOG_PID']), signal.SIGTERM)
    print('Maintenance lease: 300 seconds, maximum 7200 seconds', flush=True)
    reason = 'two-hour maximum reached'
    while time.monotonic() - started < 7200:
        if time.time() - heartbeat.stat().st_mtime >= 300:
            reason = 'five-minute heartbeat lease expired'
            break
        time.sleep(5)
    record = Path('/run/astro-record')
    if record.is_dir():
        try:
            (record / 'watchdog.txt').write_text(
                f'reason={reason}\nelapsed_seconds={time.monotonic()-started:.1f}\n'
                f'heartbeat_age_seconds={time.time()-heartbeat.stat().st_mtime:.1f}\n')
            with (record / 'kernel-final.txt').open('wb') as output:
                subprocess.run(['dmesg'], stdout=output, stderr=subprocess.STDOUT, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f'Final diagnostic capture failed: {exc}', flush=True)
    print(f'Automatic return: {reason}', flush=True)
    os.sync()
    reboot.write('b\n')
    reboot.flush()
