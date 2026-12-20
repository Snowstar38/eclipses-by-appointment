"""Event-frame projections for displaced WCS-only images plus a wider field around TIC 320524760."""
from fit import diff,read_rows,write,W,pos,projection
import numpy as np
import json

fields=read_rows("field-members.csv")
check=json.load(open("checks.json"))
out=[]
for k,c in check.items():
    t,s=k.split("-")
    img=next(x for x in diff(t) if x['sector']==int(s))
    a=[x for x in fields if x["tic"]==t]
    key=f"{s}-{img['cam']}-{img['ccd']}"
    raw=pos(img,a)[0]
    old=W[key]
    for i,w in c["frames"]:
        W[key]=w
        projection.cache_clear()
        xy=pos(img,a)[0]
        out.append(dict(tic=t,sector=s,frame=i,shift_arcsec=round(np.linalg.norm(xy-raw)*21,3),
              target_offset=round(np.linalg.norm(xy-img['diff_fit'][:2])*21,3)))
    W[key]=old
    projection.cache_clear()
write('frame-offsets.csv',out)

t="320524760"
a=read_rows("wide320524760.csv")
out=[]
for s in diff(t):
    z=pos(s,a)
    d=np.linalg.norm(z-s["diff_fit"][:2],axis=1)*21
    j=d.argmin()
    out.append(dict(tic=t,sector=s["sector"],source_id=a[j]["source_id"],wcs_offset_arcsec=round(d[j],3)))
write("distant.csv",out)
