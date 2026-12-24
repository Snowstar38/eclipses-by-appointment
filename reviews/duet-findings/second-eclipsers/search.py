"""A second eclipsing pair in the light of a catalogue star: box search of what is left once the row's own two eclipses are cut out.
Every row with an epoch and period (host-star tables and the Dec 19 audit), up to four QLP sectors (SAP; the newest, 56-98 first): 30-min bins, own eclipses masked, a running median of 1.2 d taken off, and a box search at 0.3-9 d
(boxes of 1/50-1/6 of the period) in each sector; the sectors' signal-to-noise spectra are averaged with the phase left free, so only the period has to agree. A candidate's fold must dip more than it rises (sinusoids, spots and
pulsations do not) and its period must not be a simple fraction of the row's own.  Writes search.csv.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/search.py [part/parts]   (needs tess-point; about 11,000 files, then 4 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));RT=os.path.join(H,'..','..','..');sys.path.insert(0,os.path.join(H,'..','long-orbits'));import qlp
C=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv')).set_index('row_id')
def ephem():
    E={};J=lambda *a:os.path.join(RT,'reviews',*a)
    for f in sorted(glob.glob(J('2026-1*','host-stars.csv')))+[J('2026-12-19-dr4-fold-review',x) for x in('confirmed-audit.csv','probable-recheck.csv')]:
        for r in pd.read_csv(f,low_memory=False).to_dict('records'):
            try: P,T=float(r.get('period_days',r.get('adopted_period_days'))),float(r.get('epoch_btjd',r.get('adopted_epoch_btjd')))
            except (TypeError,ValueError): continue
            if 'audit' in f or 'recheck.csv' in f:
                if int(r['tic']) in E: continue
            if P>0 and T==T:
                g=lambda k:float(r[k]) if str(r.get(k,'nan')) not in('nan','','None') and str(r.get(k)).replace('.','',1).isdigit() else np.nan
                E[int(r['tic'])]=(P,T,g('duration_h'),g('secondary_phase'))
    return E
def load(tic,secs):
    for s in secs:
        for v in('v01','v02'):
            p=f'{qlp.CACHE}/{tic:016d}_{s}_{v}.fits'
            if os.path.exists(p):
                try: d=fits.open(p)[1].data
                except Exception: continue
                k=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((k&~4096)==0);t,f=t[ok],f[ok]
                if len(t)>300:
                    b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;yield s,np.bincount(b,t)[g]/n[g],(np.bincount(b,f)[g]/n[g])/np.median(f)
                break
def rmed(t,y,ok,w=1.2):
    g=np.arange(t[0],t[-1]+.2,w/8);tu,yu=t[ok],y[ok];a=np.searchsorted(tu,g-w/2);b=np.searchsorted(tu,g+w/2);m=np.array([np.median(yu[i:j]) if j-i>8 else np.nan for i,j in zip(a,b)]);k=np.isfinite(m);return np.interp(t,g[k],m[k]) if k.sum()>1 else np.full(len(t),np.nan)
FR=np.arange(1/9.,1/.3,.0025);NB=50
def mask(t,P,T0,dur,ps):
    h=.65*(dur if dur==dur else np.clip(3.2*P**(1/3),3,16))/24;h=min(h,.12*P);a=np.abs(((t-T0)/P+.5)%1-.5)*P<h
    for q in ([ps] if ps==ps else [.5]): a|=np.abs(((t-T0)/P-q+.5)%1-.5)*P<h*(1.15 if ps==ps else 1.4)
    return a
def bls(t,y):
    n0=len(t);tt=t-t.mean();out=np.empty(len(FR));s=np.std(y);w=[1,2,3,5,8]
    for i,f in enumerate(FR):
        b=((tt*f)%1*NB).astype(int);n=np.bincount(b,minlength=NB).astype(float);v=np.bincount(b,y,minlength=NB);cn,cv=np.cumsum(np.r_[0,n,n[:8]]),np.cumsum(np.r_[0,v,v[:8]]);best=0
        for k in w:
            N=cn[k:k+NB]-cn[:NB];V=cv[k:k+NB]-cv[:NB];best=max(best,np.max(np.where(N>=max(3,.4*n0*k/NB),-V/np.sqrt(np.maximum(N,1)),0)))
        out[i]=best/s
    return out
def one(a):
    rid,tic,P,T0,dur,ps,secs=a;D=[]
    for s,t,f in load(tic,secs):
        ok=~mask(t,P,T0,dur,ps);g=np.diff(t)>.4;ed=np.zeros(len(t),bool)
        for e in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ed|=np.abs(t-e)<.3
        ok&=~ed
        if ok.sum()<250: continue
        y=(f/rmed(t,f,ok)-1)*1e3;ok&=np.isfinite(y);t,y=t[ok],y[ok];sd=1.4826*np.median(np.abs(y-np.median(y)));k=y<4*sd;t,y=t[k],y[k]-np.median(y[k]);y=np.clip(y,-25*sd,None);D.append((s,t,y,sd))
    if not D: return None
    S=np.mean([bls(t,y)-0 for _,t,y,_ in D],0);bg=np.array([np.median(S[max(0,i-60):i+60]) for i in range(0,len(S),20)]);S2=S-np.interp(np.arange(len(S)),np.arange(0,len(S),20),bg);md=1.4826*np.median(np.abs(S2));sde=S2/md;x=sde.copy()
    for m in range(1,9):
        for l in range(1,7): x[np.abs(FR-m/P/l)<.006]=0      # the row's own period and its simple fractions
    i=x.argmax();f=FR[i];dp=[];up=[];wd=[]
    for _,t,y,sd in D:
        g=np.arange(f-.004,f+.004,.0004);v=[]
        for q in g: b=((t*q)%1*40).astype(int);n=np.bincount(b,minlength=40);mu=np.bincount(b,y,minlength=40)/np.maximum(n,1);v.append((n*mu**2).sum())
        q=g[np.argmax(v)];b=((t*q)%1*30).astype(int);mu=np.array([np.median(y[b==j]) if (b==j).sum()>2 else np.nan for j in range(30)]);m0=np.nanmedian(mu);dp.append(m0-np.nanmin(mu));up.append(np.nanmax(mu)-m0);wd.append(np.nansum(mu<m0-.5*(m0-np.nanmin(mu)))/30)
    return dict(row_id=rid,tic=tic,P=P,P2=1/f,sde=sde[i],n_sec=len(D),depth=np.median(dp),rise=np.median(up),ratio=np.median(np.array(dp)/np.maximum(up,1e-3)),width=np.median(wd),noise=np.median([d[3] for d in D]),depths=' '.join(f'{d:.1f}' for d in dp),sectors=' '.join(str(d[0]) for d in D))
def jobs():
    from tess_stars2px import tess_stars2px_function_entry as S2
    E=ephem();q=[(r,int(C.tic[r]),*E[int(C.tic[r])]) for r in C.index if int(C.tic[r]) in E and C.ra_deg[r]==C.ra_deg[r]];i,_,_,sec,*_=S2(np.arange(len(q)),C.ra_deg[[a[0] for a in q]].values,C.dec_deg[[a[0] for a in q]].values);m={}
    for a,b in zip(i,sec):
        if b<=98 and b!=80: m.setdefault(int(a),[]).append(int(b))
    return [(*a,sorted(m.get(k,[]))[-4:]) for k,a in enumerate(q)]
if __name__=='__main__':
    J=jobs();k,n=map(int,(sys.argv[1] if len(sys.argv)>1 else '0/1').split('/'));J=J[k::n];need=[(a[1],s) for a in J for s in a[6] if not glob.glob(f'{qlp.CACHE}/{a[1]:016d}_{s}_*.fits')];print(len(J),'rows,',len(need),'files to fetch',flush=True)
    with ThreadPoolExecutor(64) as p: list(p.map(lambda a:qlp.get(*a),need))
    print('fetched',flush=True)
    with Pool(4) as p: R=[x for x in p.imap(one,J,chunksize=8) if x]
    d=pd.DataFrame(R).round(4);d.to_csv(os.path.join(H,'search.csv' if n==1 else f'part{k}.csv'),index=False);print(len(d),'searched')
