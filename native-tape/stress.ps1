param([string]$Script='stress')
$ErrorActionPreference='Stop'
$portable="$env:LOCALAPPDATA\Console-REAPER-Test"
$root=Split-Path $PSScriptRoot -Parent
$probe=Join-Path $portable 'Effects/ConsoleNativeTest'
New-Item -ItemType Directory -Path $probe -Force|Out-Null
foreach($name in @('custom_gain_80.jsfx','custom_eq_7-Band_Parametric_EQ.jsfx','custom_filters_Gate_Exp.jsfx','console_entry.jsfx-inc','console_studio.jsfx-inc','custom_gain_80.png','custom_filters_Gate_Exp.png')){
 Copy-Item -LiteralPath "$root/Package/Effects/Ehrin/$name" -Destination $probe
}
'desc:Native Tape Probe Tone
slider1:0<0,1,1>Stereo
slider2:0<0,40,1>Track
@sample
(play_state&1) && (slider2==1 || slider2>4) ? (
 x+=.01+.002*slider2;spl0=.04*sin(x);spl1=slider1?.04*sin(1.41*x):spl0;
) : (spl0=spl1=0;);' |Set-Content "$probe/tone.jsfx" -Encoding ascii
'desc:Native Tape Clock
options:gmem=NativeTapeTest
@block
play_state&1 ? (
 now=time_precise();
 gmem[0]=count;gmem[1]=samplesblock;gmem[2]=srate;
 gmem[100+count%1000]=(now-last)*srate/samplesblock;last=now;count+=1;
) : count=0;
@sample
spl0=spl1=0;' |Set-Content "$probe/clock.jsfx" -Encoding ascii
'desc:Native Tape Meter
options:gmem=NativeTapeTest
slider1:2<2,3,1>Track
@block
play_state&1 ? (
 count>10 ? (
  peak=max(peak,m);
  m<.000001 ? quiet+=1;
  gmem[slider1*10]=peak;gmem[slider1*10+1]=quiet;gmem[slider1*10+2]=count;
 );
 count+=1;
) : (count=peak=quiet=0;);
m=0;
@sample
m=max(m,max(abs(spl0),abs(spl1)));' |Set-Content "$probe/monitor.jsfx" -Encoding ascii
& "$PSScriptRoot/run.ps1" -Script $Script
