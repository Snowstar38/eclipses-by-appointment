"""Gaia DR4 velocity-orbit periods of the long-orbit additions against periods fitted to the clock-corrected eclipse times (times.csv),
with a 2-min plus 0.5%-of-T14 floor per eclipse; and the tabled periods against the same fits. Writes periods.csv.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/pulls.py > reviews/duet-findings/long-orbits/pulls-output.txt
Needs numpy, pandas."""
import numpy as np,pandas as pd
import os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,"..","..",".."); LA=os.path.join(ROOT,"reviews","2026-12-23-long-appointments")
R=LA+'/'
h=pd.read_csv(R+'host-stars.csv').set_index('tic')
s=h.period_status.str.extract(r'at ([\d.]+) \+- ([\d.]+)').astype(float);h['p4']=s[0];h['s4']=s[1]
d=pd.read_csv(os.path.join(HERE,'times.csv'));d=d[(d.whole==1)&d.err_min.notna()&(d.err_min<200)]
o=[]
for t,x in d.groupby('tic'):
    # weighted fit: common period, one zero per kind
    K=[g.sort_values('err_min').drop_duplicates('cycle') for _,g in x.groupby('kind')];K=[g for g in K if len(g)>1]
    if not K: continue
    n=len(K);A=[];y=[];sg=[]
    for i,g in enumerate(K):
        z=np.zeros((len(g),n+1));z[:,i]=1;z[:,-1]=g.cycle;A.append(z);y.append(g.btjd);sg.append(np.hypot(g.err_min,2+.005*g.T_h*60)/1440)
    A=np.vstack(A);y=np.concatenate(y);sg=np.concatenate(sg);C=np.linalg.inv((A/sg[:,None]).T@(A/sg[:,None]));p=C@(A.T@(y/sg**2))
    o.append((h.review_id[t],t,p[-1],C[-1,-1]**.5,h.p4[t],h.s4[t],h.dr4_solution[t],h.dr4_e[t],h.gaia_g_mag[t],h.period_status[t][:20],len(y)))
o=pd.DataFrame(o,columns='rid tic P sP P4 s4 sol e G st n'.split());o['z']=(o.P-o.P4)/np.hypot(o.sP,o.s4)
rw=lambda z:(np.percentile(z,84.13)-np.percentile(z,15.87))/2
o.drop(columns='st').round(6).to_csv(os.path.join(HERE,'periods.csv'),index=False)
print(f'{len(o)} rows with a period from the eclipses: pull median {o.z.median():+.2f}, robust width {rw(o.z):.2f}, beyond 2 sigma {o.z.abs().gt(2).sum()}, beyond 3 sigma {o.z.abs().gt(3).sum()}')
for a,b in((20,35),(35,60),(60,120),(120,700)):
    q=o[(o.P>=a)&(o.P<b)];print(a,b,len(q),round(q.z.median(),2),round(rw(q.z),2),(q.z.abs()>3).sum())
for a,b in((0,.05),(.05,.3),(.3,.5),(.5,1)):
    q=o[(o.e>=a)&(o.e<b)];print('e',a,b,len(q),round(rw(q.z),2),(q.z.abs()>3).sum())
print(o.groupby('sol').z.agg([len,rw]));print(o[o.z.abs()>2.3].drop(columns='st').round(5).to_string())
o['Pt']=o.tic.map(h.period_days);o['et']=o.tic.map(h.period_err_days)
x=o[o.et.notna()].copy();x['d']=(x.Pt-x.P)/np.hypot(x.et,x.sP);x['dt']=(x.Pt-x.P)/x.et
print(f'tabled period against the clock-corrected fit: {len(x)} rows with a tabled error, {int((x.dt.abs()>3).sum())} off by more than 3 tabled errors, {int((x.d.abs()>3).sum())} by more than 3 of the two errors combined')
print(x[x.d.abs()>3][['rid','tic','Pt','et','P','sP','d']].round(6).to_string())
