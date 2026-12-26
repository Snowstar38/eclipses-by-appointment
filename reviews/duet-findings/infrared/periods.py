"""Which period?  A long-period row seen by TESS in a few far-apart sectors can have any whole fraction of the gaps between its eclipses as its period.  NEOWISE's exposures of 2013-2024 choose.
For every trial period (differences of two TESS eclipses over whole numbers, 10-130 d) the TESS eclipses must fall on at most two phases and none may be missing where TESS has light; the ones left are ranked by how much a
trapezoid of free depth at those phases (the row's tabled length) improves NEOWISE's light over a constant.  The gain of the best period is set beside that of 400 false epochs (the same clock shifted) and of the runner-up.
Run from the repository root:  python3 reviews/duet-findings/infrared/periods.py R1035 R1437 ...   (fetches what epochs.csv.gz lacks; QLP light from MAST's bucket; adds to periods.csv)"""
import sys,os,io,time,urllib.request,urllib.error,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor;from astropy.io import fits;D=os.path.dirname(os.path.abspath(__file__));B='https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
def get(a):
    tic,s=a;t=f'{tic:016d}'
    for v in('v01','v02'):
        for _ in range(3):
            try: return s,urllib.request.urlopen(f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=30).read()
            except urllib.error.HTTPError: break
            except Exception: time.sleep(.5)
    return s,None
