"""Exercise equivalent SOS arithmetic in the actual REAPER renderer."""
from pathlib import Path
import re
root=Path(__file__).parent
tests=root.parent/'tests'
text=(tests/'render_internal_eq.lua').read_text()
text=text.replace('console_eq_internal.jsfx','console_df2t.jsfx').replace('sub_master_internal.jsfx','console_df2t.jsfx')
text=text.replace('internal-eq-files.tsv','df2t-eq-files.tsv').replace('Internal EQ','DF2T EQ')
(tests/'render_df2t_eq.lua').write_text(text)
text=(root/'validate_internal_eq.py').read_text().replace('internal-eq-files.tsv','df2t-eq-files.tsv').replace('internal-eq-validation.json','df2t-eq-validation.json')
(root/'validate_df2t_eq.py').write_text(text)
print('Prepared 18 native EQ comparisons for DF2T')
