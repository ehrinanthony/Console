from fit_reaeq_prototype import *
folder=root/'ReaEQ Investigation'
rows=list(csv.DictReader((folder/'preroll.tsv').open(),delimiter='\t'))
c=json.loads((out/'cases.json').read_text())[9];grid=np.geomspace(20,20000,700)
fit=fit_case(c,48000,response_file(rows[0]['file'],grid),grid)
(folder/'corrected-fit.json').write_text(json.dumps(fit,indent=2))
(folder/'corrected-fit.lua').write_text('return {id=9,name="Black Warmth",sr=48000,chunk='+json.dumps(fit['chunk'])+'}')
print(json.dumps(fit['stages'],indent=2))
