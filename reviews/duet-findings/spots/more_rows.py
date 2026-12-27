"""Templates for the rows that timing/light-travel and timing/orbits-turning did not fit: period 3-70 d, primary of 10 ppt or more, T < 13.6.  The primary is found by folding QLP's light on the tabled period; its shape, period and
second eclipse come from timing/light-travel/fit.py (near-circular orbits) or a search of all phases.  Writes more-rows.csv.  Run from the repository root:
python3 reviews/duet-findings/spots/more_rows.py download   (1 min);   python3 reviews/duet-findings/spots/more_rows.py   (2 min)"""
import os,sys,re;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../masses/lopsided',H+'../timing/light-travel']
from tilt import *
from fit import foldfit,secfit,group,events,load
H=os.path.dirname(os.path.abspath(__file__))+'/'
def rows():
    C=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False);num=lambda s:float(np.mean([float(x) for x in re.findall(r'\d+\.?\d*',str(s))[:2]])) if re.search(r'\d',str(s)) else np.nan
    C['d1']=C.primary_depth_ppt.map(num);C['T14']=C.primary_duration_h.map(num);C['tmag']=C.tess_mag.fillna(C.gaia_g_mag-.4);C['P']=pd.to_numeric(C.eclipse_period_d,errors='coerce');have=set(table().row_id)
    return C[~C.row_id.isin(have)&C.P.between(3,70)&((C.d1>10)|C.d1.isna())&(C.tmag<13.6)&C.tic.notna()].drop_duplicates('row_id')
def download():
    from tess_stars2px import tess_stars2px_function_entry as S2;import urllib.request;from concurrent.futures import ThreadPoolExecutor
    d=rows();print(len(d));i,_,_,sec,*_=S2(np.arange(len(d)),d.ra_deg.values,d.dec_deg.values);J=[(int(d.tic.iloc[a]),int(b)) for a,b in zip(i,sec) if b<=98 and b not in(14,15)]
    def get(j):
        tic,s=j;t=f'{tic:016d}'
        for v in(('v02','v01') if 74<=s<=79 else ('v01',)):
            p=f'{CA}/{t}_{s}_{v}.fits'
            if os.path.exists(p): return 1
            try: x=urllib.request.urlopen(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=60).read();open(p+'.tmp','wb').write(x);os.rename(p+'.tmp',p);return 1
            except Exception: pass
        return 0
    with ThreadPoolExecutor(64) as p: print(len(J),sum(p.map(get,J)))
from fit import CA
def flat(t,f):
    """light over a running median of 1.5 d on 30-min bins"""
    b=np.floor(t*48).astype(int);u,i=np.unique(b,return_inverse=True);n=np.bincount(i);x=np.bincount(i,t)/n;y=np.bincount(i,f)/n;s=pd.Series(y).rolling(73,center=True,min_periods=12).median().values;return x,y/s-1
def job(r):
    L=load(int(r.tic))
    if not L: return None
    X=[flat(t,f) for _,t,f,_ in L];x=np.concatenate([a for a,_ in X]);y=np.concatenate([b for _,b in X]);W=r.T14/24 if r.T14==r.T14 and .03<r.T14/24<.2*r.P else .06*r.P**.6;best=None
    for P in r.P*(1+np.linspace(-1,1,41)*min(.25*W/max(np.ptp(x),30),.002)):
        nb=int(np.clip(P/W*3,30,600));k=(((x-x[0])/P%1)*nb).astype(int);n=np.bincount(k,minlength=nb);m=np.bincount(k,y,nb)/np.maximum(n,1);c=m+np.roll(m,1)+np.roll(m,-1);c[(n<2)]=0;j=c.argmin()
        if best is None or c[j]<best[0]: best=(c[j],P,x[0]+(j+.5)/nb*P,nb,m)
    _,P,T0,nb,m=best;p=(W,.25,.2);o=dict(row_id=r.row_id,tic=int(r.tic))
    try:
        for it in range(3):
            ev=events(L,P,T0,0,p[0]*(1.6 if it==0 else 1.05))
            if len(ev)<2: return None
            sh={}
            for s,g in group(ev).items():
                z=[secfit(g,*p,d,False) for d in(np.linspace(-.45,.45,7)*p[0] if it==0 else [0.])];z=[q for q in z if q and q[2]>0]
                if z:
                    q=min(z,key=lambda q:q[4])
                    if q[2]/q[3]>5: sh[s]=q
            if not sh: return None
            ty=np.array([np.mean([e[5] for e in group(ev)[s]]) for s in sh]);d=np.array([q[0] for q in sh.values()]);w=1/np.array([np.hypot(q[1],3e-4) for q in sh.values()])
            p=foldfit(ev,{s:q[0] for s,q in sh.items()},p);b=np.polyfit(ty-T0,d,1,w=w) if len(d)>1 and np.ptp(ty)>60 else [0,np.average(d,weights=w)];P,T0=P*(1+b[0]),T0+b[1]
    except Exception: return None
    D=np.median([q[2] for q in sh.values()]);o.update(P=P,T0=T0,W=p[0],tau=p[1],c=p[2],d_pri=D,sn=max(q[2]/q[3] for q in sh.values()))
    k=(((x-T0)/P)%1);nb=int(np.clip(P/p[0]*3,30,600));j=(k*nb).astype(int);n=np.bincount(j,minlength=nb);m=np.array([np.median(y[j==i]) if n[i]>2 else 0 for i in range(nb)]);c=(m+np.roll(m,1)+np.roll(m,-1))/3;ph=(np.arange(nb)+.5)/nb;c[np.abs((ph+.5)%1-.5)*P<1.3*p[0]]=0;a=c.argmin();s=1.4826*np.median(np.abs(c))
    if c[a]<-6*s and c[a]<-.002:
        try:
            ev=events(L,P,T0,ph[a],p[0]*1.3);z=[q for q in(secfit(ev,*p,d,False) for d in np.linspace(-.4,.4,7)*p[0]) if q and q[2]>0];q=min(z,key=lambda q:q[4])
            if q[2]/q[3]>15: p2=foldfit(ev,{s:q[0] for s in group(ev)},p);q=secfit(ev,*p2,q[0]) or q;o.update(phase=ph[a]+q[0]/P,W2=p2[0],tau2=p2[1],c2=p2[2],d_sec=q[2])
        except Exception: pass
    return o
if __name__=='__main__':
    if sys.argv[1:]==['download']: download();sys.exit()
    d=rows()
    if len(sys.argv)>1: d=d.iloc[::int(sys.argv[1])]
    with Pool(4) as p: R=[x for x in p.imap_unordered(job,[r for _,r in d.iterrows()],chunksize=4) if x]
    a=pd.DataFrame(R).sort_values('row_id');a=a[(a.sn>10)&(a.d_pri>.004)];a.round(7).to_csv(H+'more-rows.csv',index=False,lineterminator='\n');print(len(d),len(a),a.phase.notna().sum())
