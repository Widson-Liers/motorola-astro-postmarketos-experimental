$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$adbPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\adb.exe'
$fastbootPath = Join-Path $projectRoot 'work\android-platform-tools\platform-tools\fastboot.exe'

# Só executar depois da aprovação específica para a reinicialização temporária.
# Este arquivo não contém comandos de flash, apagamento, desbloqueio ou troca de slot.
$product = ((& $adbPath -d shell getprop ro.product.device) -join '').Trim()
$sku = ((& $adbPath -d shell getprop ro.boot.hardware.sku) -join '').Trim()
if ($product -ne 'astro' -or $sku -ne 'XT2073-2') {
    throw 'O aparelho conectado não corresponde ao astro XT2073-2 esperado.'
}
$deviceId = ((& $adbPath -d get-serialno) -join '').Trim()
if (-not $deviceId -or $deviceId -eq 'unknown') { throw 'Identificação USB indisponível.' }
$existing = @(& $fastbootPath devices | Where-Object { $_ -match '\sfastboot$' })
if ($existing.Count -gt 0) { throw 'Já existe um dispositivo em Fastboot; nenhuma reinicialização foi solicitada.' }

Write-Output 'Reiniciando o Motorola temporariamente em modo bootloader.'
& $adbPath -d reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'A solicitação de reinicialização falhou.' }

$found = $false
for ($attempt = 0; $attempt -lt 45; $attempt++) {
    $devices = @(& $fastbootPath devices | Where-Object { $_ -match '\sfastboot$' })
    if ($devices.Count -eq 1 -and ($devices[0] -split '\s+')[0] -eq $deviceId) {
        $found = $true
        break
    }
    Start-Sleep -Seconds 1
}
if (-not $found) {
    throw 'Fastboot não reconheceu o mesmo aparelho. Selecione Start no telefone para voltar ao Android; nenhum comando de gravação foi enviado.'
}

try {
    $variables = @('product','version-bootloader','current-slot','unlocked','secure',
        'max-download-size','is-userspace','has-slot:boot','has-slot:dtbo','has-slot:recovery',
        'partition-size:boot_a','partition-size:boot_b','partition-size:dtbo_a',
        'partition-size:dtbo_b','partition-size:recovery_a','partition-size:recovery_b',
        'partition-size:vbmeta_a','partition-size:vbmeta_b')
    foreach ($variable in $variables) {
        $previousPreference = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        $lines = & $fastbootPath -s $deviceId getvar $variable 2>&1
        $ErrorActionPreference = $previousPreference
        foreach ($line in $lines) { Write-Output ($line.ToString().Replace($deviceId, '[dispositivo]')) }
    }
} finally {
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
Write-Output 'A reinicialização para Android foi solicitada; confira a tela do telefone.'
