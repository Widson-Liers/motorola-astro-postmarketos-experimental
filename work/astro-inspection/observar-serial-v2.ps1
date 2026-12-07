param([switch]$Recovery)
$ErrorActionPreference='Stop'
$expected=if($Recovery){'ASTRO_DIAG_R4_USERSPACE_ALIVE'}else{'ASTRO_DIAG_V2_USERSPACE_ALIVE'}
$resultName=if($Recovery){'serial-checkpoint-result.json'}else{'serial-v2-result.json'}
$end=(Get-Date).AddSeconds($(if($Recovery){180}else{45}))
$seen=$false
$marker=$false
while ((Get-Date) -lt $end) {
    $devices=@(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match '^USB\\VID_1D6B&PID_0104' })
    if ($devices.Count -gt 0 -and -not $seen) {
        Write-Output 'Dispositivo USB de diagnóstico detectado.'
        $devices | Select-Object Status,Class,FriendlyName | Format-Table -AutoSize
        $seen=$true
    }
    $ports=@($devices | Where-Object { $_.Class -eq 'Ports' -and $_.FriendlyName -match '\(COM\d+\)' })
    if ($ports.Count -eq 1) {
        $portName=[regex]::Match($ports[0].FriendlyName,'COM\d+').Value
        $serial=New-Object System.IO.Ports.SerialPort($portName,115200)
        $serial.DtrEnable=$true
        $serial.RtsEnable=$true
        $serial.ReadTimeout=500
        try {
            $serial.Open()
            Start-Sleep -Milliseconds 3500
            $text=$serial.ReadExisting()
            if ($text.Contains($expected)) {
                Write-Output 'Marcador recebido: o sistema mínimo Linux iniciou.'
                $marker=$true
                break
            }
        } catch { Write-Output 'Porta serial detectada; leitura ainda indisponível.' }
        finally { if ($serial.IsOpen) { $serial.Close() }; $serial.Dispose() }
    }
    Start-Sleep -Seconds 3
}
@{ diagnostic_usb_detected=$seen; userspace_marker_confirmed=$marker } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot $resultName)
if (-not $seen) { Write-Output 'Nenhum dispositivo USB do diagnóstico apareceu durante a observação.' }
