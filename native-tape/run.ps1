param([string]$Script='scan')
$ErrorActionPreference='Stop'
$portable="$env:LOCALAPPDATA\Console-REAPER-Test"
$root=Split-Path $PSScriptRoot -Parent
if(!((Get-Content "$portable\reaper.ini") -contains 'mode=4')){throw 'Expected portable Dummy Audio'}
if(!(Test-Path "$env:LOCALAPPDATA/Programs/Common/CLAP/ConsoleTape.clap")){$env:CLAP_PATH="$root\dist"}
$p=Start-Process "$portable\reaper.exe" -ArgumentList @('-newinst','-nosplash',('"' +$PSScriptRoot+'\'+$Script+'.lua"')) -WindowStyle Hidden -PassThru
Write-Host "Test PID $($p.Id)"
if(!$p.WaitForExit(80000)){throw 'Portable test did not finish'}
Get-Content "$root\.cache\native-$Script.log"
