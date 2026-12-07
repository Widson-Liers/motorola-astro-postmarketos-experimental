$ErrorActionPreference='Stop'
$adb=Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'work/android-platform-tools/platform-tools/adb.exe'
$result=[ordered]@{}
foreach($prop in @('sys.boot_completed','ro.boot.bootreason','sys.boot.reason','ro.boot.mode','ro.boot.force_normal_boot','ro.boot.boot_devices','ro.boot.dtbo_idx','ro.boot.dtb_idx','ro.boot.verifiedbootstate')) {
    $result[$prop]=((& $adb -d shell getprop $prop) -join '').Trim()
}
foreach($path in @('/proc/cmdline','/sys/firmware/devicetree/base/chosen/bootargs','/proc/device-tree/chosen/bootargs')) {
    $ErrorActionPreference='Continue'
    $raw=(& $adb -d shell cat $path 2>&1 | Out-String).Replace([char]0,' ')
    $readable=$LASTEXITCODE -eq 0
    $ErrorActionPreference='Stop'
    $allowed=@()
    if($readable){
        $allowed=@($raw -split '\s+' | Where-Object {$_ -match '^(skip_initramfs(?:=.*)?|root=.*|rootwait|init=.*|rdinit=.*|androidboot\.(force_normal_boot|mode|bootreason)=.*)$'})
    }
    $result[$path]=@{readable=$readable; relevant_tokens=$allowed}
}
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'android-boot-evidence.json') -Encoding UTF8
$result | ConvertTo-Json -Depth 5
