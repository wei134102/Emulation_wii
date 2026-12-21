$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).ProviderPath
$sd=(Resolve-Path -LiteralPath (Join-Path $repo 'SD READY')).ProviderPath
$apps=(Resolve-Path -LiteralPath (Join-Path $sd 'apps')).ProviderPath
$staged=(Resolve-Path -LiteralPath (Join-Path $repo 'build/sd-layout/stage/emulation_wii')).ProviderPath
if($sd -ine (Join-Path $repo 'SD READY') -or $apps -ine (Join-Path $sd 'apps') -or
   $staged -ine (Join-Path $repo 'build\sd-layout\stage\emulation_wii')) { throw 'Unexpected deployment path' }
foreach($d in $sd,$apps,$staged) {
   if((Get-Item -LiteralPath $d).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link: $d" }
}
if(!(Test-Path -LiteralPath (Join-Path $staged 'frontend.dol') -PathType Leaf)) { throw 'Missing staged frontend' }
$names=@('emulation_wii','emulation_wii_channel_test','emulation_wii_pgm_test',
   'fceugx','snes9xgx','vbagx','ew_fbneo_pgm_multi_batch','ew_fbneo_psikyo','ew_mame2003plus_m92',
   'ew_fbneo_pgm_ddp2','ew_fbneo_pgm_killbld','ew_fbneo_pgm_kov_batch','ew_fbneo_pgm_kovplus','ew_fbneo_pgm_orlegend')
$from=@{}
foreach($name in $names) {
    $p=(Resolve-Path -LiteralPath (Join-Path $apps $name)).ProviderPath
    if($p -ine (Join-Path $apps $name) -or (Get-Item -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Unexpected source path: $p"
    }
    $from[$name]=$p
}
$backup=Join-Path $repo ('SD READY.rollback-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $backup | Out-Null
$moved=[Collections.Generic.List[string]]::new()
try {
    foreach($name in $names) {
        Move-Item -LiteralPath $from[$name] -Destination (Join-Path $backup $name)
        $moved.Add($name)
    }
    Copy-Item -LiteralPath $staged -Destination (Join-Path $apps 'emulation_wii') -Recurse
} catch {
    # Preserve any partial new copy instead of deleting it, then restore originals.
    $new=Join-Path $apps 'emulation_wii'
    if($moved.Contains('emulation_wii') -and (Test-Path -LiteralPath $new)) {
        if((Resolve-Path -LiteralPath $new).ProviderPath -ine $new -or ((Get-Item -LiteralPath $new).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw }
        Move-Item -LiteralPath $new -Destination (Join-Path $backup 'partial-new')
    }
    foreach($name in $moved) {
        $saved=Join-Path $backup $name
        if((Resolve-Path -LiteralPath $saved).ProviderPath -ine $saved -or ((Get-Item -LiteralPath $saved).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw }
        Move-Item -LiteralPath $saved -Destination $from[$name]
    }
    throw
}
Write-Output "Rollback originals: $backup"

