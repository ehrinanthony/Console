param([string]$ZigPath='zig',[switch]$DspOnly,[switch]$LinkOnly)
$ErrorActionPreference='Stop'
if(Get-Process reaper -ErrorAction SilentlyContinue){throw 'Close REAPER before building Console FX.'}
$root=Split-Path $PSScriptRoot -Parent
$env:ZIG_GLOBAL_CACHE_DIR="$root/.cache/zig-global"
$env:ZIG_LOCAL_CACHE_DIR="$root/.cache/zig-local"
$gen="$root/.cache/fxgen"
$opts=@('c++','-target','x86_64-windows-gnu','-std=c++17','-O3','-fno-exceptions','-fno-rtti','-fno-math-errno','-ffp-contract=off','-Wno-unused-value','-Wno-parentheses-equality','-I',"$root/.cache/clap-sdk/include",'-I',$gen)
if(!$LinkOnly){
python -X utf8 "$PSScriptRoot/meta.py"
if($LASTEXITCODE){throw 'Generator failed'}
& $ZigPath @opts -c "$PSScriptRoot/effects.cpp" -o "$gen/effects.o"
if($LASTEXITCODE){throw 'DSP compile failed'}
}
if($DspOnly){return}
New-Item -ItemType Directory -Path "$root/dist" -Force|Out-Null
$wdl="$root/.cache/fxwdl/WDL"
if(!(Test-Path "$gen/wdl.a")){& "$PSScriptRoot/build-wdl.ps1" -ZigPath $ZigPath}
python -X utf8 "$PSScriptRoot/panels.py"
if($LASTEXITCODE){throw "Editor generation failed"}
python -X utf8 "$root/native-platform/resources.py" windows
if($LASTEXITCODE){throw 'Resource generation failed'}
& $ZigPath @opts -I "$root/native-platform" -I "$root/.cache/stb" -shared -DNDEBUG -DWDL_FFT_REALSIZE=8 -I $wdl -I "$wdl/eel2" -Wno-multichar -Wno-deprecated-declarations "$PSScriptRoot/plugin.cpp" "$PSScriptRoot/editor.cpp" "$gen/effects.o" "$root/native-platform/win32.cpp" "$gen/resources-windows.s" "$gen/wdl.a" "$wdl/eel2/asm-nseel-x64.obj" -lgdi32 -luser32 -lshell32 -lcomdlg32 -lwinmm -o "$root/dist/ConsoleFX.clap"
if($LASTEXITCODE){throw 'CLAP build failed'}
# Avoid relying on PowerShell module auto-loading inside the Actions runner.
$stream=[IO.File]::OpenRead("$root/dist/ConsoleFX.clap")
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
    finally { $sha.Dispose() }
} finally { $stream.Dispose() }
