from reaeq_model import *
folder=root/'ReaEQ Investigation';rows=list(csv.DictReader((folder/'preroll.tsv').open(),delimiter='\t'))
g=np.geomspace(20,20000,4000)
a=response_file(rows[0]['file'],g);b=response_file(rows[1]['file'],g)
r=dict(max_magnitude_error_db=float(abs(a-b).max()),difference_at_997_hz_db=float(np.interp(997,g,b-a)),difference_at_10000_hz_db=float(np.interp(10000,g,b-a)),difference_at_20000_hz_db=float(np.interp(20000,g,b-a)))
(folder/'Preroll Results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
