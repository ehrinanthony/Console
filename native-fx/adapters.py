"""Native counterparts of the two JSFX-only gmem protocols."""
import re
def adapt(stem,s):
 if stem=='custom_comp_4000':
  # Publish only the local peak, preserving the one-block link convention.
  s,n=re.subn(r'ssl_tx=slider15\*4;.*?ssl_last=ssl_seq;\);',
    'ssl_peer=exchange(slider15,ssl_block_peak);',s,flags=re.S)
  assert n==1
 if stem=='custom_eq_901_II':
  # The strip reads an extra 73 hidden CLAP outputs, never project controls.
  s,n=re.subn(r'function claimPage\(\).*?claimPage\(\);','',s,flags=re.S)
  assert n==1
  s,n=re.subn(r'gmem\[page\]!=spectrumID.*?@sample','''slider41=16777215;
   slider35 ? (
    nextFrame-=samplesblock;
    nextFrame<=0 ? (analyze(32768,72,40960);nextFrame=.033*srate;);
   );
   @sample''',s,flags=re.S)
  assert n==1
 return s
