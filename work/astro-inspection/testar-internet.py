import socket
import urllib.request
host = "postmarketos.org"
print("DNS:", socket.gethostbyname(host), flush=True)
with urllib.request.urlopen("https://postmarketos.org/", timeout=12) as reply:
    print("HTTPS:", reply.status, "bytes lidos:",len(reply.read(512)))
