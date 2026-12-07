export DISPLAY=:1 HOME=/tmp/portrait-home XDG_RUNTIME_DIR=/run/portrait
nohup python3 -u /run/hub-nativo.py --minutes 120 --epoch 1794839724 </dev/null >/run/astro-record/hub-worker.txt 2>&1 &
echo Monitor_PID=$!
sleep 2
cat /run/astro-record/hub.txt

