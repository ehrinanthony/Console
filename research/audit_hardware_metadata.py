"""Audit published component metadata against original switched resistors.

Original downloaded metadata is never modified. Corrections are explicit,
schematic-derived, and accompanied by raw-metadata results.
"""
from pathlib import Path
import json
root=Path(__file__).parent
meta=json.loads((root/'hardware-data/metadata/metadata_permutation.json').read_text())
attack={.0001:820.,.0003:2700.,.001:8200.,.003:27000.,.01:82000.,.03:270000.}
release={.1:180000.,.3:270000.,.6:560000.,1.2:1200000.}
rows=[]
for m in meta:
 expected={'R_attack_ohms':attack[m['attack_time_nom_sec']],'R_fast_ohms':91000. if m['release_mode']=='auto' else release[m['release_time_nom_sec']]}
 for field,value in expected.items():
  if m[field]!=value:rows.append(dict(permutation=m['permutation_id'],field=field,published_value=m[field],schematic_value=value,release_label=m['release_time_nom_sec']))
report=dict(source='Original SSL switched resistor values, T82346.71 / 82E27',discrepancies=rows,original_metadata_modified=False)
(root/'hardware-metadata-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
assert rows==[dict(permutation='p059',field='R_fast_ohms',published_value=270000.,schematic_value=560000.,release_label=.6)]
