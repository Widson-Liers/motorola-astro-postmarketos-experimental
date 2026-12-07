import sys,gzip,struct,io
from pathlib import Path
sys.path.insert(0,'work/astro-inspection')
import diagnostico as d
b=d.IMAGE.read_bytes(); p=struct.unpack_from('<I',b,36)[0]; k,n=struct.unpack_from('<I4xI',b,8); s=p+((k+p-1)//p*p); a=gzip.decompress(b[s:s+n]); pos=0
while True:
 h=a[pos:pos+110]; l=int(h[94:102],16); n=int(h[54:62],16); name=a[pos+110:pos+109+l].decode(); start=(pos+110+l+3)&~3; data=a[start:start+n]; pos=(start+n+3)&~3
 if 'Himax' in name or name.endswith('firmware') or ('firmware' in name and int(h[14:22],16)&0o170000==0o120000): print(name,oct(int(h[14:22],16)),n,repr(data[:160]) if n<200 else '')
 if name=='TRAILER!!!':break
