set -euo pipefail
out=outputs/instalacao-astro
adb=work/android-platform-tools/platform-tools/adb.exe
"$adb" -d exec-out chroot /tmp/pmos-session/root /bin/busybox tar -C / -cf - --exclude=./dev --exclude=./sys --exclude=./proc --exclude=./run --exclude=./media --exclude=./tmp --exclude=./home --exclude=./mnt . | pigz -2 > "$out/sessao-apps.tar.gz.part"
gzip -t "$out/sessao-apps.tar.gz.part"
tar -tzf "$out/sessao-apps.tar.gz.part" > "$out/sessao-apps.lista"
for file in ./usr/lib/firefox/firefox ./usr/bin/galculator ./usr/bin/mpv ./reproduzir.py ./touch.py ./cursor.py ./etc/X11/portrait.conf; do grep -Fxq "$file" "$out/sessao-apps.lista"; done
mv "$out/sessao-apps.tar.gz.part" "$out/sessao-apps.tar.gz"
"$adb" -d exec-out chroot /tmp/pmos-session/root /bin/busybox tar -C /tmp/portrait-home -cf - .config .local/share/applications | gzip > "$out/sessao-xfce-config.tar.gz"
gzip -t "$out/sessao-xfce-config.tar.gz"
"$adb" -d pull /tmp/pmos-session/portrait-display "$out/portrait-display"
