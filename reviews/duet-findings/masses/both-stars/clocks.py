"""Eclipse clocks of the double-lined rows of sample.csv from QLP light and Gaia's orbit, and which star the deeper eclipse hides ('+' Gaia's primary, '-' its companion), from Gaia's periastron time carried
to the eclipses.  R3513 is set by hand from sector 92, because scattered light spoils sector 42.   Run from the repository root:  python3 reviews/duet-findings/masses/both-stars/clocks.py"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../long-orbits']
import numpy as np,pandas as pd,warnings,json;warnings.filterwarnings('ignore')
import qlp;from multiprocessing import Pool
def M(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
a=pd.read_csv(H+'sample.csv').set_index('row_id');sec=pd.DataFrame([(r,int(s)) for r,v in a.sectors.items() for s in str(v).split()],columns=['row_id','sector'])
def light(r):
    T=[];F=[];S=[]
    for s in sec[sec.row_id==r].sector:
        L=qlp.lc(int(a.tic[r]),int(s))
        if L is None or len(L[0])<200: continue
        t,f=L;f=f/np.median(f);b=np.floor(t*48);n=pd.DataFrame(dict(b=b,t=t,f=f)).groupby('b').agg(t=('t','mean'),f=('f','median')) ;t,f=n.t.values,n.f.values
        w=2*int(1.0*48)+1;g=pd.Series(f).rolling(w,center=True,min_periods=20).quantile(.7).values;k=np.isfinite(g);T.append(t[k]);F.append((f/g)[k]-1);S.append(np.full(k.sum(),s))
    return np.concatenate(T),np.concatenate(F),np.concatenate(S)
def job(r):
    x=a.loc[r];P0=x.P;e=0 if not x.eccentricity==x.eccentricity else x.eccentricity;w=np.radians(x.arg_periastron) if x.arg_periastron==x.arg_periastron else np.pi/2
    try: t,f,s=light(r)
    except Exception as ex: return dict(row_id=r,note=str(ex)[:50])
    sg=1.4826*np.median(np.abs(f-np.median(f)));f=f-np.median(f);dphi=((M(-np.pi/2-w,e)-M(np.pi/2-w,e))/2/np.pi)%1     # star2-behind minus star1-behind
    W=max(.08,.045*P0**.45);best=None;span=np.ptp(t);y=np.clip(f,-1,3*sg)
    for P in P0*(1+np.linspace(-1,1,41)*min(.35*W/span*20/20,3e-3)) if span>60 else [P0]:
        ph=(t/P)%1;nb=int(P/W*3);b=(ph*nb).astype(int);m=np.bincount(b,y,nb);n=np.bincount(b,minlength=nb);sm=m+np.roll(m,1)+np.roll(m,-1);sn=n+np.roll(n,1)+np.roll(n,-1);z=-sm/np.sqrt(np.maximum(sn,1))*(sn>4);i=np.argmax(z)
        if best is None or z[i]>best[0]: best=(z[i],P,(i+.5)/nb)
    z,P,p0=best;ph=(t/P-p0+.5)%1-.5
    def dip(c,win):
        g=np.linspace(c-win,c+win,161);v=[]
        for q in g: k=np.abs((ph-q+.5)%1-.5)*P<W/2;v.append((np.mean(f[k]) if k.sum()>4 else 0,k.sum()))
        v=np.array(v);i=np.argmin(v[:,0]);return g[i],-v[i,0],v[i,1]
    c0,d0,n0=dip(0,W/P);o=dict(row_id=r,P=P,T0=(p0+c0)*P+np.floor(t[0]/P)*P,d0=d0,n0=n0,sg=sg,span=span,W=W,dphi=dphi)
    for nm,q in(('+',dphi),('-',1-dphi)): c,d,n=dip(c0+q,.03+W/P*.5);o.update({'ph'+nm:(c-c0)%1,'d'+nm:d,'n'+nm:n,'pred'+nm:q})
    return o
if __name__=='__main__':
    with Pool(4) as p: R=pd.DataFrame(p.map(job,list(a.index),chunksize=1)).set_index('row_id')
    S=[]
    for r in R.index:
        x=a.loc[r]
        if x.eccentricity!=x.eccentricity: S.append('+');continue
        e,w=x.eccentricity,np.radians(x.arg_periastron);T=(936.875 if x.rel=='DR4' else 389.)+x.t_periastron;P=R.P[r];g=lambda nu:abs(((T+M(nu,e)/2/np.pi*P-R['T0'][r])/P+.5)%1-.5);S.append('+' if g(np.pi/2-w)<g(-np.pi/2-w) else '-')
    R['side']=S;R.loc['R3513',['P','T0','ph+','ph-','W','side']]=[21.6111,3808.185,.589,.589,.18,'-'];R.round(6).to_csv(H+'clocks.csv',lineterminator='\n')
