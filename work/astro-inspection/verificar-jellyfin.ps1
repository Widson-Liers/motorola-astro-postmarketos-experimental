param([string]$Base="http://127.0.0.1:18096")
$ErrorActionPreference="Stop"
$pw=([IO.File]::ReadAllLines((Join-Path $env:LOCALAPPDATA 'Jellyfin-Motorola/acesso.txt'))[1]).Substring(7)
$client=@{Authorization='MediaBrowser Client="Teste Motorola", Device="PC", DeviceId="astro-sd-test", Version="1"'}
$auth=Invoke-RestMethod "$Base/Users/AuthenticateByName" -Method Post -Headers $client -ContentType 'application/json' -Body (@{Username='liers';Pw=$pw}|ConvertTo-Json)
$h=@{'X-Emby-Token'=$auth.AccessToken}
try {
    $folders=Invoke-RestMethod "$Base/Library/VirtualFolders" -Headers $h
    foreach($folder in $folders){Write-Output ("Biblioteca "+$folder.Name+" "+($folder.Locations -join ","))}
    $items=Invoke-RestMethod "$Base/Items?Recursive=true&Fields=Path,MediaStreams&UserId=$($auth.User.Id)" -Headers $h
    $item=$items.Items | Where-Object Path -eq '/media/microSD/Teste-Motorola.mp4' | Select-Object -First 1
    if(!$item){throw 'Clipe ainda ausente da biblioteca'}
    $file=Join-Path $env:TEMP ("jellyfin-motorola-"+[guid]::NewGuid()+".mp4")
    try {
        Invoke-WebRequest "$Base/Videos/$($item.Id)/stream.mp4?static=true" -Headers $h -OutFile $file
        if((Get-FileHash $file).Hash -ne '562967a0779dcb78ae342c347442d7c7d009a46e6a36570b47d7a7fc1df3f6a4'){throw 'Video recebido divergente'}
        & ffmpeg -v error -i $file -map 0:v:0 -map 0:a:0 -f null -
        if($LASTEXITCODE){throw 'Falha na decodificacao'}
        Write-Output ("Clipe recebido do Jellyfin e decodificado com audio e video: "+$item.Name)
    } finally {if(Test-Path $file){Remove-Item -LiteralPath $file}}
} finally {Invoke-RestMethod "$Base/Sessions/Logout" -Headers $h -Method Post | Out-Null}
