import fcntl
import os
import select
import socket
import struct
import subprocess

tap = os.open("/dev/net/tun", os.O_RDWR)
fcntl.ioctl(tap, 0x400454ca, struct.pack("16sH", b"usbpmos", 0x1002))
link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
link.connect("\0pmos-ethernet-39732")
def ip(*args):
    subprocess.run(["/bin/busybox", "ip", *args], check=True)
ip("addr", "add", "10.73.0.2/24", "dev", "usbpmos")
ip("link", "set", "dev", "usbpmos", "up")
ip("route", "add", "default", "via", "10.73.0.1", "dev", "usbpmos")
with open("/etc/resolv.conf","w") as resolv:
    resolv.write("nameserver 10.73.0.3\n")
print("Rede USB ativa",flush=True)
pending = bytearray()
while True:
    readable, _, _ = select.select([link,tap], [], [])
    if tap in readable:
        frame = os.read(tap,65536)
        link.sendall(struct.pack("!I",len(frame))+frame)
    if link in readable:
        chunk = link.recv(65536)
        if not chunk:
            break
        pending.extend(chunk)
        while len(pending) >= 4:
            size = struct.unpack_from("!I",pending)[0]
            if not 14 <= size <= 65536:
                raise ValueError("Quadro inválido")
            if len(pending) < size+4:
                break
            os.write(tap,pending[4:4+size])
            del pending[:4+size]
