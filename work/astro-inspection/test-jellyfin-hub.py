"""Configure only the fresh RAM instance and validate a direct stream over Ethernet."""
import hashlib
import json
from pathlib import Path
import secrets
import time
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/instalacao-astro/testes/fb386a45324d48d2bc198dfd9dc64ff5'
BASE='http://192.0.2.1:8096'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
authorization='MediaBrowser Client="Astro Test", Device="PC", DeviceId="astro-hub-validation", Version="1.0"'
token=None


def api(path,method='GET',body=None,binary=False):
    headers={'Authorization':authorization}
    if token:headers['X-Emby-Token']=token
    data=None
    if body is not None:
        data=json.dumps(body).encode()
        headers['Content-Type']='application/json'
    request=urllib.request.Request(BASE+path,data=data,headers=headers,method=method)
    with opener.open(request,timeout=20) as response:
        raw=response.read()
        return raw if binary else (json.loads(raw) if raw else None)


deadline=time.monotonic()+90
while True:
    try:
        info=api('/System/Info/Public')
        break
    except OSError:
        if time.monotonic()>deadline:raise
        time.sleep(2)
assert info['Version'].startswith('10.11.6'),info['Version']
credentials=OUT/'jellyfin-credentials.private.json'
if credentials.exists():
    account=json.loads(credentials.read_text())
else:
    account={'Username':'astro-teste','Password':secrets.token_urlsafe(18)}
if not info.get('StartupWizardCompleted'):
    api('/Startup/Configuration','POST',{'ServerName':'Motorola Astro — Teste Hub','UICulture':'pt-BR','MetadataCountryCode':'BR','PreferredMetadataLanguage':'pt'})
    api('/Startup/User')
    api('/Startup/User','POST',{'Name':account['Username'],'Password':account['Password']})
    api('/Startup/RemoteAccess','POST',{'EnableRemoteAccess':False,'EnableAutomaticPortMapping':False})
    api('/Startup/Complete','POST')
auth=api('/Users/AuthenticateByName','POST',{'Username':account['Username'],'Pw':account['Password']})
token=auth['AccessToken']
account.update({'Token':token,'UserId':auth['User']['Id'],'Server':BASE})
credentials.write_text(json.dumps(account,indent=2)+'\n')
credentials.chmod(0o600)
(OUT/'.gitignore').write_text('jellyfin-credentials.private.json\njellyfin-player.private.html\n')
folders=api('/Library/VirtualFolders')
if not any(folder['Name']=='Teste Hub' for folder in folders):
    query=urllib.parse.urlencode({'name':'Teste Hub','collectionType':'movies','refreshLibrary':'true'})
    api('/Library/VirtualFolders?'+query,'POST',{'LibraryOptions':{
        'PathInfos':[{'Path':'/media/Hub-sda1/Jellyfin-Teste'}],
        'EnableRealtimeMonitor':False,'SaveLocalMetadata':False,
        'TypeOptions':[{'Type':'Movie','MetadataFetchers':[],'ImageFetchers':[]}]}})
deadline=time.monotonic()+90
while True:
    items=api('/Items?'+urllib.parse.urlencode({'userId':account['UserId'],'recursive':'true','includeItemTypes':'Movie,Video','fields':'Path,MediaSources'}))['Items']
    match=next((item for item in items if item.get('Path','').endswith('/Teste-Motorola.mp4')),None)
    if match:break
    if time.monotonic()>deadline:raise RuntimeError('Test video not indexed')
    time.sleep(2)
media=api('/Videos/'+match['Id']+'/stream.mp4?Static=true',binary=True)
video=OUT/'jellyfin-received.mp4'
video.write_bytes(media)
url=BASE+'/Videos/'+match['Id']+'/stream.mp4?'+urllib.parse.urlencode({'Static':'true','api_key':token})
player=OUT/'jellyfin-player.private.html'
player.write_text('<!doctype html><meta charset="utf-8"><title>Teste Jellyfin no Motorola</title><body style="background:#181818;color:white;font:20px sans-serif"><h1>Teste Jellyfin pelo hub Ethernet</h1><video controls autoplay style="width:min(95vw,960px)" src="'+url+'"></video><p>Vídeo servido pelo Motorola a partir do armazenamento USB.</p>')
report={'server':BASE,'version':info['Version'],'health':api('/System/Info/Public')['StartupWizardCompleted'],
        'media_path':match['Path'],'item_id':match['Id'],'stream_bytes':len(media),
        'stream_sha256':hashlib.sha256(media).hexdigest(),'mode':'direct original file; no transcoding requested',
        'physical_playback_confirmed':False}
(OUT/'jellyfin-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
