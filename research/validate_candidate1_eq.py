from pathlib import Path
root=Path(__file__).parent
text=(root/'validate_prewarp_circuit.py').read_text().replace('prewarp-circuit-files.tsv','candidate1-eq-files.tsv').replace('prewarp-circuit-validation.json','candidate1-eq-validation.json')
exec(compile(text,str(root/'validate_prewarp_circuit.py'),'exec'),{'__file__':str(root/'validate_prewarp_circuit.py')})
