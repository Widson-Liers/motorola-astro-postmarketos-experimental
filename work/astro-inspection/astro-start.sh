#!/bin/sh
# RAM-only diagnostic startup. No filesystem from a disk is mounted here.
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mkdir -p /dev/pts /run /tmp
mount -t devpts devpts /dev/pts
mount -t tmpfs -o mode=0755 tmpfs /run
mount -t tmpfs -o mode=1777 tmpfs /tmp
mkdir -p /run/astro
exec >>/run/astro/startup.log 2>&1
hostname astro-diag
echo 'Astro Linux diagnostic: RAM-only startup'
echo /sbin/mdev > /proc/sys/kernel/hotplug
mdev -s

# Apply a volatile read-only flag to discovered internal/external disks.
for disk in /dev/mmcblk[0-9] /dev/mmcblk[0-9]p* /dev/sd? /dev/sd?[0-9]*; do
    [ -b "$disk" ] && blockdev --setro "$disk"
done

setup_usb() {
    mkdir -p /sys/kernel/config
    mount -t configfs configfs /sys/kernel/config || return 1
    gadget=/sys/kernel/config/usb_gadget/astro_diag
    mkdir -p "$gadget" || return 1
    cd "$gadget" || return 1
    echo 0x1d6b > idVendor || return 1
    echo 0x0104 > idProduct || return 1
    echo 0x0200 > bcdUSB || return 1
    echo 0x0100 > bcdDevice || return 1
    echo 0xef > bDeviceClass || return 1
    echo 0x02 > bDeviceSubClass || return 1
    echo 0x01 > bDeviceProtocol || return 1
    mkdir -p strings/0x409 configs/c.1/strings/0x409 functions/rndis.usb0 || return 1
    echo astro-diag > strings/0x409/serialnumber || return 1
    echo 'Experimental Linux' > strings/0x409/manufacturer || return 1
    echo 'Astro RAM diagnostic' > strings/0x409/product || return 1
    echo 'USB diagnostic link' > configs/c.1/strings/0x409/configuration || return 1
    echo 100 > configs/c.1/MaxPower || return 1
    echo 02:00:00:00:00:01 > functions/rndis.usb0/dev_addr || return 1
    echo 02:00:00:00:00:01 > functions/rndis.usb0/host_addr || return 1
    echo 1 > os_desc/use || return 1
    echo 0xcd > os_desc/b_vendor_code || return 1
    echo MSFT100 > os_desc/qw_sign || return 1
    echo RNDIS > functions/rndis.usb0/os_desc/interface.rndis/compatible_id || return 1
    echo 5162001 > functions/rndis.usb0/os_desc/interface.rndis/sub_compatible_id || return 1
    ln -s ../../functions/rndis.usb0 configs/c.1/rndis.usb0 || return 1
    ln -s ../configs/c.1 os_desc/c.1 || return 1
    controller=
    for attempt in $(seq 1 30); do
        for candidate in /sys/class/udc/*; do
            if [ -e "$candidate" ]; then controller=${candidate##*/}; break; fi
        done
        [ -n "$controller" ] && break
        sleep 1
    done
    [ -n "$controller" ] || { echo 'No USB device controller'; return 1; }
    echo "$controller" > UDC || return 1
    interface=
    for attempt in $(seq 1 30); do
        for candidate in /sys/class/net/usb[0-9]* /sys/class/net/rndis[0-9]*; do
            if [ -e "$candidate" ]; then interface=${candidate##*/}; break; fi
        done
        [ -n "$interface" ] && break
        sleep 1
    done
    [ -n "$interface" ] || { echo 'No USB network interface'; return 1; }
    ifconfig "$interface" 172.16.42.1 netmask 255.255.255.0 up || return 1
    cat > /run/astro/udhcpd.conf <<EOF
start 172.16.42.2
end 172.16.42.2
interface $interface
option subnet 255.255.255.0
option lease 3600
lease_file /run/astro/udhcpd.leases
pidfile /run/astro/udhcpd.pid
EOF
    /bin/busybox-extras udhcpd -f /run/astro/udhcpd.conf >/run/astro/dhcp.log 2>&1 &
    /usr/bin/dropbearkey -t ed25519 -f /run/astro/hostkey > /run/astro/keygen.log 2>&1 || return 1
    /usr/sbin/dropbear -F -E -s -j -k -r /run/astro/hostkey \
        -p 172.16.42.1:22 >/run/astro/ssh.log 2>&1 &
    echo "USB link ready on $interface; SSH key authentication only"
}
setup_usb || echo 'USB setup failed; inspect this log from the local console'
cd /
echo 'No disk filesystem was mounted. Ethernet and Wi-Fi were not configured.'
dmesg > /run/astro/kernel.log
