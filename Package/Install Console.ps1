param([string]$ResourcePath = (Join-Path $env:APPDATA "REAPER"))
function Get-ConsoleFileHash {
    param([string]$LiteralPath, [string]$Algorithm = 'SHA256')
    $stream = [IO.File]::OpenRead($LiteralPath)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [pscustomobject]@{ Hash = ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-', '').ToLowerInvariant() } }
    finally { $sha.Dispose(); $stream.Dispose() }
}
$ErrorActionPreference = "Stop"
if (Get-Process reaper -ErrorAction SilentlyContinue) {
    throw "Close REAPER, then run this installer again. No files were changed."
}
$source = [IO.Path]::GetFullPath($PSScriptRoot)
$target = [IO.Path]::GetFullPath($ResourcePath)
$manifest = Get-Content -LiteralPath (Join-Path $source "Release Manifest.json") -Raw | ConvertFrom-Json
$payload = @($manifest.files | Where-Object { $_.path -match '^(Scripts|Effects|ColorThemes|UserPlugins)/' })
if ($payload.Count -eq 0) { throw "The release manifest has no runtime payload." }
$checked = @()
foreach ($entry in $payload) {
    $from = [IO.Path]::GetFullPath((Join-Path $source $entry.path))
    $to = [IO.Path]::GetFullPath((Join-Path $target $entry.path))
    if (-not $from.StartsWith($source.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or
        -not $to.StartsWith($target.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "Unsafe path in release manifest."
    }
    if (-not (Test-Path -LiteralPath $from -PathType Leaf)) { throw "Missing file: $($entry.path)" }
    if ((Get-ConsoleFileHash -LiteralPath $from -Algorithm SHA256).Hash -ne $entry.sha256) {
        throw "Checksum failed: $($entry.path). Extract the release again."
    }
    $checked += [pscustomobject]@{ Entry=$entry; From=$from; To=$to }
}
if (Get-Process reaper -ErrorAction SilentlyContinue) { throw "REAPER opened during validation. Close it and rerun." }
$stamp = Get-Date -Format "yyyyMMdd-HHmmss-fff"
$backup = Join-Path $target "Scripts/Ehrin Stage Mixer/Backups/Console-$($manifest.version)-$stamp"
$changes = @()
foreach ($item in $checked) {
    $exists = Test-Path -LiteralPath $item.To -PathType Leaf
    if ($exists -and (Get-ConsoleFileHash -LiteralPath $item.To -Algorithm SHA256).Hash -eq $item.Entry.sha256) { continue }
    if ($exists) {
        $saved = Join-Path $backup $item.Entry.path
        New-Item -ItemType Directory -Force -Path (Split-Path $saved -Parent) | Out-Null
        Copy-Item -LiteralPath $item.To -Destination $saved
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $item.To -Parent) | Out-Null
    Copy-Item -LiteralPath $item.From -Destination $item.To -Force
    if ((Get-ConsoleFileHash -LiteralPath $item.To -Algorithm SHA256).Hash -ne $item.Entry.sha256) {
        throw "Installed checksum failed: $($item.Entry.path). Backups: $backup"
    }
    $changes += [pscustomobject]@{ Path=$item.Entry.path; HadPreviousVersion=$exists }
}
if ($changes.Count) {
    New-Item -ItemType Directory -Force -Path $backup | Out-Null
    $changes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $backup 'Installed Files.json') -Encoding UTF8
}
Write-Host "Console $($manifest.version) installed. Updated $($changes.Count) files."
if ($changes.Count) { Write-Host "Backup and install log: $backup" }
Write-Host "Open REAPER's Action List and load Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua."
Write-Host "Your projects, preferences and keyboard shortcuts were not changed."
