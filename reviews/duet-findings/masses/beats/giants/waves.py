"""Steady fast waves (4-23.8 a day) in the light of giants with heavy unseen partners, and whether they come early and late as Gaia's orbit of the giant says.
LIGHT=cache/ python3 waves.py spectra           one file a CCD and sector in $LIGHT/wv
LIGHT=cache/ python3 waves.py clock out.csv     waves seen in two sectors or more, their phases every half sector, and the weight ratio k (giant over partner) they ask for.
k is left free from -4 to 4: a wave of the unseen partner asks for k > 0, one of the giant's own or of the star Gaia follows for k = -1, a neighbour's for 0, and chance for either sign alike.
$BAND is the range of waves asked for, a day ('4 23.8'); '23.5 70' needs light in 10-minute steps (STEP=10 FROM=27 for light.py)."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,json,numpy as np,pandas as pd,warnings,collections,pickle
from multiprocessing import Pool
warnings.filterwarnings('ignore');C=os.path.expanduser(os.environ['LIGHT']);os.makedirs(C+'wv',exist_ok=True)
R=os.environ.get('DF',os.path.dirname(os.path.abspath(__file__))+'/../../../');sys.path[:0]=[R+'triples/giants/pairs',R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import cut as lk
q=pd.read_csv(C+'rows.csv').drop_duplicates('row_id').set_index('row_id');LO,HI=[float(x) for x in os.environ.get('BAND','4 23.8').split()];F=np.arange(LO,HI,.01);yy,xx=np.mgrid[:7,:7]
def mad(x): return 1.4826*np.median(abs(x-np.median(x)))
def light(f,xy,r=1.6):
    d=np.hypot(xx-xy[0],yy-xy[1]);m=np.median(f,2);far=(d>2.7)&(m<=np.percentile(m[d>2.7],35));bg=np.median(f[far],0);return (f-bg)[d<=r].sum(0),bg
def hp(t,y,w=.32):   # running mean of clipped light, w days
    a=np.searchsorted(t,t-w/2);b=np.searchsorted(t,t+w/2);o=y.copy()
    for _ in range(2): c=np.r_[0,np.cumsum(o)];m=(c[b]-c[a])/(b-a);s=mad(y-m);o=np.clip(y,m-3*s,m+3*s)
    return y-m
def frame(fn,r=1.6):
    Z=np.load(fn);t=Z['t'];cr=Z['cr'];Y=[];K=[]
    edge=np.r_[True,np.diff(t)>.4]|np.r_[np.diff(t)>.4,True];e=edge.copy()
    for k in range(1,1+int(round(.125/np.median(np.diff(t))))): e[k:]|=edge[:-k];e[:-k]|=edge[k:]
    for n in Z.files:
        if '|' in n or n in('t','cr'): continue
        a,bg=light(Z[n].astype(float),Z[n+'|xy'],r);m=np.median(a)
        if not(m>200 and np.isfinite(a).all()): continue
        y=hp(t,a/m);Y.append(y);K.append(n)
    if not K: return None
    Y=np.array(Y);s=np.array([mad(y) for y in Y]);N=np.clip(Y/s[:,None],-4,4);ok=~e&(np.median(abs(N),0)<1.8)
    if len(K)>=15:
        U=np.linalg.svd(N[:,ok],full_matrices=False)[2][:min(3,len(K)//12)];Y[:,ok]-=s[:,None]*((N[:,ok]@U.T)@U)
    return t[ok],K,np.clip(Y[:,ok],-5*s[:,None],5*s[:,None]),cr
def bary(t,r,cr): o=q.loc[r];return t+lk.delay(t,o.ra_deg,o.dec_deg)-lk.delay(t,*cr)
def spec(fn):
    o=C+'wv/'+os.path.basename(fn)
    if os.path.exists(o): return 0
    f=frame(fn)
    if f is None or len(f[0])<300: return 0
    t,K,Y,cr=f;T=np.array([bary(t,r,cr) for r in K]);t0=t[0];E=np.exp(-2j*np.pi*np.outer(F,t-t0)).astype('c8');A=abs(E@Y.T.astype('f4'))*2/len(t);n=np.median(A,0)/.8326*.7071   # Rayleigh sigma of one amplitude component
    pk=(A/n).astype('f4').T;np.savez(o[:-4]+'.tmp.npz',K=np.array(K),T=T,Y=Y.astype('f4'),P=pk,n=n);os.replace(o[:-4]+'.tmp.npz',o);return len(K)
def z1(t,o):   # the giant's distance behind the centre of mass, days of light
    P,tp,e,w=o.period,o.t_periastron+936.875,o.eccentricity,np.radians(o.arg_periastron);M=2*np.pi*(t-tp)/P;E=M+0.
    for _ in range(60): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));a=o.k1*P*86400*np.sqrt(1-e*e)/2/np.pi/299792.458/86400;return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
KG=np.round(np.arange(-4,4.01,.1),2)
def clock(a):
    r,L=a;o=q.loc[r];S=[]
    for fn in L:
        z=np.load(fn);i=list(z['K']).index(r);S.append((int(os.path.basename(fn).split('-')[0]),z['T'][i],z['Y'][i].astype(float),z['P'][i].astype(float),float(z['n'][i])))
    S.sort(key=lambda x:x[0])
    if len(S)<2: return None
    Q=np.array([np.maximum.reduce([x[3],np.roll(x[3],1),np.roll(x[3],-1)]) for x in S]);lg=np.sort(Q,0)[::-1];tot=np.sqrt((np.clip(Q,0,30)**2).sum(0));sc=np.where((lg[1]>4.2)&(lg[0]>5.5)&(F>LO+.08)&(F<HI-.1),tot,0);W=[]
    for _ in range(6):
        j=int(sc.argmax())
        if sc[j]==0: break
        W.append(j);sc[abs(F-F[j])<.2]=0
    if not W: return None
    # half sectors
    H=[]
    for s,T,Y,P,n in S:
        mid=(T[0]+T[-1])/2
        for m in(T<mid,T>=mid):
            if m.sum()>120: H.append((s,T[m],Y[m]))
    tm=np.array([h[1].mean() for h in H]);z=z1(tm,o);span=np.ptp(tm);df=np.arange(-.012,.012,.12/max(span,30));tot=np.zeros(len(KG));best=None;keep=[];B=[]
    for j in W:
        f0=F[j];c=np.array([(Y*np.exp(-2j*np.pi*f0*T)).sum()*2/len(T) for _,T,Y in H]);sg=np.array([np.std(Y)*np.sqrt(2/len(T)) for _,T,Y in H])
        w=1/sg**2;G=c*w;ph=np.exp(-2j*np.pi*np.outer(df,tm));X=np.exp(2j*np.pi*f0*np.outer(KG,z))   # the wave seen at t left at t + k z
        # the wave: exp(2 pi i f (t + k z)); take the swing out
        A=abs((np.conj(X)*G[None])@ph.T)**2/w.sum();m=A.max(1);full=(abs(c)**2*w).sum();tot+=m;B.append(m);keep.append((f0+df[A[:,:].max(0).argmax()],np.sqrt(A.max()/w.sum()),full,m.max()))
    k0=int(abs(KG).argmin());i=int(tot.argmax());pos=KG>.15;neg=KG<-.15;full=sum(x[2] for x in keep);hi=tot[pos].max();ne=tot[neg].max();kb=KG[i];nh=2*len(H)*len(W)-3*len(W);chi=(full-tot[i])/max(nh/2-1,1)
    inside=KG[tot>tot[i]-max(chi,1)*.5*2]
    return dict(row=r,g=o.g,bp_rp=o.bp_rp,period=o.period,f=o.f,a1_s=o.a1_s,sectors=len(S),pieces=len(H),laps=span/o.period,k=kb,klo=inside.min(),khi=inside.max(),gain0=tot[i]-tot[k0],with_=hi,against=ne,zero=tot[k0],full=full,rest=chi,nw=len(W),waves=' '.join('%.4f'%x[0] for x in keep),ppt=' '.join('%.3f'%(x[1]*1e3) for x in keep),strong=' '.join('%.0f'%x[3] for x in keep),each_k=' '.join('%.1f'%KG[int(b.argmax())] for b in B))
if __name__=='__main__':
    import time;t0=time.time()
    if sys.argv[1]=='spectra':
        L=[f for f in glob.glob(C+'lc/*.npz')+glob.glob(C+'lc1/*.npz') if 'tmp' not in f]
        with Pool(4) as p: print(len(L),sum(p.imap_unordered(spec,L)),time.time()-t0)
    else:
        G=collections.defaultdict(list)
        for f in glob.glob(C+'wv/*.npz'):
            if 'tmp' in f: continue
            for r in np.load(f)['K']: G[r].append(f)
        if len(sys.argv)>3: G={r:G[r] for r in sys.argv[3:]}
        with Pool(4) as p: O=[x for x in p.imap_unordered(clock,list(G.items()),chunksize=20) if x]
        d=pd.DataFrame(O);d.to_csv(sys.argv[2],index=False);print(len(G),len(d),time.time()-t0)
