"""Do a hidden pair's eclipses come early and late as Gaia's velocity orbit of the giant says?  python3 clock2.py cand.csv(row,P) out.csv   (LIGHT: cache with every sector)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,collections,numpy as np,pandas as pd,warnings,pickle
from multiprocessing import Pool
import inner as I
R=os.path.dirname(os.path.abspath(__file__))+'/../../../';sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import cut as lk
warnings.filterwarnings('ignore');C=I.C
q=pd.read_csv(C+'rows.csv').drop_duplicates('row_id').set_index('row_id')
def z1(t,o,P=None,tp=None,e=None,w=None,k1=None):
    """giant's distance behind the centre of mass, days of light"""
    P=o.period if P is None else P;tp=o.t_periastron+936.875 if tp is None else tp;e=o.eccentricity if e is None else e;w=np.radians(o.arg_periastron if w is None else w);k1=o.k1 if k1 is None else k1
    M=2*np.pi*(t-tp)/P;E=M+0.
    for _ in range(60): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));a=k1*P*86400*np.sqrt(1-e*e)/2/np.pi/299792.458/86400;return a*(1-e*e)/(1+e*np.cos(nu))*np.sin(nu+w)
def grab(a):
    fn,L=a;t,K,Y,ok,cr=I.frame(fn);O=[]
    if Y is None: return O
    for r in L:
        if r in K:
            y=Y[K.index(r)][ok];T=t[ok];b=q.loc[r];T=T+lk.delay(T,b.ra_deg,b.dec_deg)-lk.delay(T,*cr);O.append((r,int(os.path.basename(fn).split('-')[0]),T,y))
    return O
NH=10
def harm(x,n): k=np.arange(1,n+1);u=2*np.pi*np.outer(x,k);return np.c_[np.cos(u),np.sin(u)]
def shifts(Q,P,nh):
    """phase (days) of each piece against the common shape"""
    d=np.zeros(len(Q));i0=int(np.argmax([len(x[0]) for x in Q]));g=np.arange(-.5,.5,.02)*P
    sc=[I.mad(y) for _,y in Q]
    for it in range(5):
        Z=[Q[i0]] if it==0 else Q;D=[0.] if it==0 else d
        A=np.concatenate([harm((T-x)/P%1,nh) for (T,_),x in zip(Z,D)]);Y=np.concatenate([np.clip(y,-9,3*s) for (_,y),s in zip(Z,sc if it else [sc[i0]])]);c=np.linalg.solve(A.T@A+1e-3*np.eye(2*nh)*len(A),A.T@Y)
        e=[]
        for i,(T,y) in enumerate(Q):
            G=g if it==0 else np.linspace(-.06,.06,61)*P;ph=(T-d[i])/P;H=harm(ph,nh);cs=c[:nh]+0j;k=np.arange(1,nh+1)
            # shape moved by x: rotate harmonics
            rot=np.exp(2j*np.pi*np.outer(G/P,k));cc=(c[:nh]-1j*c[nh:])[None]*np.conj(rot);M=H[:,:nh]@cc.real.T-H[:,nh:]@cc.imag.T
            y_=y-y.mean();M=M-M.mean(0);B=((y_[:,None]-M)**2).sum(0);j=int(np.clip(B.argmin(),1,len(B)-2));p=np.polyfit(G[j-1:j+2]-G[j],B[j-1:j+2],2);h=G[1]-G[0];x=np.clip(-p[1]/2/p[0],-h,h) if p[0]>0 else 0;d[i]+=G[j]+x
            s2=B.min()/max(len(T)-6,5);e.append(np.sqrt(s2/max(p[0],1e-12)) if p[0]>0 else P/4)
    return d,np.array(e)
