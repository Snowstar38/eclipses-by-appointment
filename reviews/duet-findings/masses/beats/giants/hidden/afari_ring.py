"""AF Ari's giant rings as well: the hump of its power between 30 and 170 uHz, with the hidden star's waves taken out.
python3 afari_ring.py spectrum   ring.npz (needs afari.py's pixels and waves.npz)     python3 afari_ring.py > ring-output.txt"""
import sys,numpy as np,afari as A
if sys.argv[1:]==['spectrum']:
    z=np.load(A.H+'waves.npz');ns=A.beats();o=ns['rows']().loc['100132734395672832'];F=np.arange(20,250,.1);PS=[]
    for s in A.SEC:
        t,y=A.summed(s);t,y=A.steps(t,y,3 if s>=56 else 1);p=A.phase(t);k=abs(p)>1.35;t,y=t[k],y[k];r=np.full(len(t),np.nan)
        for g in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.3)+1):
            if len(g)<60: continue
            x,v=t[g],y[g]
            for a,j in enumerate(g): m=abs(x-x[a])<.7;w=(1-(abs(x[m]-x[a])/.7)**3)**3;c=np.linalg.lstsq(np.c_[np.ones(m.sum()),x[m]-x[a],(x[m]-x[a])**2]*w[:,None],v[m]*w,rcond=None)[0];r[j]=v[a]/c[0]-1
        k=np.isfinite(r);t,r=t[k],r[k]
        T=ns['Star']([(s,A.TX(s),t,r)],o);T.tm=float(z['tm']);a,b=T.A(z['f'],float(z['k']));keep=np.r_[z['f'],z['f']]>11;r=(r-np.c_[a,b][:,keep]@z['c'][keep])*1e6;sd=1.4826*np.median(abs(r));k=abs(r)<5*sd;t,r=t[k],r[k]
        w=2*np.pi*F*1e-6*86400;P=np.zeros(len(F))
        for i in range(0,len(F),200): q=np.outer(w[i:i+200],t-t.mean());P[i:i+200]=(np.cos(q)@r)**2+(np.sin(q)@r)**2
        PS.append(P*4/len(t)**2*len(t)*np.median(np.diff(t))*86400e-6);print(s,len(t),round(r.std()))
    PS=np.array(PS);np.savez_compressed(A.H+'ring.npz',F=F,P=PS.astype('f4'))
    sys.exit()
z=np.load(A.H+'ring.npz');F=z['F'];P=z['P'][1:];rng=np.random.default_rng(0);step=5;Fi=F[::step];q=(Fi>30)&(Fi<170)&~((Fi>107)&(Fi<121))
def fit(Ps):
    Y=np.mean([p[::step] for p in Ps],0)[q];x=Fi[q];n=len(Ps)
    def ll(p):
        A,b,c,W,H,nm,s=p
        if min(A,W,H)<0 or not 35<nm<150 or not .06<s<.25 or not 10<b<120 or not 2<c<6: return -1e99
        m=A/(1+(x/b)**c)+W+H*np.exp(-.5*((x-nm)/(s*nm))**2);return -n*(np.log(m)+Y/m).sum()
    st=np.array([300,6,.4,10,120,2,.02]);o=[];p=np.array([1500,40.,3.5,60,400,68,.13]);l=ll(p);B=l
    for i in range(40000):
        r=p+rng.normal(size=7)*st*.45;k=ll(r)
        if np.log(rng.random())<k-l: p,l=r,k
        B=max(B,l)
        if i>6000: o.append(p)
    p=np.array([1500,50.,3.5,60,0,68,.13]);l=ll(p);b0=l
    for i in range(20000):
        r=p+rng.normal(size=7)*st*.45;r[4]=0;k=ll(r)
        if np.log(rng.random())<k-l: p,l=r,k
        b0=max(b0,l)
    return np.array(o),B-b0
for n,Ps in(('all six',P),('42 43',P[:2]),('58 70',P[2:4]),('71 85',P[4:])): o,g=fit(Ps);print(n,'numax %.1f +- %.1f'%(o[:,5].mean(),o[:,5].std()),'width %.2f'%o[:,6].mean(),'height %.0f'%o[:,4].mean(),'gain lnL %.1f'%g)
o,g=fit(P);nu=o[:,5];T=rng.normal(5050,150,len(nu));g1=nu/3090*np.sqrt(T/5772);lg=4.438+np.log10(g1);print('log g of the giant %.3f +- %.3f'%(lg.mean(),lg.std()))
# eclipse + K1: g proportional to k ; at k=1.368 log g 2.806 (afari-output)
k=1.368*10**(lg-2.806);print('ratio from the ringing %.2f +- %.2f'%(k.mean(),k.std()))
