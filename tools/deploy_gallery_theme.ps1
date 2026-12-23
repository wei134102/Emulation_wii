$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$card='F:'
$serial='06D0DBCE'
function Confirm-Card {
    $d=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$card'"
    if(!$d -or $d.DriveType -ne 2 -or $d.FileSystem -ne 'FAT32' -or
        $d.VolumeSerialNumber -ne $serial -or !(Test-Path -LiteralPath "$card\Emulation-Wii-Arcade-Test.txt")){
        throw 'The verified Wii FAT32 SD card is not present at F:.'
    }
}
function Hash($p) {(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
Confirm-Card
$app="$card\apps\emulation_wii"
$front=Join-Path $app 'frontend.dol'
$built=Join-Path $root 'dist\arcade-unified\apps\emulation_wii\frontend.dol'
$assets=Join-Path $root 'build\gallery-theme\apps\emulation_wii\themes\gallery'
$target=Join-Path $app 'themes\gallery'
$part=Join-Path $app 'frontend.gallery-part'
if(!(Test-Path -LiteralPath $built) -or !(Test-Path -LiteralPath (Join-Path $assets 'base.ewt'))){throw 'Build outputs not found.'}
if(Test-Path -LiteralPath $part){throw 'Stale partial file exists; nothing changed.'}
$protected=@('boot.dol','catalog.tsv','font.ttf','theme.ewt','theme-choice.txt','emulators.cfg','resume.txt',
             'return-candidate.txt','arcade-status.tsv','scan-cache-v2.tsv')
$before=@{}
foreach($f in $protected){$p=Join-Path $app $f; if(Test-Path -LiteralPath $p){$before[$f]=Hash $p}}
$customBefore=@{}
foreach($f in (Get-ChildItem -LiteralPath (Join-Path $app 'themes\custom') -File)){$customBefore[$f.Name]=Hash $f.FullName}
$oldDol=Hash $front
$rollback=Join-Path $root ('build\gallery-deploy-rollback-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $rollback | Out-Null
Copy-Item -LiteralPath $front -Destination (Join-Path $rollback 'frontend.dol')
if((Hash (Join-Path $rollback 'frontend.dol')) -ne $oldDol){throw 'Backup hash mismatch.'}
Confirm-Card
Copy-Item -LiteralPath $built -Destination $part
if((Hash $part) -ne (Hash $built)){Remove-Item -LiteralPath $part; throw 'Staged DOL hash mismatch.'}
New-Item -ItemType Directory -Path $target -Force | Out-Null
$hashes=[ordered]@{}
foreach($src in (Get-ChildItem -LiteralPath $assets -File)){
    $dest=Join-Path $target $src.Name
    Copy-Item -LiteralPath $src.FullName -Destination $dest -Force
    $hashes[$src.Name]=Hash $src.FullName
    if((Hash $dest) -ne $hashes[$src.Name]){throw "Theme verification failed: $dest"}
}
Confirm-Card
Remove-Item -LiteralPath $front
Rename-Item -LiteralPath $part -NewName 'frontend.dol'
if((Hash $front) -ne (Hash $built)){throw 'Final DOL verification failed.'}
foreach($f in $before.Keys){if((Hash (Join-Path $app $f)) -ne $before[$f]){throw "Unexpected change: $f"}}
foreach($n in $customBefore.Keys){if((Hash (Join-Path $app "themes\custom\$n")) -ne $customBefore[$n]){throw "Custom theme changed: $n"}}
$r=[ordered]@{old_dol=$oldDol; new_dol=(Hash $front); rollback=$rollback; protected_unchanged=$before.Count; gallery_files=$hashes.Count}
$r | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath (Join-Path $rollback 'deployment.json')
$r | ConvertTo-Json
