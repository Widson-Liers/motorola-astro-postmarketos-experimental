param([ValidateSet('v1','v2','v3','stock-control','stock-repack','checkpoint','serial','vibrator','services','gui','panel','kms','native-xfce','twrp','audio-interno')][string]$Variant = 'v1')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$adb = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\adb.exe'
$fastboot = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\fastboot.exe'
$image = Join-Path $projectRoot 'outputs\imagem-diagnostico-astro\astro-linux-diagnostic-ram.img'
$expectedHash = 'D8F02B1761ECAEC492FAFC0620EF5B228490A3F60917AA00AF9881DEDD858038'
if ($Variant -eq 'v2') {
    $image = Join-Path $projectRoot 'outputs\imagem-diagnostico-astro-v2\astro-diagnostic-v2-stock-kernel.img'
    $expectedHash = '8F76EA1AF83E931D9DBD636316410E0FCCFA128B44263A7CB64E8768C166F228'
}
if ($Variant -eq 'v3') {
    $image = Join-Path $projectRoot 'outputs\imagem-diagnostico-astro-v3\astro-diagnostic-v3-merged-dtb.img'
    $expectedHash = '2D29B76EF4DB010342F185D8CA17F671B0B68C70F98B0E1748F37801C10B38EB'
}
if ($Variant -eq 'stock-control') {
    $image = Join-Path $PSScriptRoot 'stock-boot-control.img'
    $expectedHash = '02D4D7D3C0D811A894B5CE79AC9C76069B8C0E265F73287A4B5FA6BB3959276B'
}
if ($Variant -eq 'stock-repack') {
    $image = Join-Path $PSScriptRoot 'stock-repack-control.img'
    $expectedHash = 'D908F2D7F2B12E08E707484D4150A9873332FDB6BBDE73B00E1C98C9F041562D'
}
if ($Variant -eq 'checkpoint') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-checkpoint.img'
    $expectedHash = '8515f26c1d7d0cdc5588f0d33b965f807db5394ca7e9a91d29d6efe8b85f60ff'
}
if ($Variant -eq 'serial') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-checkpoint-serial.img'
    $expectedHash = 'f055ffc62a4727591164711427e2884cfb0104476b1353bfb33cbdcc44a501aa'
}
if ($Variant -eq 'vibrator') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-checkpoint-vibrator.img'
    $expectedHash = 'f36982d1477575f2ca7d5936291fef4deede1bd444bf1bac4f5a3b63d383bdb1'
}
if ($Variant -eq 'services') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-services.img'
    $expectedHash = '1e61b7a67cbbdb3a876b5909239ac7cd8d8b6893cd22e4cafc21ecfe946737bf'
}
if ($Variant -eq 'gui') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-gui.img'
    $expectedHash = '607cd6fc53ed6f31b0dc9f14bb5487203c5478a6fa77fded59a97da63bdfa919'
}
if ($Variant -eq 'panel') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-panel.img'
    $expectedHash = 'e3f54586a3eafce0784c5586905875f7c2ed107bb59c234f43f45f106be28cca'
}
if ($Variant -eq 'kms') {
    $image = Join-Path $projectRoot 'outputs/imagem-checkpoint-astro/astro-kms.img'
    $expectedHash = '87b56e7fc1d3808b7ac406bdbcea159d0fc8de37a79dbbcf10691f7885c3ceec'
}
if ($Variant -eq 'native-xfce') {
    $image = Join-Path $projectRoot 'outputs/postmarketos-xfce-nativo/astro-xfce-ram.img'
    $expectedHash = 'ce67e4597564f456bd83deee27b4ae0d21c675d70ec155a930223619e24ced31'
}
if ($Variant -eq 'twrp') {
    $image = Join-Path $projectRoot 'outputs/twrp-astro/twrp-publicado.img'
    $expectedHash = '6C413BE51D075C21BE4E1B97288B76A7702454405026796F84CD0D4244C46A54'
}
if ($Variant -eq 'audio-interno') {
    $image = Join-Path $projectRoot 'outputs/twrp-astro/astro-audio-kernel-e-modulos.img'
    $expectedHash = '65c910beb1c92f35734d9f23616f77f6cd7f18c98b220fe26324efceb238d6d1'
}
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $image).Hash -ne $expectedHash) { throw 'Checksum inesperado.' }
$product = ((& $adb -d shell getprop ro.product.device) -join '').Trim()
$sku = ((& $adb -d shell getprop ro.boot.hardware.sku) -join '').Trim()
$locked = ((& $adb -d shell getprop ro.boot.flash.locked) -join '').Trim()
$fromRecovery = $Variant -eq 'audio-interno' -and ((& $adb -d get-state) -eq 'recovery') -and ((& $adb -d shell getprop ro.twrp.version) -eq '3.6.1_11-0')
if ($product -ne 'astro' -or $sku -ne 'XT2073-2' -or ($locked -ne '0' -and -not $fromRecovery)) { throw 'Identidade ou desbloqueio não confirmado.' }
$deviceId = ((& $adb -d get-serialno) -join '').Trim()
if (-not $deviceId -or $deviceId -eq 'unknown') { throw 'Identificação USB indisponível.' }
if (@(& $fastboot devices | Where-Object { $_ -match '\sfastboot$' }).Count -gt 0) { throw 'Outro dispositivo Fastboot presente.' }
Write-Output 'Reiniciando para o teste temporário em memória.'
& $adb -d reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'Falha ao reiniciar.' }
$found = $false
for ($attempt=0; $attempt -lt 45; $attempt++) {
    $devices = @(& $fastboot devices | Where-Object { $_ -match '\sfastboot$' })
    if ($devices.Count -eq 1 -and ($devices[0] -split '\s+')[0] -eq $deviceId) { $found=$true; break }
    Start-Sleep -Seconds 1
}
if (-not $found) { throw 'O mesmo telefone não foi reconhecido em Fastboot.' }
$ErrorActionPreference='Continue'
$state = & $fastboot -s $deviceId getvar securestate 2>&1
$ErrorActionPreference='Stop'
if (($state -join "`n") -notmatch 'securestate:\s*flashing_unlocked') { throw 'Bootloader não confirmou flashing_unlocked.' }
Write-Output 'Enviando a imagem somente para RAM e solicitando boot; nenhum flash será executado.'
$ErrorActionPreference='Continue'
$response = & $fastboot -s $deviceId boot $image 2>&1
$bootExit = $LASTEXITCODE
$ErrorActionPreference='Stop'
$safeResponse = @($response | ForEach-Object { $_.ToString().Replace($deviceId,'[dispositivo]') })
$safeResponse | ForEach-Object { Write-Output $_ }
@{ exit_code=$bootExit; response=$safeResponse; mode='fastboot boot, no flash'; variant=$Variant; image_sha256=$expectedHash } |
    ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $PSScriptRoot ('ram-boot-result-' + $Variant + '.json'))
if ($bootExit -ne 0) {
    $present=@(& $fastboot devices | Where-Object { ($_ -split '\s+')[0] -eq $deviceId })
    if ($present.Count -eq 1) { Write-Output 'O boot não foi aceito; voltando ao Android.'; & $fastboot -s $deviceId reboot }
    exit 1
}
Write-Output 'Boot temporário aceito pelo bootloader. A inicialização do Linux ainda precisa ser confirmada.'