def light(tic):
    """SAP light of every sector over a running upper level, good cadences."""
    O=[]
    with ThreadPoolExecutor(30) as p:
        for s,b in p.map(get,[(tic,s) for s in range(1,99)]):
            if b is None: continue
            d=fits.open(io.BytesIO(b))[1].data;q=np.isfinite(d['SAP_FLUX'])&np.isfinite(d['TIME'])&((d['QUALITY']&0b0001001011111111)==0)
            if q.sum()<200: continue
            t=np.asarray(d['TIME'][q],float);f=np.asarray(d['SAP_FLUX'][q],float);w=int(1.2/np.median(np.diff(t)));j=np.arange(0,len(f),max(w//12,1));g=np.array([np.percentile(f[max(0,i-w):i+w],70) for i in j]);O.append((s,t,1-f/np.interp(np.arange(len(f)),j,g)))
    return O
def events(L,depth,T14):
    """Dips of 0.45-1.6 times the tabled depth, of an eclipse's length, not at the edge of the light."""
    E=[]
    for s,t,y in L:
        i=np.flatnonzero(y>.3*depth)
        if not len(i): continue
        for h in np.split(i,np.flatnonzero(np.diff(t[i])>.15)+1):
            m=np.median(np.sort(y[h])[-max(len(h)//4,1):]);l=t[h[-1]]-t[h[0]]
            if len(h)<3 or not .45*depth<m<1.6*depth or not .2*T14<l<1.6*T14: continue
            c=(t[h]*y[h]).sum()/y[h].sum();a=((t>c-.8*T14)&(t<t[h[0]])).sum();b=((t<c+.8*T14)&(t>t[h[-1]])).sum()
            if a>1 and b>1: E.append((s,c,m))
    return E
def neo(e):
    y=0;w=0
    for k in('w1','w2'): m=e[k+'mpro']-e[k+'mpro'].median();v=1/np.hypot(e[k+'sigmpro'],.012)**2;y=y+(m*v).fillna(0);w=w+v.fillna(0)
    d=1-10**(-.4*y/w);d=d-np.median(d);sd=max(1.48*np.median(np.abs(d)),.008);return e.btjd.values,d.values,sd
def trap(x,T14): return np.clip((T14/2-np.abs(x))/(.3*T14),0,1)
def gain(t,d,sd,P,ph,T14):
    g=0;o=[]
    for c in ph: m=trap(((t-c)/P+.5)%1*P-.5*P,T14);S=(m*m).sum();A=max((m*d).sum()/S,0) if S>.1 else 0;g+=(np.clip(d,-4*sd,None)**2-np.clip(d-A*m,-4*sd,None)**2)[m>0].sum()/sd**2;o.append((A,int((m>.5).sum())))
    return g,o
def solve(E,L,t,d,sd,T14,Pt):
    T=np.array([e[1] for e in E]);C={round(Pt,5):Pt};O=[]
    for i in range(len(T)):
        for j in range(i): x=abs(T[i]-T[j]);[C.setdefault(round(x/n,3),x/n) for n in range(max(1,int(x/130)),int(x/10)+1) if 10<x/n<130]
    for P in C.values():
        ph=[];G=[]
        for x in T:
            for k,c in enumerate(ph):
                if abs(((x-c)/P+.5)%1-.5)*P<.12: G[k].append(x);break
            else: ph.append(x);G.append([x])
            if len(ph)>2: break
        if len(ph)>2: continue
        F=[]                                    # refine: one period, an epoch for each kind
        A=[];y=[]
        for k,g in enumerate(G):
            for x in g: r=np.zeros(3);r[k]=1;r[2]=round((x-ph[k])/P);A.append(r);y.append(x)
        A=np.array(A);use=[k for k in range(3) if np.abs(A[:,k]).sum()>0];z=np.linalg.lstsq(A[:,use],np.array(y),rcond=None)[0]
        if 2 in use: P=z[-1]
        ph=[z[k] for k in range(len(G))];rms=np.std(A[:,use]@z-np.array(y));miss=0;seen=0
        for s,tt,yy in L:
            for c in ph:
                for n in range(int(np.ceil((tt[0]-c)/P)),int(np.floor((tt[-1]-c)/P))+1):
                    x=c+n*P;q=np.abs(tt-x)<.15*T14
                    if q.sum()>=3 and np.abs(tt[q]-x).min()<.05: seen+=1;miss+=np.median(yy[q])<.25*np.median([e[2] for e in E])
        O.append((P,ph,rms,miss,seen))
    R=[]
    for P,ph,rms,miss,seen in O:
        if miss or rms>.06: continue
        g,o=gain(t,d,sd,P,ph,T14);R.append((g,P,ph,rms,seen,o))
    return sorted(R,key=lambda r:-r[0])
if __name__=='__main__':
    import neowise as N;s=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');p=D+'/epochs.csv.gz';e=pd.read_csv(p);need=[r for r in sys.argv[1:] if r not in set(e.row_id)]
    if need: e=pd.concat([e,N.fetch(need,16).round(4)]).drop_duplicates(['row_id','btjd']).sort_values(['row_id','btjd']);e.to_csv(p,index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
    O=[];rng=np.random.default_rng(0)
    for r in sys.argv[1:]:
        f=lambda c:float(pd.to_numeric(s[c][r],errors='coerce'));Pt=f('eclipse_period_d');T14=(f('primary_duration_h') if np.isfinite(f('primary_duration_h')) else 5.5)/24;dp=f('primary_depth_ppt')/1e3;d2=f('secondary_depth_ppt')/1e3;L=light(int(s.tic[r]));E=events(L,dp,T14)
        if np.isfinite(d2) and .3*dp<d2<.6*dp: E=sorted(E+[x for x in events(L,d2,T14) if min([abs(x[1]-y[1]) for y in E] or [9])>.2],key=lambda x:x[1])
        t,d,sd=neo(e[e.row_id==r])
        if len(E)<2: print(r,'too few TESS eclipses',len(E));continue
        R=solve(E,L,t,d,sd,T14,Pt)
        if not R: print(r,'no period fits TESS:',' '.join(f's{a}:{b:.2f}({1e3*c:.0f})' for a,b,c in E));continue
        g,P,ph,rms,seen,o=R[0];nul=np.array([gain(t,d,sd,P,[c+x for c in ph],T14)[0] for x in rng.uniform(.03,.97,400)*P]);tab=min(R,key=lambda q:abs(q[1]-Pt));two=[q for q in R[1:] if abs(q[1]-P)>.02];dips=(d>max(5*sd,.35*dp)).sum();inn=sum(((np.abs(((t-c)/P+.5)%1-.5)*P<.55*T14)&(d>max(5*sd,.35*dp))).sum() for c in ph)
        O.append(dict(row_id=r,P_table=Pt,P=round(P,5),t1=round(ph[0],3),t2=round(ph[1],3) if len(ph)>1 else np.nan,n_tess=len(E),rms_d=round(rms,4),periods_left=len(R),gain=round(g,1),false_max=round(nul.max(),1),gain_table=round(tab[0],1) if abs(tab[1]-Pt)<.02 else np.nan,P_second=round(two[0][1],4) if two else np.nan,gain_second=round(two[0][0],1) if two else np.nan,depths=' '.join(f'{1e3*a:.0f}({n})' for a,n in o),dips=dips,dips_inside=inn));q=O[-1];print(' '.join(f'{k}={v}' for k,v in q.items()),flush=True)
    f=D+'/periods.csv';o=pd.DataFrame(O)
    if os.path.exists(f): o=pd.concat([pd.read_csv(f),o]).drop_duplicates('row_id',keep='last')
    if len(o): o.sort_values('row_id').to_csv(f,index=False,lineterminator='\n')
