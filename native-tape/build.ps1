param([string]$ZigPath='zig')
$ErrorActionPreference='Stop'
if(Get-Process reaper -ErrorAction SilentlyContinue){throw 'Close REAPER before building Console Tape.'}
$root=Split-Path $PSScriptRoot -Parent
$env:ZIG_GLOBAL_CACHE_DIR=Join-Path $root '.cache/zig-global'
$env:ZIG_LOCAL_CACHE_DIR=Join-Path $root '.cache/zig-local'
$sdk=Join-Path $root '.cache/clap-sdk/include'
if(!(Test-Path "$sdk/clap/clap.h")){throw 'Install CLAP 1.2.6 headers in .cache/clap-sdk first.'}
python "$PSScriptRoot/profiles.py"
if($LASTEXITCODE){throw 'Profile extraction failed.'}
$out=Join-Path $root 'dist/ConsoleTape.clap'
New-Item -Path "$root/dist" -ItemType Directory -Force | Out-Null
& $ZigPath c++ -std=c++17 -target x86_64-windows-gnu -O3 -fno-exceptions -fno-rtti -ffp-contract=off -shared -I $sdk "$PSScriptRoot/plugin.cpp" -o $out
if($LASTEXITCODE){throw 'Native Tape build failed.'}
# Avoid relying on PowerShell module auto-loading inside the Actions runner.
$stream=[IO.File]::OpenRead($out)
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
    finally { $sha.Dispose() }
} finally { $stream.Dispose() }
