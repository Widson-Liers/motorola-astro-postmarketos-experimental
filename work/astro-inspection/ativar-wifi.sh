set -eu
mkdir -p /vendor/firmware/wlan/qca_cld
cp /run/vendor-audio/etc/wifi/WCNSS_qcom_cfg.ini /vendor/firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini
nohup python3 -u /run/wifi-firmware-loader.py >/run/astro-record/wifi-firmware.txt 2>&1 </dev/null &
sleep 1
insmod /run/qca_cld3_wlan.ko > /run/astro-record/wifi-driver.txt 2>&1
sleep 3
ip link
cat /run/astro-record/wifi-firmware.txt
dmesg | tail -n 24
