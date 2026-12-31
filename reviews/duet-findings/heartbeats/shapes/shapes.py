"""Eclipsing stars whose light between eclipses has the shape of a tide on a stretched orbit: e and omega from that shape alone, against Gaia's velocities.
stars.csv: rows of masses/beaming/sweep-all.csv with a third harmonic. First 162: P 1.3-14 d, G < 12.6, third over 0.35 ppt, 0.45 of the second and 0.35 of the first; the rest: P 1.3-20 d, over 0.5 ppt, 0.4 and 0.3.
python3 shapes.py fetch   up to 4 sectors a star into ~/.cache/duet-tipping (network)     python3 shapes.py   -> shapes.csv, folds.csv, output.txt (4 min)
omega is that of the star eclipsed at T0. Fit: tide (Kumar), one sine for beaming, one for reflected light, a term in 1/r^3, and a dip at the second eclipse the orbit asks for."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../triples/changers']
import history as h
from multiprocessing import Pool
S=pd.read_csv(H+'stars.csv').set_index('row')
def true(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(40): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def mean(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def shape(x,e,w):
    M0=mean(np.pi/2-w,e);nu=true(2*np.pi*x+M0,e);r3=((1+e*np.cos(nu))/(1-e*e))**3
    return r3*(1-3*np.sin(nu+w)**2),r3,((mean(-np.pi/2-w,e)-M0)/(2*np.pi)+.5)%1-.5
def fold(r,L,n=200):
    P,T0=S.P[r],S['T0'][r];T=h.q['T14'][r];T=T if T==T else 2.4*P**.33;w0=min(.62*T/24+.02,.13*P);X=[];Y=[]
    for s,t,f,_ in L:
        f=1e3*f/np.median(f);ph=((t-T0)/P+.5)%1-.5;k=abs(ph)*P>w0;seg=np.r_[0,np.flatnonzero(np.diff(t)>.4)+1,len(t)];B=[]
        for a,b in zip(seg[:-1],seg[1:]):
            if b-a>24: x=np.zeros((len(t),3));z=(t[a:b]-t[a:b].mean())/6;x[a:b]=np.c_[z**0,z,z*z];B.append(x)
        N=min(12,int(P/.3));V=np.hstack(B+[g(2*np.pi*j*ph)[:,None] for j in range(1,N+1) for g in(np.cos,np.sin)]);n0=3*len(B);w=k&V[:,:n0].any(1)
        for _ in range(4): c=np.linalg.lstsq(V[w],f[w],rcond=None)[0];q=f-V@c;sd=1.48*np.median(abs(q[w]));w=w&(abs(q)<4.5*sd)
        X.append(ph[w]);Y.append((f-V[:,:n0]@c[:n0])[w])
    X,Y=map(np.concatenate,(X,Y));b=np.floor((X+.5)*n).astype(int);u=np.array([j for j in range(n) if (b==j).sum()>2]);m=[Y[b==j] for j in u]
    return (u+.5)/n-.5,np.array([np.median(v) for v in m]),np.array([1.85*np.median(abs(v-np.median(v)))/np.sqrt(len(v))+.02 for v in m]),w0/P
def solve(V,y,s): c=np.linalg.lstsq(V/s[:,None],y/s,rcond=None)[0];z=(y-V@c)/s;return z@z,c
def cols(x,e,w,hw):
    m,r3,p2=shape(x,e,w);d=abs((x-p2+.5)%1-.5);V=[np.ones(len(x)),m,np.cos(2*np.pi*x),np.sin(2*np.pi*x)]+([r3] if e else []);dip=-np.clip(1-d/hw,0,1)
    return np.array(V+([dip] if (dip<0).sum()>1 else [])).T,p2
def fit(x,y,s,hw,E=np.arange(0,.8,.02),W=np.arange(0,360,6)):
    best=(1e99,)
    for e in E:
        for w in(W if e else [90]):
            V,p2=cols(x,e,np.radians(w),hw);z,c=solve(V,y,s)
            if c[1]>0 and (V.shape[1]<6 or c[-1]>-.5) and z<best[0]: best=(z,e,w,c,p2)
    return best
def one(r):
    try:
        L=h.sect(r,cad=30)
        if len(L)<2: return None
        x,y,s,hw=fold(r,L);tot=solve(np.ones((len(x),1)),y,s)[0];b=fit(x,y,s,hw)
        z,e,w,c,p2=fit(x,y,s,hw,np.clip(b[1]+np.arange(-.02,.021,.005),0,.85),b[2]+np.arange(-6,6.1,1));z0=solve(cols(x,0,np.pi/2,hw)[0],y,s)[0]
        half=[fit(*fold(r,k),E=np.arange(0,.8,.02))[1:3] for k in(L[::2],L[1::2])];V=cols(x,e,np.radians(w),hw)[0]
        F=dict(row=r,x=x.round(4),y=y.round(2),fit=(V@c).round(2));t=V[:,1]*c[1]
        return dict(row=r,sectors=' '.join(str(v[0]) for v in L),bins=len(x),share=round(1-z/tot,3),share_round=round(1-z0/tot,3),e=round(e,3),w=round(w%360),e1=round(half[0][0],2),w1=half[0][1],e2=round(half[1][0],2),w2=half[1][1],tide_ppt=round(np.ptp(t),2),beam=round(c[3],2),refl=round(-c[2],2),second=round(p2,3),second_ppt=round(c[-1],2) if len(c)==6 else np.nan),F
    except Exception as ex: return dict(row=r,sectors='ERR '+repr(ex)[:60]),None
if __name__=='__main__':
    R=[a for a in sys.argv[1:] if a!='fetch'] or list(S.index)
    if 'fetch' in sys.argv:
        from concurrent.futures import ThreadPoolExecutor
        J=[L[i] for L in map(h.loc,R) if len(L)>1 for i in sorted(set(np.linspace(0,len(L)-1,min(len(L),4)).round().astype(int)))]
        with ThreadPoolExecutor(32) as p: print(len(J),'cutouts',len(list(p.map(h.lk.fetch1,J))));sys.exit()
    with Pool(4) as p: O=[v for v in p.imap_unordered(one,R,chunksize=1) if v]
    d=pd.DataFrame([v[0] for v in O]).merge(S.reset_index(),on='row').sort_values('share',ascending=False)
    if len(R)<len(S): print(d.to_string());sys.exit()
    d.to_csv(H+'shapes.csv',index=False);pd.concat([pd.DataFrame(v[1]) for v in O if v[1]]).to_csv(H+'folds.csv.gz',index=False)
