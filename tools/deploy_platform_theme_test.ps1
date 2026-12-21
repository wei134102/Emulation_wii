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
Confirm-Card
$app="$card\apps\emulation_wii"
$front=Join-Path $app 'frontend.dol'
$built=Join-Path $root 'dist\arcade-unified-theme-test\apps\emulation_wii\frontend.dol'
$asset=Join-Path $root 'build\roadmap-theme-a23\apps\emulation_wii\themes\custom'
$target=Join-Path $app 'themes\custom'
$backup=Join-Path $app 'frontend.pre-theme-test.dol'
$part=Join-Path $app 'frontend.theme-test-part'
function Hash($p) {(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
$known='EC907EB5A5F572A29A181241AAA530D54B2FE9AF829318903AF9F3C0E05FC178'
if((Hash $front) -ne $known){throw 'Unexpected installed frontend; refusing to overwrite.'}
if((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $backup) -or (Test-Path -LiteralPath $part)){
    throw 'Theme or backup path already exists. Nothing overwritten.'
}
if(!(Test-Path -LiteralPath (Join-Path $asset 'base.ewt'))){throw 'Bundle not found.'}
$protected=@('boot.dol','catalog.tsv','font.ttf','theme.ewt','theme-choice.txt',
             'cores\fbneo_pgm\boot.dol','cores\fbneo_psikyo\boot.dol','cores\mame_m92\boot.dol')
$before=@{}
foreach($file in $protected){
    $path=Join-Path $app $file
    if(Test-Path -LiteralPath $path){$before[$file]=Hash $path}
}
$rollback=Join-Path $root ('build\roadmap-theme-a23\rollback-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $rollback | Out-Null
Copy-Item -LiteralPath $front -Destination (Join-Path $rollback 'frontend.dol')
if((Hash (Join-Path $rollback 'frontend.dol')) -ne $known){throw 'Local backup hash mismatch.'}
Confirm-Card
Copy-Item -LiteralPath $built -Destination $part
if((Hash $part) -ne (Hash $built)){throw 'Staged DOL hash mismatch.'}
New-Item -ItemType Directory -Path $target -Force | Out-Null
$hashes=@{}
foreach($src in (Get-ChildItem -LiteralPath $asset -File)){
    $dest=Join-Path $target $src.Name
    Copy-Item -LiteralPath $src.FullName -Destination $dest
    $hashes[$src.Name]=Hash $src.FullName
    if((Hash $dest) -ne $hashes[$src.Name]){throw "Theme verification failed: $dest"}
}
Confirm-Card
Rename-Item -LiteralPath $front -NewName 'frontend.pre-theme-test.dol'
try {
    Rename-Item -LiteralPath $part -NewName 'frontend.dol'
} catch {
    if(!(Test-Path -LiteralPath $front)){
        Rename-Item -LiteralPath $backup -NewName 'frontend.dol'
    }
    throw
}
if((Hash $front) -ne (Hash $built) -or (Hash $backup) -ne $known){throw 'Final DOL verification failed.'}
foreach($f in $before.Keys){if((Hash (Join-Path $app $f)) -ne $before[$f]){throw "Unexpected change: $f"}}
$r=[ordered]@{firmware='ordinary Wii';serial=$serial; new_dol=(Hash $front);
    old_dol=(Hash $backup); checked_unchanged=$before; theme_assets=$hashes}
$r | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 -LiteralPath (Join-Path $rollback 'deployment.json')
$r | ConvertTo-Json -Depth 4
