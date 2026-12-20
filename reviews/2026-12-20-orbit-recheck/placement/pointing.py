"""Independent positions from the cube frames nearest the individual eclipse centers."""
from shared import *
from acquire import info
from pixels import E,QLP,align_times,layout,correct
from wcsmeta import meta
import numpy as np

def frame_indices(tic,img):
    r=info(tic)[0]
    s=img["sector"]
    m=r['meta'][str(s)]
    c=E.read_table(QLP/tic/f's{s:04d}.fits')[2]
    c['TIME']=correct(tic,s,c['TIME'],m['ra'],m['dec'])
    if img['time_source']=='qlp':
        t=c['TIME']
        q=c['QUALITY']
    else:
        t,q=align_times(layout(s,m['cam'],m['ccd']),c)
    idx=np.flatnonzero((q==0)&np.isfinite(t))
    sel=img['event_cycles']
    if len(sel)>5:sel=[sel[i] for i in np.linspace(0,len(sel)-1,5,dtype=int)]
    return [int(idx[np.argmin(np.abs(t[idx]-r['T0']-n*r['P']))]) for n in sel]

def fetch(needed):
    imgs=imgset()
    p=Path('checks.json')
    have=json.loads(p.read_bytes()) if p.exists() else {}
    for t,ss in needed:
        stack=imgs[t]
        img=next(x for x in stack['sectors'] if x['sector']==int(ss))
        idx=frame_indices(t,img)
        k=f"{t}-{ss}"
        if k in have and have[k]['idx']==idx:
            continue
        _,data=meta((img['sector'],img['cam'],img['ccd']),idx)
        if not isinstance(data,list) or not data:raise RuntimeError((k,data))
        print(k,len(data),'of',len(idx),flush=True)
        have[k]=dict(idx=idx,frames=data)
        p.write_text(json.dumps(have,sort_keys=True,allow_nan=False))
    p.write_text(json.dumps({f"{t}-{s}":have[f"{t}-{s}"] for t,s in needed},sort_keys=True,allow_nan=False))

if __name__=='__main__':
    needed=[(r['tic'],r['sector']) for r in rows('sectors.csv')
         if r["reference"]=="wcs" and float(r["shift_arcsec"])>5.25 and float(r["target_reg_offset"])>10.5 and float(r["signal_noise"])>=8]
    fetch(needed)
