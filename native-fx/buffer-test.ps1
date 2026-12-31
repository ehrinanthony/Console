param([int]$Frames=512)
$ErrorActionPreference='Stop'
$portable="$env:LOCALAPPDATA\Console-REAPER-Test"
if(Get-Process reaper -ErrorAction SilentlyContinue | Where-Object Path -eq "$portable\reaper.exe"){throw 'Portable test host already open'}
$ini=Join-Path $portable 'reaper.ini'
$original=[IO.File]::ReadAllBytes($ini)
$encoding=[Text.Encoding]::Latin1
$body=$encoding.GetString($original)
if($body -notmatch '(?m)^mode=4\r?$' -or $body -notmatch '(?m)^dummy_blocksize=\d+'){throw 'Expected Dummy Audio configuration'}
try{
 [IO.File]::WriteAllBytes($ini,$encoding.GetBytes(($body -replace '(?m)^dummy_blocksize=\d+', "dummy_blocksize=$Frames")))
 & "$PSScriptRoot/run.ps1" -Script stress
}finally{
 [IO.File]::WriteAllBytes($ini,$original)
}
