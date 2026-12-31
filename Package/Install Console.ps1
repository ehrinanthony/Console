param(
    [string]$ResourcePath = (Join-Path $env:APPDATA 'REAPER'),
    [string]$ClapPath = (Join-Path $env:LOCALAPPDATA 'Programs\Common\CLAP')
)
$ErrorActionPreference = 'Stop'
function Confirm-ConsoleHostClosed {
    if (Get-Process reaper -ErrorAction SilentlyContinue) {
        throw 'Close REAPER before installing Console.'
    }
}
function Get-ConsoleFileHash([string]$LiteralPath) {
    $stream = [IO.File]::OpenRead($LiteralPath)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-', '') }
    finally { $sha.Dispose(); $stream.Dispose() }
}
function Resolve-ConsoleChild([string]$Root, [string]$Relative) {
    if ($Relative -match '(^|/)\.\.?(/|$)|[:\\]|^/') { throw "Unsafe relative path $Relative" }
    $full = [IO.Path]::GetFullPath((Join-Path $Root $Relative))
    if (-not $full.StartsWith($Root.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "Path escapes installation folder $Relative"
    }
    return $full
}
Confirm-ConsoleHostClosed
if (-not [Environment]::Is64BitOperatingSystem) { throw 'Console requires Windows x64.' }
$source = [IO.Path]::GetFullPath($PSScriptRoot)
$target = [IO.Path]::GetFullPath($ResourcePath)
$clap = [IO.Path]::GetFullPath($ClapPath)
if ($target.TrimEnd('\') -eq $source.TrimEnd('\')) { throw 'Extract the package outside the REAPER resource folder.' }
$manifest = Get-Content -LiteralPath (Join-Path $source 'Release Manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$checked = @()
$required = @('CLAP/ConsoleFX.clap','CLAP/ConsoleTape.clap','Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua',
    'Scripts/Ehrin Stage Mixer/native_fx.lua','Scripts/Ehrin Stage Mixer/tape_engine.lua',
    'UserPlugins/reaper_console_menu64.dll','UserPlugins/reaper_js_ReaScriptAPI64.dll')
foreach ($entry in $manifest.files) {
    $name = $entry.path
    if ($name -match '^CLAP/(ConsoleFX|ConsoleTape)\.clap$') {
        $to = Resolve-ConsoleChild $clap $name.Substring(5)
    } elseif ($name -match '^Native Notices/') {
        $to = Resolve-ConsoleChild $target "Scripts/Ehrin Stage Mixer/$name"
    } elseif ($name -match '^(Scripts|ColorThemes|UserPlugins)/') {
        $to = Resolve-ConsoleChild $target $name
    } else { continue }
    $from = Resolve-ConsoleChild $source $name
    if (-not (Test-Path -LiteralPath $from -PathType Leaf)) { throw "Missing file $name" }
    if ((Get-ConsoleFileHash $from) -ne $entry.sha256) { throw "Checksum failed for $name. Extract the release again." }
    $checked += [pscustomobject]@{ Entry=$entry; From=$from; To=$to }
}
foreach ($name in $required) {
    if (@($checked | Where-Object { $_.Entry.path -eq $name }).Count -ne 1) { throw "Incomplete package. Check $name" }
}
# Only the edition's explicit list below Effects/Ehrin is eligible for cleanup.
# Keep unrelated files and refuse redirected folders before changing anything.
$legacy = @()
$effects = Resolve-ConsoleChild $target 'Effects/Ehrin'
foreach ($dir in @((Join-Path $target 'Effects'),$effects)) {
    if ((Test-Path -LiteralPath $dir) -and ((Get-Item -LiteralPath $dir -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Refusing to clean a linked effects directory $dir"
    }
}
if (@($manifest.legacyJSFX).Count -ne 89) { throw 'Invalid Console 7.0 legacy effect list.' }
foreach ($effect in $manifest.legacyJSFX) {
    if ($effect.name -notmatch '^[A-Za-z0-9_.-]+\.jsfx$') { throw 'Invalid legacy effect name.' }
    $path = Resolve-ConsoleChild $effects $effect.name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { continue }
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Linked effect $path" }
    $desc = Get-Content -LiteralPath $path -Encoding UTF8 -TotalCount 1
    if ($desc -ne $effect.description -and $desc -notmatch '^desc:Console([ :]|$)') {
        throw "Unrecognized effect at $path. Move the conflicting file first."
    }
    $legacy += [pscustomobject]@{ Path=$path; Hash=(Get-ConsoleFileHash $path) }
}
Confirm-ConsoleHostClosed
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
$backup = Join-Path $target "Scripts/Ehrin Stage Mixer/Backups/Console-$($manifest.version)-$stamp"
$changes = @()
foreach ($item in $checked) {
    $exists = Test-Path -LiteralPath $item.To -PathType Leaf
    if ($exists -and (Get-ConsoleFileHash $item.To) -eq $item.Entry.sha256) { continue }
    if ($exists) {
        $saved = Resolve-ConsoleChild $backup $item.Entry.path
        New-Item -ItemType Directory -Force -Path (Split-Path $saved -Parent) | Out-Null
        Copy-Item -LiteralPath $item.To -Destination $saved
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $item.To -Parent) | Out-Null
    Copy-Item -LiteralPath $item.From -Destination $item.To -Force
    if ((Get-ConsoleFileHash $item.To) -ne $item.Entry.sha256) { throw "Installed checksum failed for $($item.Entry.path). Backups in $backup" }
    $changes += [pscustomobject]@{ Path=$item.Entry.path; HadPreviousVersion=$exists }
}
if ($changes.Count) {
    New-Item -ItemType Directory -Force -Path $backup | Out-Null
    $changes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $backup 'Installed Files.json') -Encoding UTF8
}
Confirm-ConsoleHostClosed
foreach ($item in $checked) {
    if ((Get-ConsoleFileHash $item.To) -ne $item.Entry.sha256) { throw "Verification failed for $($item.Entry.path)" }
}
foreach ($file in $legacy) {
    if ((Get-ConsoleFileHash $file.Path) -ne $file.Hash) { throw "Effect changed during installation $($file.Path)" }
}
Confirm-ConsoleHostClosed
foreach ($file in $legacy) {
    Remove-Item -LiteralPath $file.Path -Force
}
Write-Host "Installed Console $($manifest.version) for Windows x64. Updated $($changes.Count) files and removed $($legacy.Count) legacy Console JSFX."
Write-Host "Verified ConsoleFX.clap and ConsoleTape.clap in $clap"
if ($changes.Count) { Write-Host "Backup and install log in $backup" }
Write-Host "On first install load Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua from REAPER's Action List."
Write-Host 'Projects, preferences and keyboard shortcuts are unchanged.'
