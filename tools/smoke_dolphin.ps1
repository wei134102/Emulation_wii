param(
    [Parameter(Mandatory = $true)]
    [string]$Dolphin,
    [string]$SdFolder,
    [ValidatePattern('^[A-Za-z0-9-]+$')]
    [string]$Output = 'Dolphin-preview'
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$exe = (Resolve-Path -LiteralPath $Dolphin).Path
$dol = (Resolve-Path -LiteralPath (Join-Path $project 'dist\apps\emulation_wii\boot.dol')).Path
$profile = Join-Path $project ('build\dolphin-smoke-' + [guid]::NewGuid().ToString('N'))
$cfg = Join-Path $profile 'Config'
New-Item -ItemType Directory -Path $cfg | Out-Null
@'
[Settings]
DumpXFBTarget = True
'@ | Set-Content -LiteralPath (Join-Path $cfg 'GFX.ini') -Encoding ascii
if ($SdFolder) {
    # Dolphin syncs on shutdown too; only expose a per-run copy.
    $src = (Resolve-Path -LiteralPath $SdFolder).Path
    $sd = Join-Path $profile 'sd-fixture'
    Copy-Item -LiteralPath $src -Destination $sd -Recurse
    $img = Join-Path $profile 'sd.raw'
    @"
[Core]
WiiSDCard = True
WiiSDCardEnableFolderSync = True
[General]
WiiSDCardPath = $img
WiiSDCardSyncFolder = $sd
"@ | Set-Content -LiteralPath (Join-Path $cfg 'Dolphin.ini') -Encoding utf8
}
$p = Start-Process -FilePath $exe -ArgumentList "--batch --user `"$profile`" --exec `"$dol`"" -WindowStyle Hidden -PassThru
try {
    $textures = Join-Path $profile 'Dump\Textures'
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 250
        $p.Refresh()
        if ($p.HasExited) { throw "Dolphin closed before capturing a frame (exit $($p.ExitCode))." }
        if (!(Test-Path -LiteralPath $textures -PathType Container)) { continue }
        $frame = Get-ChildItem -LiteralPath $textures -Filter 'xfb*.png' -File |
            Where-Object Length -gt 5000 | Select-Object -First 1
        if ($frame) {
            $shot = Join-Path $project ("dist\$Output.png")
            Copy-Item -LiteralPath $frame.FullName -Destination $shot -Force
            Write-Output "Dolphin frame: $shot"
            return
        }
    }
    throw 'Dolphin did not produce an XFB image within 30 seconds.'
}
finally {
    $p.Refresh()
    if (!$p.HasExited -and $p.Path -eq $exe) { Stop-Process -Id $p.Id }
}
