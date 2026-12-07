import hashlib,json,os,urllib.request,urllib.error
from pathlib import Path
out=Path('/run/astro-record/hub-validation.json')
state=json.loads(Path('/run/astro-record/hub-state.json').read_text())
report={'ethernet':state['ethernet'],'storage':[],'power':state['power']}
request=urllib.request.Request('https://www.google.com/generate_204',headers={'User-Agent':'Mozilla/5.0'})
try:
 with urllib.request.urlopen(request,timeout=8) as response:
  report['internet']={'url':request.full_url,'http_status':response.status,'tls_verified':True,'success':response.status in (200,204)}
except urllib.error.HTTPError as exc:
 report['internet']={'url':request.full_url,'http_status':exc.code,'tls_verified':True,'success':False}
except Exception as exc:report['internet']={'success':False,'error':str(exc)}
for disk in state['disks']:
 if 'mount' not in disk:continue
 mount=Path(disk['mount']); item={'device':disk['device'],'filesystem':disk['filesystem'],'mount':str(mount),'read_only':bool(os.statvfs(mount).f_flag & os.ST_RDONLY),'directory_read':False}
 checked=0
 for folder,dirs,files in os.walk(mount,followlinks=False):
  depth=len(Path(folder).relative_to(mount).parts)
  dirs[:]=[d for d in dirs if not (Path(folder)/d).is_symlink()][:16] if depth<2 else []
  item['directory_read']=True
  for name in files[:32]:
   file=Path(folder)/name
   if file.is_symlink():continue
   try:
    fd=os.open(file,os.O_RDONLY|os.O_NOFOLLOW)
    try:data=os.read(fd,1024*1024)
    finally:os.close(fd)
    item.update({'sample_bytes_read':len(data),'sample_sha256':hashlib.sha256(data).hexdigest()})
    break
   except OSError as exc:item['sample_error']=str(exc)
  if 'sample_sha256' in item:break
  checked+=1
  if checked>=32:break
 report['storage'].append(item)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
