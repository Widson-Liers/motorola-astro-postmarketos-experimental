export DISPLAY=:1 HOME=/tmp/portrait-home XDG_RUNTIME_DIR=/run/portrait
export PULSE_SERVER=unix:/run/portrait/pulse/native
nohup mpv --no-config --title='Teste de video no Motorola' --fullscreen --loop-file=3 --volume=70 --hwdec=auto --log-file=/run/astro-record/video-local-mpv.txt /media/Hub-sda1/Jellyfin-Teste/Teste-Motorola.mp4 </dev/null >/run/astro-record/video-local-launch.txt 2>&1 &
echo "Player iniciado, PID $!"
sleep 4
tail -n 14 /run/astro-record/video-local-launch.txt