def solve(a):
    r,S,P0=a;o=q.loc[r];Q=[];sec=[]
    for s,T,y in S:
        n=2 if (T[-1]-T[0])>20 and P0<4 else 1
        for m in np.array_split(np.arange(len(T)),n):
            if len(m)>150: Q.append((T[m],y[m]));sec.append(s)
    if len(Q)<4: return None
    # period inside sectors: common spectrum
    G=P0*(1+np.linspace(-1,1,61)*.25*P0/27);best=[]
    for p in G:
        c=0
        for s in sorted(set(sec)):
            T=np.concatenate([x[0] for x,z in zip(Q,sec) if z==s]);y=np.concatenate([x[1] for x,z in zip(Q,sec) if z==s]);y=np.clip(y,-9,3*I.mad(y));k=((T/p)%1*30).astype(int);nn=np.bincount(k,minlength=30);m=np.bincount(k,y,minlength=30)/np.maximum(nn,1);c+=((y-m[k])**2).sum()/I.mad(y)**2
        best.append(c)
    P=G[int(np.argmin(best))];nh=min(NH,max(3,int(P*48/3)));d,e=shifts(Q,P,nh);tm=np.array([x[0].mean() for x in Q]);e=np.hypot(e,.0004);good=e<.08*P
    if good.sum()<4: return None
    d,e,tm,Qs=d[good],e[good],tm[good],np.array(sec)[good];z=z1(tm,o);tr=tm-tm.mean();span=np.ptp(tm)
    if span<50: return None
    # periods that join the sectors, distance of pair k*a1: k both signs
    dP=np.arange(-.3*P/27,.3*P/27+1e-12,.06*P/span)   # change of phase over the span, in steps of .06 turn
    # allowed change: under .1 of a turn inside a sector
    dP=dP[abs(dP)*27/P<.06*P] if P<1 else dP
    w=1/e**2;K=np.arange(-4,4.01,.1);O=np.full((len(K),),1e99);BP=np.zeros(len(K))
    for i,k in enumerate(K):
        u=(d+k*z)[None]-dP[:,None]*tr[None]/P;c=np.exp(2j*np.pi*u/P);m=(c*w).sum(1);x=np.angle(c*np.conj(m/abs(m))[:,None])*P/2/np.pi
        # one linear polish of start and period
        sw,sx,sxx=w.sum(),(w*tr).sum(),(w*tr*tr).sum();sy=(w*x).sum(1);sxy=(w*tr*x).sum(1);D=sw*sxx-sx**2;b=(sw*sxy-sx*sy)/D;a0=(sxx*sy-sx*sxy)/D;v=(x-a0[:,None]-b[:,None]*tr)**2*w;c2=np.minimum(v,100).sum(1);j=int(c2.argmin());O[i]=c2[j];BP[i]=P+dP[j]+b[j]*P
    j=int(O.argmin());f=max(O[j]/max(len(d)-3,1),1);k0=K[j];in_=(O-O[j])/f<1;pz=np.ptp(z)*1440
    return dict(row=r,P=round(BP[j],6),n=len(d),ns=len(set(Qs)),laps=round(span/o.period,1),k=round(k0,2),klo=round(K[in_].min(),2),khi=round(K[in_].max(),2),chi=round(O[j],1),chi0=round(O[abs(K)<.01][0],1),chineg=round(O[K<-.15].min(),1),chipos=round(O[(K>.25)&(K<3.)].min(),1),err=round(np.median(e)*1440,2),swing=round(pz,2),f=o.f,g=o.g,Porb=o.period)
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]);W=dict(zip(d.row,d.P));G=collections.defaultdict(list)
    for pl,l in(('plan.json','lc'),('plan1.json','lc1')):
        for j in json.load(open(C+pl)):
            if j[0] in W:
                fn=C+l+'/%d-%d-%d.npz'%tuple(j[3:6])
                if os.path.exists(fn): G[fn].append(j[0])
    with Pool(4) as p:
        S=collections.defaultdict(list)
        for v in p.imap_unordered(grab,sorted(G.items(),key=lambda x:-len(x[1]))):
            for r,s,T,y in v: S[r].append((s,T,y))
        for r in S: S[r].sort(key=lambda x:x[0])
        pickle.dump(dict(S),open(sys.argv[2].replace('.csv','.pkl'),'wb'))
        O=[x for x in p.imap_unordered(solve,[(r,v,W[r]) for r,v in S.items()],chunksize=4) if x]
    o=pd.DataFrame(O);o.to_csv(sys.argv[2],index=False);print(len(S),len(o));pd.set_option('display.width',250);print(o.sort_values('f',ascending=False).round(3).head(60).to_string(index=False))
