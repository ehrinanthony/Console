"""Re-extract numerical traces from Jack Endino's archived 8-page PDF. No scans distributed."""
import sys,json,pymupdf,numpy as np
from pathlib import Path
doc=pymupdf.open(sys.argv[1])
out={}
for name,obj,channel in [('a820',40,0),('atr102',42,0),('mm1200',18,2),('mm1200_30',18,0)]:
    im=pymupdf.Pixmap(doc,obj)
    a=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width,-1).astype(float)
    mask=(a[:,:,channel]-np.max(np.delete(a[:,:,:3],channel,axis=2),axis=2)>60)
    # x=45,290,641,1099 at 20,100,1000,20000 Hz. 104.5 pixels per 2 dB
    hz=[]; db=[]
    for x in range(45,1100):
        y=np.where(mask[52:,x])[0]+52
        if len(y):
            hz.append(20*1000**((x-45)/1054))
            db.append((278-np.median(y))/52.25)
    assert len(db)>700
    out[name]=[[round(f,3),round(d,3)] for f,d in zip(hz,db)]
    print(name,len(db),hz[0],hz[-1],np.round(np.interp([20,35,50,80,100,140,1000,20000],hz,db),2))
Path('traces.json').write_text(json.dumps(out))
