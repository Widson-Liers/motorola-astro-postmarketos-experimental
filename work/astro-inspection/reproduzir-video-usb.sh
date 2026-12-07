export DISPLAY=:1 HOME=/tmp/portrait-home XDG_RUNTIME_DIR=/run/portrait
export PULSE_SERVER=unix:/run/portrait/pulse/native
nohup mpv --no-config --title='Teste de video e som' --vo=x11 --hwdec=no --fullscreen --loop-file=3 --volume=70 --log-file=/run/astro-record/video-local-mpv.txt /run/teste-motorola.mp4 </dev/null >/run/astro-record/video-local-launch.txt 2>&1 &
echo "Player PID $!"
sleep 3
head -n 18 /run/astro-record/video-local-launch.txt
