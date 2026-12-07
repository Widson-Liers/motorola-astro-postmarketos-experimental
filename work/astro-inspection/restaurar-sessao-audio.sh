set -euo pipefail
a=work/android-platform-tools/platform-tools/adb.exe
o=outputs/twrp-astro
r=/tmp/pmos-session/root
"$a" -d shell "mkdir -p $r"
"$a" -d exec-in "cd $r && gzip -dc | tar -xpf -" < "$o/sessao-apps.tar.gz"
"$a" -d shell "mkdir -p $r/tmp/portrait-home $r/dev $r/sys $r/run $r/proc $r/home $r/media $r/mnt; chmod 1777 $r/tmp"
"$a" -d exec-in "cd $r/tmp/portrait-home && gzip -dc | tar -xpf -" < "$o/sessao-xfce-config.tar.gz"
"$a" -d shell "mount -t proc proc $r/proc && mount -t sysfs sysfs $r/sys && mount -t tmpfs tmpfs $r/dev && mount -t tmpfs tmpfs $r/run"
"$a" -d shell "mkdir -p $r/dev/snd; mount -o bind /dev/snd $r/dev/snd; chroot $r /usr/bin/aplay -l | head -8"
