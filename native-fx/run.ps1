param([string]$Script='scan')
$ErrorActionPreference='Stop'
$portable="$env:LOCALAPPDATA\Console-REAPER-Test"
$root=Split-Path $PSScriptRoot -Parent
if(!((Get-Content "$portable\reaper.ini") -contains 'mode=4')){throw 'Expected portable Dummy Audio'}
if(Get-Process reaper -ErrorAction SilentlyContinue|Where-Object Path -eq "$portable\reaper.exe"){throw 'Portable host busy'}
$installed="$env:LOCALAPPDATA/Programs/Common/CLAP/ConsoleFX.clap"
if(!(Test-Path $installed)){$env:CLAP_PATH="$root\dist"}
elseif((Get-FileHash $installed).Hash -ne (Get-FileHash "$root/dist/ConsoleFX.clap").Hash){throw 'Version mismatch'}
$log="$root\.cache\native-fx$Script.log"
$time=Get-Date
$p=Start-Process "$portable\reaper.exe" -ArgumentList @('-newinst','-nosplash',('"' +$PSScriptRoot+'\'+$Script+'.lua"')) -WindowStyle Hidden -PassThru
Write-Host "Test PID $($p.Id)"
if(!$p.WaitForExit(110000)){throw 'Portable test did not finish'}
if((Get-Item $log).LastWriteTime -lt $time){throw 'No new results'}
Get-Content $log
if((Get-Content $log -Tail 1) -ne 'done'){throw 'Test failed'}
