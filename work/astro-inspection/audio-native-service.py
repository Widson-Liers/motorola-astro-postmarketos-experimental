"""Expose the verified ALSA speaker PCM through a local PulseAudio socket."""
import grp
import os
from pathlib import Path
import pwd
import subprocess

subprocess.run(['amixer','-c','0','cset','name=PRI_MI2S_RX Audio Mixer MultiMedia1','on'],check=True)
user=pwd.getpwnam('firefox-test')
runtime=Path('/run/audio-pmos');runtime.mkdir(mode=0o700,exist_ok=True)
os.chown(runtime,user.pw_uid,user.pw_gid)
env=dict(os.environ,HOME=user.pw_dir,PATH='/usr/bin:/bin',XDG_RUNTIME_DIR=str(runtime),PULSE_SERVER='unix:/run/audio-pmos/native')
def become_user():
    os.setgroups([grp.getgrnam('audio').gr_gid,1005,3003])
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)
subprocess.run(['pulseaudio','-n','--daemonize=yes','--exit-idle-time=-1',
    '-L','module-alsa-sink device=hw:0,0 sink_name=motorola rate=48000 channels=2',
    '-L','module-native-protocol-unix socket=/run/audio-pmos/native auth-anonymous=1'],
    env=env,preexec_fn=become_user,check=True,timeout=20)
subprocess.run(['pactl','--server=unix:/run/audio-pmos/native','set-sink-volume','motorola','50%'],check=True)
subprocess.run(['pactl','--server=unix:/run/audio-pmos/native','list','short','sinks'],check=True)
# Desktop applications use the same local sink even without an exported server.
config=Path('/tmp/portrait-home/.config/pulse')
config.mkdir(parents=True,exist_ok=True)
(config/'client.conf').write_text('default-server = unix:/run/audio-pmos/native\nautospawn = no\n')
