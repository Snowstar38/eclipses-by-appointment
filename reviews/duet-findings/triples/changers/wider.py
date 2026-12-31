"""Stars that pick.py's first cut, whose 9% errors ask for a change of 35%, passes over: the same light with errors at the 6% that one reading truly scatters by, so that a quarter is enough.
python3 wider.py          -> wider.txt, the rows to read in every sector by history.py, raw.py, place.py (needs depth.py a, b)"""
import re,numpy as np,pandas as pd,depth as D
from depth import H,C,q
from multiprocessing import Pool
FL=.055
def first(d):
    O=[]
    for r,g in d.groupby('row_id'):
        g=g.sort_values('sector')
        if len(g)<2 or g.t.max()-g.t.min()<300: continue
        S=[];sn=0
        for k in '12':
            L=(g['d'+k]*g['f'+k]).values/1e3;E=(g['e'+k]*g['f'+k]).values/1e3;m=np.median(np.sort(L)[-2:]);e=np.hypot(E,FL*np.abs(L)+.01*max(m,0));i,j=np.triu_indices(len(L),1);z=(L[i]-L[j])/np.hypot(e[i],e[j]);x=np.abs(L[i]-L[j])/np.maximum(np.maximum(L[i],L[j]),1e-9);b=np.argmax(np.abs(z));S+=[abs(z[b]),x[b],np.sign(-z[b])];sn=max(sn,(L/E).max()) if k=='1' else sn
        O.append((r,sn,*S))
    return pd.DataFrame(O,columns='row snr z1 x1 s1 z2 x2 s2'.split()).set_index('row')
def vet(a):
    k,L=a;r=q.loc[k];P,T0=r.Puse,r['T0'];T=r['T14'] if r['T14']==r['T14'] else 2.4*P**.33;h=float(np.clip(T/48,.015,min(.12*P,1.2)));v=[]
    for s,t,z in sorted(L,key=lambda a:a[0]):
        t,z=D.clean(t,z)
        if len(t)<150: continue
        m=np.median(z[0]);f=z[0]/m;near=D.meas(t,f,P,T0,h,min(.12*P,max(.1,1.5*h)));best=(-9,0,0,9)
        for p in P*(1+np.linspace(-3,3,7)*h/27):
            c=t[len(t)//2];n=round((c-T0)/P);b=D.meas(t,f,p,T0+n*P,h,.5*P);best=max(best,b,key=lambda u:u[0])
        v.append((near[0]*m,best[0]*m,best[1]/P,near[2]))
    v=[a for a in v if a[3]>0]
    if len(v)<2: return k,'few'
    M=max(a[0] for a in v);lo=min(v,key=lambda a:a[0]);return k,('clock?' if lo[1]/M>.7 and abs(lo[2])>.02 and lo[1]>1.4*lo[0] else 'S2/odd' if lo[1]/M>.5 and lo[1]>1.3*lo[0] else 'moves')
if __name__=='__main__':
    import sys;W=sys.argv[1] if len(sys.argv)>1 else 'ab'
    d=pd.concat([pd.read_csv(f'{C}depths-{w}.csv') for w in W]);d=d[(d.n>0)&(d.d1>-500)&(d.f1>0)&(d.f2>0)&(d.e1<1e3)];f=first(d);ok=f[f.snr>8];x=ok[(ok.z1>2.8)&(ok.z2>2.3)&(ok.x1>.22)&(ok.x2>.18)&(ok.s1==ok.s2)];old=set(open(H+'candidates.txt').read().split());new=[r for r in x.index if r not in old]
    print(len(f),'stars,',len(ok),'clear;',len(x),'pass,',len(new),'of them not read before');A={}
    for w in W:
        for r,v in D.load(f'{C}lc/*-{w}.npz').items():
            if r in set(new): A[r]=v
    with Pool(4) as p: V=dict(p.map(vet,A.items(),chunksize=8))
    s=pd.Series(V);print(s.value_counts().to_dict());open(H+'wider.txt','w').write(' '.join(s.index[s=='moves'])+'\n')
