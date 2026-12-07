import gzip, hashlib, struct
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives.serialization import pkcs7

out=Path("outputs/twrp-astro")
base=Path("/home/USER/nura")
stock=(base/"stock-firmware-astro/unpacked-boot/kernel").read_bytes()
img=bytearray((out/"twrp-publicado.img").read_bytes())
assert hashlib.sha256(img).hexdigest()=="6c413be51d075c21be4e1b97288b76a7702454405026796f84cd0d4244c46a54"
assert hashlib.sha256(stock).hexdigest()=="2976e8b8ca457d0c7e45c298c37cdbfe8519d3e7163bcf1fc9ef6701036ff73f"
orig=(base/"twrp/publicado/kernel").read_bytes()
module=Path("work/astro-inspection/xfce-partes/audio_apr.ko").read_bytes()
print("Signature trailer:",module[-28:])
assert module.endswith(b"~Module signature appended~\n")
length=int.from_bytes(module[-32:-28],"big")
signature=module[-40-length:-40]
import subprocess
p=subprocess.run(["openssl","cms","-inform","DER","-cmsout","-print"],input=signature,capture_output=True)
print("\n".join(l for l in p.stdout.decode().splitlines() if "issuer:" in l or "serialNumber:" in l))
def certificates(kernel):
    raw=gzip.decompress(kernel)
    certs=[]
    for i in range(len(raw)):
        if raw[i:i+2]!=b"\x30\x82":continue
        n=int.from_bytes(raw[i+2:i+4],"big")
        if raw[i+4:i+6]!=b"\x30\x82" or not 400<n<8192:continue
        try: cert=x509.load_der_x509_certificate(raw[i:i+4+n])
        except ValueError:continue
        certs.append(cert)
    return certs
for label,kernel in [("original",stock),("TWRP",orig)]:
    for cert in certificates(kernel):
        print(label,cert.subject.rfc4514_string(),hex(cert.serial_number))
page=4096
assert img[page:page+len(orig)]==orig
rounded=lambda n:(n+page-1)//page*page
assert rounded(len(stock))==rounded(len(orig))
parts=[stock]+[(base/"twrp/publicado"/p).read_bytes() for p in ["ramdisk"]]+[b""]+[(base/"twrp/publicado"/p).read_bytes() for p in ["recovery_dtbo","dtb"]]
def boot_id(parts):
    h=hashlib.sha1()
    for data in parts:
        h.update(data);h.update(struct.pack("<I",len(data)))
    return h.digest()
assert img[576:596]==boot_id([orig]+parts[1:])
img[page:page+rounded(len(orig))]=stock.ljust(rounded(len(stock)),b"\0")
struct.pack_into("<I",img,8,len(stock))
img[576:596]=boot_id(parts)
(out/"astro-audio-stock-kernel.img").write_bytes(img)
print("Imagem:",hashlib.sha256(img).hexdigest())
