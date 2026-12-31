param([string]$PackagePath)
function Get-ConsoleFileHash {
    param([string]$LiteralPath, [string]$Algorithm = 'SHA256')
    $stream = [IO.File]::OpenRead($LiteralPath)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [pscustomobject]@{ Hash = ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-', '').ToLowerInvariant() } }
    finally { $sha.Dispose(); $stream.Dispose() }
}
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$fixture = Join-Path $root ('.cache/installer-test-' + [guid]::NewGuid().ToString('N'))
if (-not $PackagePath) { $PackagePath=Join-Path $root 'Package' }
$installer = Join-Path $PackagePath 'Install Console.ps1'
$clap = Join-Path $fixture 'Test CLAP'

# Mock only process discovery in this test scope. Never touch the real resource folder.
$global:ConsoleInstallerTestRunning = $true
function Get-Process {
    [CmdletBinding()] param([string]$Name)
    if ($global:ConsoleInstallerTestRunning -and $Name -eq 'reaper') { [pscustomobject]@{ ProcessName='reaper' } }
}
$blocked = $false
try { & $installer -ResourcePath $fixture -ClapPath $clap } catch {
    if ($_.Exception.Message -match 'Close REAPER') { $blocked=$true } else { throw }
}
if (-not $blocked -or (Test-Path -LiteralPath $fixture)) { throw 'Running-REAPER guard failed.' }
$global:ConsoleInstallerTestRunning = $false
& $installer -ResourcePath $fixture -ClapPath $clap
$manifest = Get-Content -LiteralPath (Join-Path $PackagePath 'Release Manifest.json') -Raw | ConvertFrom-Json
foreach ($entry in $manifest.files | Where-Object { $_.path -match '^(Scripts|ColorThemes|UserPlugins)/' }) {
    if ((Get-ConsoleFileHash -LiteralPath (Join-Path $fixture $entry.path)).Hash -ne $entry.sha256) { throw 'Installed payload mismatch.' }
}
foreach ($n in 'ConsoleFX.clap','ConsoleTape.clap') {
    if ((Get-ConsoleFileHash (Join-Path $clap $n)).Hash -ne (Get-ConsoleFileHash (Join-Path $PackagePath "CLAP/$n")).Hash) { throw $n }
}
$fx=Join-Path $fixture 'Effects/Ehrin'
if (Test-Path -LiteralPath $fx) { throw 'Fresh install should have no Console JSFX' }
New-Item -ItemType Directory -Path $fx -Force | Out-Null
foreach ($effect in $manifest.legacyJSFX) {
    Copy-Item -LiteralPath (Join-Path $root "Package/Effects/Ehrin/$($effect.name)") -Destination $fx
}
Set-Content -LiteralPath (Join-Path $fx 'Studio.jsfx') -Value 'desc:Studio'
# A damaged package must fail before touching an existing installation.
$bad = Join-Path $fixture 'Broken Package'
New-Item -ItemType Directory -Path (Join-Path $bad 'CLAP') -Force | Out-Null
Copy-Item -LiteralPath $installer -Destination $bad
$badManifest = Get-Content -LiteralPath (Join-Path $PackagePath 'Release Manifest.json') -Raw | ConvertFrom-Json
$badManifest.files=@($badManifest.files | Where-Object { $_.path -eq 'CLAP/ConsoleFX.clap' })
$badManifest | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $bad 'Release Manifest.json') -Encoding UTF8
Set-Content -LiteralPath (Join-Path $bad 'CLAP/ConsoleFX.clap') -Value 'bad'
$failed=$false
try { & (Join-Path $bad 'Install Console.ps1') -ResourcePath $fixture -ClapPath $clap }
catch { if ($_.Exception.Message -match 'Checksum failed') { $failed=$true } else { throw } }
if (!$failed -or @(Get-ChildItem -LiteralPath $fx -Filter '*.jsfx').Count -ne 90) { throw 'Bad package damaged existing JSFX' }
Set-Content -LiteralPath (Join-Path $clap 'ConsoleFX.clap') -Value 'previous CLAP'
$changed = Join-Path $fixture 'Scripts/Ehrin Stage Mixer/monitor_controls.lua'
Set-Content -LiteralPath $changed -Value 'previous version for backup test'
& $installer -ResourcePath $fixture -ClapPath $clap
$backups = @(Get-ChildItem -LiteralPath (Join-Path $fixture 'Scripts/Ehrin Stage Mixer/Backups') -Directory)
$found = $false
foreach ($backup in $backups) {
    $saved = Join-Path $backup.FullName 'Scripts/Ehrin Stage Mixer/monitor_controls.lua'
    if ((Test-Path -LiteralPath $saved) -and (Get-Content -LiteralPath $saved -Raw) -match 'previous version for backup test') { $found=$true }
}
if (-not $found) { throw 'Upgrade backup was not preserved.' }
if (@(Get-ChildItem -LiteralPath $fx -Filter '*.jsfx').Count -ne 1 -or !(Test-Path -LiteralPath (Join-Path $fx 'Studio.jsfx'))) { throw 'Unsafe legacy cleanup' }
if (!(Get-ChildItem -LiteralPath (Join-Path $fixture 'Scripts/Ehrin Stage Mixer/Backups') -Recurse -Filter 'ConsoleFX.clap')) { throw 'CLAP backup missing' }
& $installer -ResourcePath $fixture -ClapPath $clap
Write-Host 'PASS Windows fresh install, upgrade, CLAP verification, repeat install, 89 JSFX removed and independent JSFX preserved.'
