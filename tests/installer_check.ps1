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
$installer = Join-Path $root 'Package/Install Console.ps1'
# Mock only process discovery in this test scope. Never touch the real resource folder.
$global:ConsoleInstallerTestRunning = $true
function Get-Process {
    [CmdletBinding()] param([string]$Name)
    if ($global:ConsoleInstallerTestRunning -and $Name -eq 'reaper') { [pscustomobject]@{ ProcessName='reaper' } }
}
$blocked = $false
try { & $installer -ResourcePath $fixture } catch {
    if ($_.Exception.Message -match 'Close REAPER') { $blocked=$true } else { throw }
}
if (-not $blocked -or (Test-Path -LiteralPath $fixture)) { throw 'Running-REAPER guard failed.' }
$global:ConsoleInstallerTestRunning = $false
& $installer -ResourcePath $fixture
$manifest = Get-Content -LiteralPath (Join-Path $root 'Package/Release Manifest.json') -Raw | ConvertFrom-Json
foreach ($entry in $manifest.files | Where-Object { $_.path -match '^(Scripts|Effects|ColorThemes|UserPlugins)/' }) {
    if ((Get-ConsoleFileHash -LiteralPath (Join-Path $fixture $entry.path)).Hash -ne $entry.sha256) { throw 'Installed payload mismatch.' }
}
$changed = Join-Path $fixture 'Scripts/Ehrin Stage Mixer/monitor_controls.lua'
Set-Content -LiteralPath $changed -Value 'previous version for backup test'
& $installer -ResourcePath $fixture
$backups = @(Get-ChildItem -LiteralPath (Join-Path $fixture 'Scripts/Ehrin Stage Mixer/Backups') -Directory)
$found = $false
foreach ($backup in $backups) {
    $saved = Join-Path $backup.FullName 'Scripts/Ehrin Stage Mixer/monitor_controls.lua'
    if ((Test-Path -LiteralPath $saved) -and (Get-Content -LiteralPath $saved -Raw) -match 'previous version for backup test') { $found=$true }
}
if (-not $found) { throw 'Upgrade backup was not preserved.' }
Write-Host 'PASS: running-REAPER refusal, fresh installation, all installed hashes, and upgrade backup.'
