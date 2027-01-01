"""Does one kind of eclipse slide against the other, as when an orbit turns -> gaps.csv, one row a star with both kinds seen in two laps or more.   python3 gaps.py"""
import os,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';q=pd.read_csv(os.path.expanduser('~/.cache/slow/rows.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id')
d=pd.read_csv(H+'eclipses.csv');ok=(d.depth_ppt>6*d.depth_err)&(d.mid_err>0)&(d.mid_err<.06)&(d.chi2<8)&(d.sky_ppt.abs()<30*d.depth_ppt);d=d[ok];O=[]
for r,g in d.groupby('row'):
    if g.kind.nunique()<2: continue
    P=q.Puse[r];t,k,n=g.mid.values,g.kind.values,g.lap.values.astype(float);w=g.width_h.values/24;e=np.sqrt(g.mid_err.values**2+.002**2+(.02*w)**2+(.35*w*np.minimum(3*g.depth_err/g.depth_ppt,1).values)**2);keep=np.ones(len(t),bool)
    for c in(0,1): m=np.median(w[k==c]);keep&=(k!=c)|((w>.6*m)&(w<1.6*m))
    # throw out at most a quarter as wild: each kind on its own line, by absolute misfit
    def fit(i):
        A=np.c_[k[i]==0,k[i]==1,n[i],n[i]*(k[i]==1)].astype(float)/e[i][:,None];C=np.linalg.pinv(A.T@A,rcond=1e-13);c=C@(A.T@(t[i]/e[i]));z=(t[i]/e[i]-A@c);return c,C,z
    for _ in range(3):
        i=np.flatnonzero(keep)
        if any(len(set(n[i][k[i]==c]))<2 for c in(0,1)): break
        c,C,z=fit(i);j=abs(z).argmax()
        if abs(z[j])<4 or (~keep).sum()>=len(t)/4 or (k[i]==k[i][j]).sum()<4: break
        keep[i[j]]=False
    i=np.flatnonzero(keep)
    if any(len(set(n[i][k[i]==c]))<2 or np.ptp(n[i][k[i]==c])*P<300 for c in(0,1)): continue
    c,C,z=fit(i);nd=len(i)-4;s=max(1,((z*z).sum()/nd)**.5) if nd>0 else 1;a=i[k[i]==0];b=i[k[i]==1];lo,hi=max(n[a].min(),n[b].min()),min(n[a].max(),n[b].max())
    ph=((t[b].mean()-n[b].mean()*c[2]-c[0])/P)%1;yr=365.25/P;rate=c[3]*24*yr;err=C[3,3]**.5*24*yr*s;dec=np.pi/2*c[3]/P*yr
    O.append((r,q.tic[r],q.gaia_g_mag[r],round(P,4),q.gaia_orbit_period_d[r],len(a),len(b),round(float(np.ptp(t[i])/365.25),1),round(float(c[1]-c[0])/P%1,4),round(rate,3),round(err,3),round(rate/err,1),round(dec,6),nd,round((z*z).sum()/max(nd,1),1),round(24*float(np.median(w[a])),1),round(24*float(np.median(w[b])),1)))
c=pd.DataFrame(O,columns='row tic g period gaia_period main second years phase slide_h_per_yr err sigma ecosw_per_yr free chi2 width_main width_second'.split());c=c.sort_values('sigma',key=abs,ascending=False);c.to_csv(H+'gaps.csv',index=False)
pd.set_option('display.width',220);pd.set_option('display.max_rows',500);print(len(c),'stars; past 5 sigma',int((c.sigma.abs()>5).sum()),'; middle error %.3f h a year'%c.err.median());print(c[c.sigma.abs()>4].to_string(index=False))
