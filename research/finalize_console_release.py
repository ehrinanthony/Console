from pathlib import Path
import sys, json
root=Path(__file__).resolve().parent.parent
package=root/'Package'
for name in ('build_release.py','install_closed_reaper.ps1'):
 p=root/'research'/name
 s=p.read_text(encoding='utf-8-sig').replace('5.8','6.0').replace("root/'Ehrin Stage Mixer.zip'","root/'Console.zip'").replace('Count -ne 12','Count -ne 16').replace('Backups\\SSL-Circuit-','Backups\\Console-80-').replace('overnight-installation-result.json','console-installation-result.json')
 p.write_text(s,encoding='utf-8')
p=package/'Install Ehrin Stage Mixer.lua'
s=p.read_text(encoding='utf-8-sig').replace(",'Ehrin Stage Mixer',0)",",'Console',0)").replace("'Ehrin Stage Mixer Installation'","'Console Installation'")
p.write_text(s,encoding='utf-8')
intro='''CONSOLE 6.0 — 80 And 4000 Modes

Open with Ctrl+M. With playback stopped, right-click empty mixer space,
hover Mode >, then choose 80 or 4000. The mode is saved with the project.
80 has no decorative header. Ctrl+M closes it; right-click provides zoom/docking.

80 PROCESSING STATUS
The 80 EQ, input gain/trim, Color, HP and 2254 compressor parameters are
stored in transparent DSP Pending effects. They do not process audio yet.
Their sound will be developed separately. Track level, pan, polarity, routing,
sends, solo, mute, record arm and the Master loudness meters remain functional.

Switching bypasses only Console-managed outgoing processors and adds/reuses
the destination processors. Values and previous bypass states are preserved.
Unrelated plugins are untouched. Existing 4000 audio processors are unchanged.
Switches cover all tracks, including hidden tracks. Cancellation restores the
previous processors. Repeat Undo if undoing a switch across several tracks.
Reselect the current mode to include newly imported tracks when needed.

80 CONTROLS
Mid and Low inner knobs adjust gain; their outer rings select frequency.
Gain and HP pointers rotate with the entire winged knob. Sub-Master uses a
Level knob; regular channels and Master use aligned faders. The red square
arms recording. Routing opens the existing routing interface.

The legacy installation folder/action filename is retained for shortcut
compatibility. The visible overlay name is Console.

4000 AND SHARED CONTROLS (Previous Documentation)
'''
p=package/'Read Me.txt';old=p.read_text(encoding='utf-8-sig');p.write_text(intro+'\n'+old,encoding='utf-8')
p=package/'Processing Notes.md';old=p.read_text(encoding='utf-8-sig');p.write_text('''# Console 6.0 — Processing Status

Mode 80 is an interface and mode-management release. Its JSFX provide stable
parameter storage and transparent audio pass-through, with no EQ, filtering,
input coloration, gain processing or compression. Gain reduction is zero.
These processors are labeled DSP Pending in REAPER. No claim of Neve circuit
emulation is made. The 4000 processors below are unchanged from version 5.8.

Native REAPER checks cover switching in both directions, parameter/bypass
preservation, duplicate avoidance, duplicated tracks, cancellation and injected
creation-failure rollback, unrelated FX preservation, project serialization,
control bounds at three resolutions, concentric control targets, matching
fader geometry and the native Mode submenu. Testing used isolated projects.

'''+old,encoding='utf-8')
sys.path.insert(0,str(root/'research/libs'))
import numpy as np
from scipy.io import wavfile
results=[]
for row in (root/'tests/console80-audio.tsv').read_text().splitlines():
 name,src,dst=row.split('\t');sr,a=wavfile.read(src);rr,b=wavfile.read(dst)
 def norm(v):
  return v.astype(float)/(2**(v.dtype.itemsize*8-1)) if v.dtype.kind=='i' else v.astype(float)
 a,b=norm(a),norm(b)
 assert sr==rr and b.shape[0]>=a.shape[0] and a.shape[1:]==b.shape[1:]
 tail=b[len(a):];assert not tail.size or float(np.max(np.abs(tail)))<1e-6
 b=b[:len(a)]
 err=float(np.max(np.abs(a-b)));assert err<1e-6,(name,err)
 results.append(dict(processor=name,max_sample_error=err,samples=len(a)))
(root/'tests/console80-audio-results.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
