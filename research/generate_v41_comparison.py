from pathlib import Path
root=Path(__file__).parent;tests=root.parent/'tests'
s=(tests/'render_internal_eq.lua').read_text().replace('for model=-1,2 do','for model=0,2 do').replace('for shift=1,3 do','for shift=0,0 do')
s=s.replace("model==-1 and 'JS: Ehrin/fir_passthrough.jsfx' or (model==2 and 'JS: Ehrin/sub_master_internal.jsfx' or 'JS: Ehrin/console_eq_internal.jsfx')","'JS: Ehrin/legacy_v41_eq.jsfx'")
s=s.replace('R.TrackFX_SetParam(t,fx,model==-1 and 0 or 23,shift+1)','')
s=s.replace('internal-eq-files.tsv','v41-eq-files.tsv').replace('Internal EQ','Old Version EQ')
(tests/'render_v41_eq.lua').write_text(s)
