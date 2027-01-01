"""A Bootis (TIC 43192241) in TESS's 2-minute light: the eclipse's edge once more, and the giant's own ringing, which weighs it.
python3 aboo_ring.py fetch   the pipeline's light of sectors 23, 50, 77 to ~/.cache/duet-aboo     python3 aboo_ring.py spectrum   aboo-ring.npz     python3 aboo_ring.py > aboo-ring-output.txt"""
import os,sys,re,urllib.request,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-aboo/');os.makedirs(C,exist_ok=True);a_=sys.argv[1] if len(sys.argv)>1 else ''
if a_=='fetch':
    for s,n in((23,'2020078014623-s0023-0000000043192241-0177'),(50,'2022085151738-s0050-0000000043192241-0222'),(77,'2024085201119-s0077-0000000043192241-0272')): urllib.request.urlretrieve(f'https://stpubdata.s3.amazonaws.com/tess/public/tid/s{s:04d}/0000/0000/4319/2241/tess{n}-s_lc.fits',C+f'{s}.fits')
    sys.exit()
def table(fn):
    b=open(fn,'rb').read();p=0;n=0
    while True:
        h={};q=p
        while True:
            c=b[q:q+80].decode('latin1');q+=80
            if c.startswith('END'): break
            if c[8:10]=='= ': h[c[:8].strip()]=c[10:].split(' /')[0].strip().strip("'").strip()
        q=p+((q-p+2879)//2880)*2880
        if h.get('XTENSION')=='BINTABLE': 
            dt=[];m={'D':'>f8','E':'>f4','J':'>i4','I':'>i2','K':'>i8','B':'u1'}
            for i in range(1,int(h['TFIELDS'])+1): f=h[f'TFORM{i}'];r=re.match(r'(\d*)(\w)',f);dt.append((h[f'TTYPE{i}'],m[r[2]])+(((int(r[1]),),) if r[1] not in('','1') else ()))
            return np.frombuffer(b,np.dtype(dt),int(h['NAXIS2']),q)
        sz=abs(int(h.get('BITPIX',8)))//8*int(np.prod([int(h[f'NAXIS{i}']) for i in range(1,int(h.get('NAXIS',0))+1)])) if int(h.get('NAXIS',0)) else 0
        p=q+((sz+2879)//2880)*2880
if a_=='spectrum':
    F=np.arange(4,140,.05);PS=[];
    for s in(23,50,77):
        d=table(C+f'{s}.fits');t,f,q=d['TIME'].astype(float),d['SAP_FLUX'].astype(float),d['QUALITY'];k=np.isfinite(t)&np.isfinite(f)&((q&0b1000001010111111)==0)
        if s==23: j=k&(t>1951.5);m=np.median(f[j&(t<1953.9)]);u=t[j];v=f[j]/m;c=np.round(u*48)/48;E=np.array([(a,np.median(v[c==a])) for a in np.unique(c)]);k&=t<1953.9
        t,f=t[k],f[k];n=10;N=len(t)//n*n;tb=t[:N].reshape(-1,n);g=np.ptp(tb,axis=1)<.03;t=tb.mean(1)[g];f=f[:N].reshape(-1,n).mean(1)[g];r=np.full(len(t),np.nan)
        for p in np.split(np.arange(len(t)),np.flatnonzero(np.diff(t)>.4)+1):
            if len(p)<100: continue
            x,y=t[p],f[p]
            for a,j in enumerate(p):
                m=abs(x-x[a])<1.0;w=(1-(abs(x[m]-x[a])/1.0)**3)**3;B=np.c_[np.ones(m.sum()),x[m]-x[a]];c=np.linalg.lstsq(B*w[:,None],y[m]*w,rcond=None)[0];r[j]=y[a]/c[0]-1
        k=np.isfinite(r);t,r=t[k],r[k]*1e6;sd=1.4826*np.median(abs(r-np.median(r)));k=abs(r)<4.5*sd;t,r=t[k],r[k];print(s,len(t),'rms ppm',r.std())
        w=2*np.pi*F*1e-6*86400;P=np.zeros(len(F))
        for i in range(0,len(F),200): a=np.outer(w[i:i+200],t-t.mean());P[i:i+200]=(np.cos(a)@r)**2+(np.sin(a)@r)**2
        P*=4/len(t)**2;T=np.ptp(t)*len(t)*(np.median(np.diff(t)))/np.ptp(t)*86400e-6;PS.append(P*T)   # ppm2/uHz
    P=np.mean(PS,0);np.savez_compressed(H+'aboo-ring.npz',F=F,P=np.array(PS).astype('f4'),e=E)
    sys.exit()
z=np.load(H+'aboo-ring.npz');F=z['F'];P=z['P'];E=z['e'];rng=np.random.default_rng(0);step=10;Fi=F[::step];q=(Fi>14)&(Fi<136)
def fit(Ps):
    Y=np.mean([p[::step] for p in Ps],0)[q];x=Fi[q];n=len(Ps)   # every 0.5 uHz: one resolution element
    def ll(p):
        A,b,c,W,H,nm,s=p
        if min(A,W,H)<0 or not(20<nm<100) or not(.06<s<.25) or not(20<b<90) or not 2<c<6: return -1e99
        m=A/(1+(x/b)**c)+W+H*np.exp(-.5*((x-nm)/(s*nm))**2);return -n*(np.log(m)+Y/m).sum()
    def lin0(p): pass
    best=None;out=[]
    p=np.array([2500,35.,4.,15,1500,46,.13]);l=ll(p);st=np.array([400,4,.4,5,400,2,.02])
    for i in range(40000):
        r=p+rng.normal(size=7)*st*.45;k=ll(r)
        if np.log(rng.random())<k-l: p,l=r,k
        if best is None or l>best[0]: best=(l,p)
        if i>6000: out.append(p)
    o=np.array(out)
    # with no bump
    p=np.array([2500,35.,4.,15,0,46,.13]);l=ll(p);b0=l
    for i in range(20000):
        r=p+rng.normal(size=7)*st*.45;r[4]=0;k=ll(r)
        if np.log(rng.random())<k-l: p,l=r,k
        b0=max(b0,l)
    return o,best[0]-b0
for nm,Ps in(('all',P),('23',P[:1]),('50',P[1:2]),('77',P[2:])): o,g=fit(Ps);print(nm,'numax %.1f +- %.1f'%(o[:,5].mean(),o[:,5].std()),'height',o[:,4].mean().round(),'width',o[:,6].mean().round(3),'bump gains lnL',round(g,1))
o,_=fit(P);nu=o[:,5];T=rng.normal(4650,80,len(nu));L=rng.normal(75,6,len(nu));R=np.sqrt(L)*(5772/T)**2;M=nu/3090*R**2*np.sqrt(T/5772);k=E[:,0]<1953.9;j=E[:,0]>1954.28;print('the edge in 2-minute light: down by %.2f%%'%(100*(np.median(E[k,1])-np.median(E[j,1]))));print('giant of 4,650 K and 75 Lsun: R %.1f +- %.1f M %.2f +- %.2f'%(np.median(R),R.std(),np.median(M),M.std()),'logg',np.round(4.438+np.log10(M/R**2).mean(),3))
f=1.0361e-7*19.897**3*212.1419*(1-.557673**2)**1.5;m2=np.ones(len(M))
for _ in range(60): m2=(f*(M+m2)**2)**(1/3)
print('hidden at edge-on %.2f +- %.2f'%(np.median(m2),m2.std()),f)
