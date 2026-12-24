"""The third star's transits of R3244 in ASAS-SN, 2014-2026: r3244-photodyn.json's orbit (fitted to TESS and Gaia only) gives the light lost at every ASAS-SN epoch within 1.2 d of each passage in front of the primary;
the epochs in the pair's own primary eclipses are left out, each camera and band is put on its median, the spots are taken off with a 12-d running median of the points away from every passage, and the amplitude A of the model is fitted.
The null: the same model moved by 1,000 random shifts of 3-68 d, all passages together.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_asassn_transits.py > reviews/duet-findings/triples/r3244-asassn-transits-output.txt"""
import os,sys,json,numpy as np,pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import r3244_photodyn as PD
RT=PD.RT;x=json.load(open(os.path.join(HERE,'r3244-photodyn.json')))['69+95']['x'];d=pd.read_csv(os.path.join(HERE,'r3244-asassn-sp3.csv'),comment='#');d=d[(d.quality&0x617)==0];t=d.bjd.values-2457000;f=10**(-.4*d.mag.values);w=np.empty(len(d));f0=f.copy()
for g in set(zip(d.camera,d.band)):
    k=(d.camera==g[0]).values&(d.band==g[1]).values;f0[k]=f[k]/np.median(f[k])
o=np.argsort(t);t,f0,cam=t[o],f0[o],(d.camera.astype(str)+d.band).values[o];P=RT.passages(list(x[:12])+[1.2],t0=float(t[0])-60,t1=float(t[-1])+60)[0];F=[p for p in P if p[2]]
pr=pd.read_csv(os.path.join(HERE,'r3244-asassn-predict.csv'));tp=pr.t0.values;ecl=np.min(np.abs(t[:,None]-tp[None]),1)<.16
near=np.min(np.abs(t[:,None]-np.array([p[0] for p in F])[None]),1)<1.2;base=~ecl&~near;y=np.empty(len(t))
for i in range(len(t)):
    a,b=np.searchsorted(t,[t[i]-6,t[i]+6]);k=base[a:b];y[i]=f0[i]-(np.median(f0[a:b][k]) if k.sum()>6 else 1)
for g in set(cam): k=cam==g;y[k]-=np.median(y[k&base]);w[k]=1/(1.4826*np.median(np.abs(y[k&base]))+1e-9)
ok=~ecl&(np.abs(y*w)<5);G=[];M=[]
for p in F:
    g=np.arange(p[0]-1.2,p[0]+1.2,.02);X=PD.track(x,g);G.append((g[0],g[-1],g,PD.lost(X[:,0],X[:,1],x[12]),p[0],p[1]))
def model(sh=0):
    m=np.zeros(len(t));idx=np.full(len(t),-1)
    for j,(a,b,g,v,_,_) in enumerate(G): i0,i1=np.searchsorted(t,[a+sh,b+sh]);m[i0:i1]=np.interp(t[i0:i1]-sh,g,v);idx[i0:i1]=j
    return m,idx
def fit(sh=0): m,_=model(sh);k=ok&(m>0);return -(w[k]**2*m[k]*y[k]).sum()/(w[k]**2*m[k]**2).sum(),1/np.sqrt((w[k]**2*m[k]**2).sum()),k.sum()
A,e,n=fit();rng=np.random.default_rng(1);Z=np.array([fit(s)[0] for s in rng.uniform(3,68,1000)*rng.choice([-1,1],1000)])
print(f'{len(t)} epochs, {len(F)} passages in front of the primary 2014-2026; {n} epochs inside {len(set(model()[1][ok&(model()[0]>0)]))} of them\namplitude of the model {A:.2f} +- {e:.2f}; 1,000 shifted copies: mean {Z.mean():+.2f}, scatter {Z.std():.2f}, largest {Z.max():.2f}')
for s in (-1.5,-1,-.5,-.25,0,.25,.5,1,1.5): a=fit(s);print(f'  shifted by {s:+.2f} d: {a[0]:+.2f} +- {a[1]:.2f} ({a[2]} epochs)')
m,idx=model();print('passages with 3 or more epochs in transit:')
for j in range(len(G)):
    k=ok&(idx==j)&(m>.01)
    if k.sum()>=3: print(f'  BTJD {G[j][4]:9.2f} ({G[j][5]:.2f} R1): {k.sum()} epochs, light {1e3*np.average(y[k],weights=w[k]**2):+.0f} +- {1e3/np.sqrt((w[k]**2).sum()):.0f} ppt, model {-1e3*np.average(m[k],weights=w[k]**2):+.0f}')
