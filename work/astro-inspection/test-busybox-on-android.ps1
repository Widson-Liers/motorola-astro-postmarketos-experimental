$ErrorActionPreference='Stop'
$root=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$adb=Join-Path $root 'work/android-platform-tools/platform-tools/adb.exe'
$remoteBinary='/data/local/tmp/busybox-astro-diag-compat'
$remoteScript='/data/local/tmp/astro-diag-compat-init.sh'
$result=[ordered]@{}
try {
    & $adb -d push (Join-Path $PSScriptRoot 'busybox-diagnostic-arm64') $remoteBinary
    if($LASTEXITCODE -ne 0){throw 'Falha na copia temporaria.'}
    & $adb -d push (Join-Path $PSScriptRoot 'astro-minimal-v2-init.sh') $remoteScript
    if($LASTEXITCODE -ne 0){throw 'Falha na copia do script.'}
    & $adb -d shell chmod 700 $remoteBinary
    if($LASTEXITCODE -ne 0){throw 'Falha ao preparar executavel temporario.'}
    $result['kernel']=((& $adb -d shell $remoteBinary uname -r) -join '').Trim()
    $result['binary_ran']=$LASTEXITCODE -eq 0
    & $adb -d shell $remoteBinary sh -n $remoteScript
    $result['script_syntax_valid']=$LASTEXITCODE -eq 0
    $result['shell_output']=((& $adb -d shell $remoteBinary sh -c 'true') -join '').Trim()
    $result['shell_ran']=$LASTEXITCODE -eq 0
} finally {
    & $adb -d shell rm -f $remoteBinary $remoteScript
    $result['temporary_files_removed']=$LASTEXITCODE -eq 0
}
$result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'outputs/investigacao-inicializacao-astro/compatibilidade-android.json') -Encoding UTF8
$result | ConvertTo-Json
