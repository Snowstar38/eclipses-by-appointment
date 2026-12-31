"""Every sector of the stars in candidates.txt: depth of the main eclipse and of the deepest other one, ppt of the star's median light -> histories.csv (series = sector:main/other).
c0, c1: chi2 of a steady depth and of a parabola in time (7% and 0.4 ppt a sector allowed), amp the change over the deepest; C0 C1 AMP the same in the wider aperture.
python3 history.py fetch   cutouts into ~/.cache/duet-tipping (5 min, network)     python3 history.py   (80 s)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,re,warnings,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True)
sys.path[:0]=[H+'../tipping']
import cut as lk,depth as D
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
from multiprocessing import Pool
warnings.simplefilter('ignore');q=D.q
def loc(r): return [(int(q.tic[r]),float(q.ra_deg[r]),float(q.dec_deg[r]),s) for s in range(1,112) if lk.FW.locate(s,q.ra_deg[r],q.dec_deg[r])]
def grp(J):
    with ThreadPoolExecutor(8) as p: return [(j[0],r) for j,r in zip(J,p.map(lk.fetch1,J)) if not r[1] or str(r[1]).startswith('ERR')]
def sect(row,cad=10):
    tic=int(q.tic[row]);L=[]
    for fn in sorted(glob.glob(f'{lk.O}{tic}-*.npz'),key=lambda f:int(re.findall(r'-(\d+)\.',f)[0])):
        s=int(re.findall(r'-(\d+)\.',fn)[0])
        try: a=[lk.lc(fn,q.ra_deg[row],q.dec_deg[row],r=r,cad=cad) for r in(1.6,2.6)]
        except Exception as e: continue
        t=a[0][0];bg=a[0][3];m=np.median(bg);ok=bg<m+6*1.48*np.median(abs(bg-m))+30
        if ok.sum()>100: L.append((s,t[ok],a[0][1][ok],a[1][1][ok]))
    return L
def one(row):
    try:
        P,T0=q.Puse[row],q['T0'][row];T=q['T14'][row];T=T if T==T else 2.4*P**.33;h=float(np.clip(T/48,.015,min(.12*P,1.2)));L=sect(row)
        if len(L)<2: return row,None
        F=np.median([np.median(f) for _,t,f,_ in L]);F2=np.median([np.median(f) for *_,f in L]);G=np.linspace(.08,.92,169);Z=[]
        for s,t,f,_ in L: k=np.median(f)/F;Z.append([D.meas(t,f/np.median(f),P,T0+g*P,h,0)[0]*k for g in G])
        Z=np.array(Z);Z[Z<-1]=np.nan;m=np.nanmean(Z,0);sd=1.48*np.nanmedian(abs(m-np.nanmedian(m)));j=int(np.nanargmax(m));ph=G[j];sn=(m[j]-np.nanmedian(m))/max(sd,1e-6);O=[]
        for s,t,f,f2 in L:
            k,k2=np.median(f)/F,np.median(f2)/F2;a=D.meas(t,f/np.median(f),P,T0,h,min(.1*P,max(.1,1.5*h)));c=D.meas(t,f2/np.median(f2),P,T0,h,min(.1*P,max(.1,1.5*h)));b=D.meas(t,f/np.median(f),P,T0+ph*P,h,min(.03*P,h));O.append([s,round(t.mean(),1)]+[round(1e3*v,2) for v in(a[0]*k,a[3]*k,c[0]*k2,c[3]*k2)]+[int(a[2]),round(1440*a[1])]+[round(1e3*v,2) for v in(b[0]*k,b[3]*k)]+[int(b[2]),round(k,2)])
        return row,dict(ph2=round(float(ph),3),sn2=round(float(sn),1),x=O)
    except Exception as e: return row,None
def test(x):
    """chi2 of a constant against a quadratic in time, depth errors 7% + 0.4 ppt, both apertures"""
    r=[]
    for i in(2,4):
        a=np.array([v for v in x if v[6]>0 and v[i]>-500],float)
        if len(a)<3: return None
        t=(a[:,1]-a[:,1].mean())/1000;y=a[:,i];e=np.hypot(a[:,i+1],.07*np.maximum(y,0)+.4)
        def f(n): A=np.vander(t,n)/e[:,None];c=np.linalg.lstsq(A,y/e,rcond=None)[0];z=y/e-A@c;return z@z,A@c*e
        n=min(3,len(np.unique(np.round(a[:,1]/200))));c0,_=f(1);c1,m=f(n);r+=[c0,c1,(m.max()-m.min())/max(np.percentile(m,90),1e-3),len(a)-n]
    return r
if __name__=='__main__':
    R=[r for r in open(H+'candidates.txt').read().split()]
    if sys.argv[1:]==['fetch']:
        with ProcessPoolExecutor(4) as p: J=[x for y in p.map(loc,R) for x in y]
        with ProcessPoolExecutor(3) as p: print(len(J),'cutouts; failed',[x for y in p.map(grp,[J[i::3] for i in range(3)]) for x in y]);sys.exit()
    with Pool(4) as p: Q=dict(p.imap_unordered(one,R))
    O=[]
    for r in R:
        z=test(Q[r]['x']) if Q.get(r) else None
        if z is None: continue
        O.append((r,int(q.tic[r]),round(q.P[r],5),q.gaia_g_mag[r],q.gaia_orbit_period_d[r],q.gaia_orbit_type[r],len(Q[r]['x']),round(z[0]),round(z[1]),round(z[2],2),round(z[4]),round(z[5]),round(z[6],2),Q[r]['ph2'],Q[r]['sn2'],' '.join(f'{v[0]}:{v[2]:.0f}/{v[8]:.0f}' if v[10]>0 else f'{v[0]}:{v[2]:.0f}/-' for v in Q[r]['x'] if v[6]>0)))
    pd.DataFrame(O,columns='row tic P G gaia_P gaia_type n c0 c1 amp C0 C1 AMP ph2 sn2 series'.split()).to_csv(H+'histories.csv',index=False)
