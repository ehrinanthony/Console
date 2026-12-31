param([string]$ZigPath='zig')
$ErrorActionPreference='Stop'
if(Get-Process reaper -ErrorAction SilentlyContinue){throw 'Close REAPER before building.'}
$root=Split-Path $PSScriptRoot -Parent
$env:ZIG_GLOBAL_CACHE_DIR="$root/.cache/zig-global"
$env:ZIG_LOCAL_CACHE_DIR="$root/.cache/zig-local"
$w="$root/.cache/fxwdl/WDL"
$gen="$root/.cache/fxgen"
$c=@('fft.c','win32_utf8.c')
foreach($i in @('caltab','compiler','eval','lextab','ram','yylex','cfunc')){$c+="eel2/nseel-$i.c"}
foreach($i in @('adler32','crc32','deflate','inffast','inflate','inftrees','trees','zutil','compress','uncompr')){$c+="zlib/$i.c"}
$c+=Get-ChildItem "$w/libpng" -Filter '*.c' | Where-Object Name -ne 'pngtest.c'|ForEach-Object {"libpng/$($_.Name)"}
foreach($i in @('lice','lice_arc','lice_line','lice_text','lice_textnew','lice_image','lice_png')){$c+="lice/$i.cpp"}
$src=$c|ForEach-Object {"$w/$_"}
& $ZigPath build-lib -target x86_64-windows-gnu -O ReleaseFast -lc++ -lc -I "$w/zlib" -I "$w/eel2" -DNDEBUG -DWDL_FFT_REALSIZE=8 -cflags -Wno-multichar -Wno-deprecated-declarations -fno-exceptions -fno-rtti -- @src "-femit-bin=$gen/wdl.a"
if($LASTEXITCODE){throw 'WDL compile failed'}


