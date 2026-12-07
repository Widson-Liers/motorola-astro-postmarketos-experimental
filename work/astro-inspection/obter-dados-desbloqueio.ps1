$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$adbPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\adb.exe'
$fastbootPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\fastboot.exe'
$outputPath = Join-Path $projectRoot 'outputs\dados-desbloqueio-motorola.txt'
$product = ((& $adbPath -d shell getprop ro.product.device) -join '').Trim()
$sku = ((& $adbPath -d shell getprop ro.boot.hardware.sku) -join '').Trim()
if ($product -ne 'astro' -or $sku -ne 'XT2073-2') { throw 'Aparelho diferente do esperado.' }
$deviceId = ((& $adbPath -d get-serialno) -join '').Trim()
if (-not $deviceId -or $deviceId -eq 'unknown') { throw 'Identificação USB indisponível.' }
$existing = @(& $fastbootPath devices | Where-Object { $_ -match '\sfastboot$' })
if ($existing.Count -gt 0) { throw 'Já existe outro dispositivo em Fastboot; consulta interrompida.' }
Write-Output 'Reiniciando temporariamente para consultar os dados de elegibilidade.'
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
if (-not $found) { throw 'Fastboot indisponível. Selecione Start no telefone para voltar ao Android.' }
try {
    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $rawData = & $fastbootPath -s $deviceId oem get_unlock_data 2>&1
    $code = $LASTEXITCODE
    $ErrorActionPreference = $previousPreference
    if ($code -ne 0) { throw 'O bootloader não forneceu os dados de elegibilidade.' }
    $parts = @($rawData | ForEach-Object {
        $line = $_.ToString() -replace '^\s*\(bootloader\)\s*', ''
        $line = $line.Trim()
        if ($line -match '^[0-9A-Fa-f#]+$') { $line }
    })
    $unlockData = ($parts -join '')
    if ($unlockData.Length -lt 80 -or $unlockData -notmatch '#') {
        throw 'Formato de dados inesperado; nenhum código será enviado ou usado.'
    }
    [System.IO.File]::WriteAllText($outputPath, $unlockData, (New-Object System.Text.UTF8Encoding($false)))
    $structure = @{ part_lengths = @($parts | ForEach-Object { $_.Length }); total_length = $unlockData.Length; separators = ([regex]::Matches($unlockData, '#')).Count }
    $structure | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'unlock-data-structure.json')
    Write-Output 'Dados salvos localmente para a consulta no portal oficial. Nenhum desbloqueio foi solicitado.'
} finally {
    $rawData = $null
    $unlockData = $null
    Write-Output 'Voltando ao Android.'
    & $fastbootPath -s $deviceId reboot
}
for ($attempt = 0; $attempt -lt 60; $attempt++) {
    try { $state = & $adbPath -d get-state 2>$null } catch { $state = $null }
    if ($state -eq 'device') {
        $completed = (& $adbPath -d shell getprop sys.boot_completed) -join ''
        if ($completed.Trim() -eq '1') { Write-Output 'Android iniciado novamente.'; exit 0 }
    }
    Start-Sleep -Seconds 1
}
Write-Output 'O retorno ao Android foi solicitado; confira a tela do aparelho.'
