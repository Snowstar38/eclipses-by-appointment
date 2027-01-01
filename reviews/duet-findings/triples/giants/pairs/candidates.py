"""The lists between the steps.   python3 candidates.py clocks peaks.csv out.csv       strongest clock of each star worth placing
python3 candidates.py placed places.csv peaks.csv out.csv cand.csv       loc.py's sectors put together (out), and the clocks on the star (cand), whose every sector light.py then fetches
python3 candidates.py follow tests.csv out.csv                          those whose clock follows Gaia, and how many would follow it backwards"""
import sys,numpy as np,pandas as pd
A=sys.argv
if A[1]=='clocks':
    d=pd.read_csv(A[2]);d=d[d.P<9].sort_values('k').drop_duplicates('row');d=d[(d.n12>=d.ns.clip(upper=2))&((d.z>20)|((d.P<5)&(d.z>15)))];d[['row','P','z']].to_csv(A[3],index=False);print(len(d))
elif A[1]=='placed':
    l=pd.read_csv(A[2]);p=pd.read_csv(A[3]);p=p[p.P<9].sort_values('k').drop_duplicates('row').set_index('row');l['w']=np.clip(l.psn,1,60);O=[]
    for r,x in l.groupby('row'): w=x.w/x.w.sum();O.append(dict(row=r,off=np.hypot((w*(x.dx-x.sx)).sum(),(w*(x.dy-x.sy)).sum()),n=len(x),dep=x.dep.median(),opp=x.opp.median(),psn=x.psn.median(),chi=x.chi.median(),spread=x.P.std()/x.P.median(),P=p.P[r],z=p.z[r]))
    g=pd.DataFrame(O);g.to_csv(A[4],index=False);k=g[(g.off<.4)&(g.psn>6)&(g.P<9)&(g.chi>60)];k[['row','P']].to_csv(A[5],index=False);print(len(g),len(k))
else:
    o=pd.read_csv(A[2]);nu=np.maximum(o.n-3,1);fs=np.maximum(o.chi/nu,1)
    def t(sg,c,d): return (o.k*sg).between(.2,3)&(o.chi/nu<c)&(o.n>=4)&(o.ns>=2)&((o.chi0-o.chi)/fs>d)&(((o.chineg if sg>0 else o.chipos)-o.chi)/fs>d)
    for d in(4,6,8,12,20,30): print('gain over %2d: with Gaia %3d, against %d'%(d,t(1,20,d).sum(),t(-1,20,d).sum()))
    if len(A)>3: o[t(1,20,8)].to_csv(A[3],index=False)
