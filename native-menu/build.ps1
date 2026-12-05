param([string]$ZigPath = "zig")
$ErrorActionPreference = "Stop"
if (Get-Process reaper -ErrorAction SilentlyContinue) {
    throw "Close REAPER before rebuilding the Console extension."
}
$root = Split-Path $PSScriptRoot -Parent
$env:ZIG_GLOBAL_CACHE_DIR = Join-Path $root ".cache/zig-global"
$env:ZIG_LOCAL_CACHE_DIR = Join-Path $root ".cache/zig-local"
$source = Join-Path $PSScriptRoot "console_menu.c"
$output = Join-Path $root "Package/UserPlugins/reaper_console_menu64.dll"
& $ZigPath cc -shared -O2 -target x86_64-windows-gnu $source -o $output -luser32
if ($LASTEXITCODE -ne 0) { throw "Console extension build failed." }
Write-Host "Built $output"
