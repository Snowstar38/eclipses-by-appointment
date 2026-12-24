"""Star-spot rotation periods of the hosts in masses/companions (P under 13 d), sector by sector, on QLP's SAP light (sectors 1-95 but 80): both eclipses cut out,
2-h medians, a line taken out, 0.4 and 0.3 d dropped at the ends of each spacecraft orbit; the Lomb-Scargle peak (0.5-16 d) and the highest of the first three peaks
of the autocorrelation. Writes rotation.csv, one line per star and sector. spin.py chooses and uses them.
Run from the repository root:  python3 reviews/duet-findings/circularisation/spin/rotation.py   (network, about 2 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,math,warnings,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','masses','companions'));warnings.filterwarnings('ignore')
import eclipse_fit as fit,relation as R
from multiprocessing import Pool
D=R.d.set_index('row_id');SEC=pd.read_csv(os.path.join(fit.H,'secondaries.csv')).set_index('row_id')
def phi2(e,w):
    def M(nu): E=2*math.atan2(math.sqrt(1-e)*math.sin(nu/2),math.sqrt(1+e)*math.cos(nu/2));return E-e*math.sin(E)
    return ((M(-math.pi/2-w)-M(math.pi/2-w))/(2*math.pi))%1
def ls(t,y,f):
    a=2*np.pi*np.outer(f,t);c,s=np.cos(a),np.sin(a);y=y-y.mean();n=len(t)
    C=c.mean(1);S=s.mean(1);yc=c@y/n;ys=s@y/n;cc=(c*c).mean(1)-C*C;ss=1-(c*c).mean(1)-S*S;cs=(c*s).mean(1)-C*S;d=cc*ss-cs*cs
    return (ss*yc**2+cc*ys**2-2*cs*yc*ys)/d/np.mean(y*y)
def job(r):
    x=D.loc[r];P,T0,w=x.P,x.T0,x.T14_h/24;e=x.e_use;ph=SEC.sec_phase[r] if r in SEC.index and SEC.sn[r]>5 else phi2(e,math.radians(x.w) if e>0 and x.w==x.w else 0);out=[]
    for s,t,f in fit.load(int(x.tic)):
        d=(t-T0)/P;m=(np.abs(d-np.round(d))*P>.6*w+.02)&(np.abs(d-ph-np.round(d-ph))*P>.7*w+.04);t,f=t[m],f[m]
        if len(t)<500: continue
        b=np.floor(t*12).astype(int);u,i=np.unique(b,return_inverse=True);tt=np.bincount(i,t)/np.bincount(i);o=np.argsort(i,kind='stable');yy=np.array([np.median(z) for z in np.split(f[o],np.cumsum(np.bincount(i))[:-1])])
        # each spacecraft orbit: a line; first and last 0.4 d out
        g=np.r_[0,np.where(np.diff(tt)>.8)[0]+1,len(tt)];T=[];Y=[]
        for a,b_ in zip(g[:-1],g[1:]):
            q,z=tt[a:b_],yy[a:b_]
            if len(q)<40: continue
            k=(q>q[0]+.4)&(q<q[-1]-.3);q,z=q[k],z[k];T.append(q);Y.append(z/np.median(z)-1)
        if not T or np.ptp(np.concatenate(T))<18: continue
        T_,Y_=np.concatenate(T),np.concatenate(Y);sl=np.polyfit(T_,Y_,1);Y_=Y_-np.polyval(sl,T_);k=np.abs(Y_-np.median(Y_))<5*1.4826*np.median(np.abs(Y_-np.median(Y_)))+1e-9;T_,Y_=T_[k],Y_[k]
        fr=np.linspace(1/16,2,900);p=ls(T_-T_.mean(),Y_,fr);i=p.argmax()
        if 0<i<len(fr)-1: dd=(p[i-1]-p[i+1])/(2*(p[i-1]-2*p[i]+p[i+1]));f0=fr[i]+dd*(fr[1]-fr[0])
        else: f0=fr[i]
        # autocorrelation on a grid
        gr=np.arange(T_[0],T_[-1],1/12);yi=np.interp(gr,T_,Y_);gap=np.min(np.abs(gr[:,None]-T_[None,:]),1)>.15;yi[gap]=0;mk=(~gap)*1.;n=len(gr);F=lambda a,b:np.fft.irfft(np.fft.rfft(a,2*n)*np.conj(np.fft.rfft(b,2*n)))[:n]
        ac=F(yi,yi)/np.maximum(F(mk,mk),1);ac/=ac[0];lag=np.arange(n)/12;sm=np.convolve(ac,np.ones(5)/5,'same');pk=[j for j in range(4,int(14*12)) if j<n-1 and sm[j]>sm[j-1] and sm[j]>=sm[j+1] and sm[j]>.15]
        pa=lag[max(pk[:3],key=lambda j:sm[j])] if pk else np.nan;ha=sm[int(round(pa*12))] if pk else np.nan
        out.append(dict(row_id=r,sector=s,P=P,P_ls=1/f0,pow=p[i],amp=2**.5*np.std(Y_)*p[i]**.5,P_acf=pa,h_acf=ha,rms=np.std(Y_)))
    return out
if __name__=='__main__':
    ids=[r for r in D.index if D.P[r]<13]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(40) as p: list(p.map(lambda a:fit.qlp.get(*a),[(int(D.tic[r]),int(s)) for r in ids for s in str(D.secs[r]).split() if s!='nan' and int(s) not in(80,96,97,98)]))
    with Pool(4) as p: z=pd.DataFrame([o for L in p.map(job,ids,chunksize=4) for o in L])
    z=z[z.sector<96];z.round(5).to_csv(os.path.join(H,'rotation.csv'),index=False,lineterminator='\n');print(len(ids),len(z),z.row_id.nunique())
