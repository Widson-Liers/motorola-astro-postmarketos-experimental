$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$adbPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\adb.exe'
$fastbootPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\fastboot.exe'
$keyPath = Join-Path $PSScriptRoot 'motorola-unlock-key.txt'
$unlockKey = [System.IO.File]::ReadAllText($keyPath).Trim()
if ($unlockKey -notmatch '^[A-Za-z0-9]{20}$') { throw 'Formato inesperado da chave.' }
$product = ((& $adbPath -d shell getprop ro.product.device) -join '').Trim()
$sku = ((& $adbPath -d shell getprop ro.boot.hardware.sku) -join '').Trim()
$allowed = ((& $adbPath -d shell getprop sys.oem_unlock_allowed) -join '').Trim()
$locked = ((& $adbPath -d shell getprop ro.boot.flash.locked) -join '').Trim()
if ($product -ne 'astro' -or $sku -ne 'XT2073-2') { throw 'Identidade do aparelho diferente da autorizada.' }
if ($allowed -ne '1') { throw 'Desbloqueio OEM não está habilitado.' }
if ($locked -ne '1') { throw 'Estado inicial inesperado; desbloqueio não será repetido.' }
$deviceId = ((& $adbPath -d get-serialno) -join '').Trim()
if (-not $deviceId -or $deviceId -eq 'unknown') { throw 'Identificação USB indisponível.' }
if (@(& $fastbootPath devices | Where-Object { $_ -match '\sfastboot$' }).Count -gt 0) {
    throw 'Já existe um dispositivo Fastboot; operação interrompida.'
}
Write-Output 'Iniciando o desbloqueio e apagamento expressamente autorizados para o XT2073-2.'
& $adbPath -d reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'Falha ao solicitar reinicialização.' }
$found = $false
for ($attempt = 0; $attempt -lt 45; $attempt++) {
    $devices = @(& $fastbootPath devices | Where-Object { $_ -match '\sfastboot$' })
    if ($devices.Count -eq 1 -and ($devices[0] -split '\s+')[0] -eq $deviceId) {
        $found = $true
        break
    }
    Start-Sleep -Seconds 1
}
if (-not $found) { throw 'O mesmo aparelho não apareceu em Fastboot. Nenhum desbloqueio foi enviado.' }

$ErrorActionPreference = 'Continue'
$productLines = & $fastbootPath -s $deviceId getvar product 2>&1
$ErrorActionPreference = 'Stop'
if (($productLines -join "`n") -notmatch '(?m)(?:^|\s)product:\s*astro\s*$') {
    throw 'Produto em Fastboot não confirmado; nenhum desbloqueio foi enviado.'
}

Write-Output 'Enviando a chave oficial. Se o telefone pedir confirmação física, confirme nele.'
$ErrorActionPreference = 'Continue'
$response = & $fastbootPath -s $deviceId oem unlock $unlockKey 2>&1
$unlockExit = $LASTEXITCODE
$ErrorActionPreference = 'Stop'
$safeResponse = @($response | ForEach-Object { $_.ToString().Replace($unlockKey, '[chave omitida]').Replace($deviceId, '[dispositivo]') })
$safeResponse | ForEach-Object { Write-Output $_ }
$result = @{ command_exit_code = $unlockExit; response = $safeResponse; securestate = @(); android_reboot_requested = $false }
$unlockKey = $null

if ($unlockExit -ne 0) {
    $result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'unlock-result.json')
    Write-Output 'O comando não concluiu com sucesso. Nenhuma imagem Linux foi enviada e não haverá repetição automática.'
    exit 1
}

$stillHere = @(& $fastbootPath devices | Where-Object { ($_ -split '\s+')[0] -eq $deviceId })
if ($stillHere.Count -eq 1) {
    $ErrorActionPreference = 'Continue'
    $secureState = & $fastbootPath -s $deviceId getvar securestate 2>&1
    $ErrorActionPreference = 'Stop'
    $result.securestate = @($secureState | ForEach-Object { $_.ToString().Replace($deviceId, '[dispositivo]') })
    $result.securestate | ForEach-Object { Write-Output $_ }
    Write-Output 'Solicitando a inicialização do Android após o desbloqueio.'
    & $fastbootPath -s $deviceId reboot
    $result.android_reboot_requested = ($LASTEXITCODE -eq 0)
}
$result | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'unlock-result.json')
Write-Output 'Operação de desbloqueio encerrada. Nenhuma imagem experimental foi gravada ou iniciada.'
