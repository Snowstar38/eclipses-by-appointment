"""One factor (observed tide over predicted) for groups of tides.csv by Student-t maximum likelihood, and the single heartbeats that stand out.
Run from the repository root:  python3 reviews/duet-findings/heartbeats/catalogue/stats.py > reviews/duet-findings/heartbeats/catalogue/stats-output.txt"""
import os,numpy as np,pandas as pd
from scipy.optimize import minimize
pd.set_option('display.width',240,'display.max_rows',200);H=os.path.dirname(os.path.abspath(__file__));t=pd.read_csv(os.path.join(H,'tides.csv'));t['peri']=t.aR*(1-t.e)
h=pd.read_csv(os.path.join(H,'..','..','masses','inverted','hosts.csv'),low_memory=False).set_index('row_id');t=t.join(h[['cls','T','Gm','above','ruwe']],on='row_id')
def ml(k):
    x,e=k.X.values,k.X_err.values
    f=lambda p:(np.log(np.hypot(e,p[1]))+2*np.log1p(((x-p[0])/np.hypot(e,p[1]))**2/3)).sum()
    g=lambda a,b:minimize(lambda p:(np.log(np.hypot(b,p[1]))+2*np.log1p(((a-p[0])/np.hypot(b,p[1]))**2/3)).sum(),[.8,.3],method='Nelder-Mead').x
    v=g(x,e);R=np.random.default_rng(1);B=[g(x[i],e[i])[0] for i in (R.integers(0,len(x),len(x)) for _ in range(60))];return v[0],np.std(B),abs(v[1]),len(x)
t=t[t.X_err<3].copy()
print(len(t),'rows with X known to 3 or better; sign of X positive in',(t.X>0).sum(),'; X/err over 5:',(t.X/t.X_err>5).sum(),', under -5:',(t.X/t.X_err<-5).sum())
G=[('all',t)]+[(f'e {a}-{b}',t[(t.e>=a)&(t.e<b)]) for a,b in((.1,.2),(.2,.3),(.3,.45),(.45,.8))]+[(f'periastron {a}-{b} R1',t[(t.peri>=a)&(t.peri<b)]) for a,b in((2,5),(5,7),(7,10),(10,40))]+[(c,t[t.cls==c]) for c in('dwarf','evolved','giant')]+[('host over 6,250 K',t[t['T']>6250]),('host under 6,250 K',t[t['T']<=6250]),('side A',t[t.side=='A']),('side B',t[t.side=='B']),('M2/M1 under 0.4',t[t.M2<.4*t.M1]),('M2/M1 over 0.4',t[t.M2>=.4*t.M1])]
for n,k in G:
    if len(k)>5: print('  %-22s X %.2f +- %.2f (own spread %.2f, %d rows); a full tide read through Gaia\'s orbit errors %.2f'%((n,)+ml(k)+(ml(k.assign(X=k.X_orb))[0],)))
# eccentric against near-circular pairs on one footing: radii R1/a and masses from the eclipse shapes (masses/companions) where known, the tide as its rms through the orbit in ppm,
# and one factor with a noise width of g rms/n^h plus a floor, as in masses/beaming/beaming.py
import sys;sys.path.insert(0,os.path.join(H,'..','..','masses','beaming'));from beaming import ml as mlp
c=pd.read_csv(os.path.join(H,'..','..','masses','companions','companions.csv')).set_index('row_id')
def size(k):
    E=np.linspace(0,2*np.pi,721)[:-1][:,None];e=k.e.values;w=np.radians(k.w.values);nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));d=1-e*np.cos(E);y=(1-3*np.sin(nu+w)**2)/d**3;m=(y*d).mean(0);return np.sqrt(((y-m)**2*d).mean(0))*np.sqrt(2)
print('\nEccentric and near-circular pairs on one footing (tide over prediction)')
for n,l in(('tides.csv','eccentric (e over 0.1)'),('tides-circular.csv','near-circular')):
    k=pd.read_csv(os.path.join(H,n));k=k.join(c[['aR','M1','M2','lg_e']].add_suffix('_c'),on='row_id');S=770e3*k.M2/k.M1/k.aR**3;z=size(k)
    b=mlp((k.X*S*z,S*z,k.rms,k.n_sec));print(f'  {l}: sizes from Gaia magnitudes {b[0]:.2f} +- {b[1]:.2f} ({len(k)} rows)',end='')
    j=(k.lg_e_c<.06)&(k.side=='A');k,S,z=k[j],S[j],z[j];Sc=770e3*k.M2_c/k.M1_c/k.aR_c**3;b=mlp((k.X*S*z,Sc*z,k.rms,k.n_sec));print(f'; from eclipse shapes {b[0]:.2f} +- {b[1]:.2f} ({len(k)} rows, median size {np.median(Sc*z):.0f} ppm)'+('; the same orbits turned by 72, 168 and 288 deg: '+', '.join('%+.2f +- %.2f'%mlp((k[u]*S*z,Sc*z,k.rms,k.n_sec)) for u in('turn3','turn7','turn12')) if n=='tides.csv' else ''))
s=t[(t.X/t.X_err>5)&(t.X>1.3*t.null_max)].sort_values('peak',ascending=False);print(f'\n{len(s)} rows with a tide over 5 times their own error and over every turned phase');print(s[['row_id','tic','P','e','w','cls','T','aR','peri','peak','X','X_err','null_max','n_sec','rms','Xs']].round(2).to_string(index=False))
