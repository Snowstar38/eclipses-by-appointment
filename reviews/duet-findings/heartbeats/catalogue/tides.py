"""Tidal light of the catalogue's eccentric eclipsing pairs against the equilibrium tide that Gaia's own orbit asks for.
Shape (Kumar et al. 1995): dF/F = S [1 - 3 sin^2(nu + omega)] / (r/a)^3 for an edge-on orbit, S = (2/3) 1.155 (M2/M1) (R1/a)^3 (the size of the circular ellipsoidal term, linear limb darkening 0.4 and gravity
darkening 0.3 in the TESS band); e, omega and K1 are Gaia's, periastron is counted from the eclipse itself, M1 and R1 from Gaia's magnitude and colour (masses/inverted/hosts.csv), M2 from K1.
Each QLP sector (SAP, 30-min bins, both eclipses cut out) is fitted with a straight line or parabola per TESS orbit, the predicted beaming taken off, a free reflection term (1/r^2 times a Lambert phase) and the tide's shape
times a free factor X (1 = as predicted). X_orb is the X a star with the full tide would return if its true e and omega sit where Gaia's errors allow (12 draws). The same fit with the orbit turned to 14 other phases gives the row's own error from its spots and drifts.
Writes tides.csv; with the argument circular, the same for the near-circular rows (tides-circular.csv).  Run from the repository root:  python3 reviews/duet-findings/heartbeats/catalogue/tides.py   (needs tess-point; downloads about 4,000 files, then about 1 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import brentq
from astropy.io import fits
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__));F=os.path.join(H,'..','..');RT=os.path.join(F,'..','..');sys.path.insert(0,os.path.join(F,'long-orbits'));import qlp
C=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv')).set_index('row_id')
q=pd.read_csv(os.path.join(F,'masses','inverted','hosts.csv'),low_memory=False);don=set(pd.read_csv(os.path.join(F,'masses','donors','donors.csv')).row_id)
CIR='circular' in sys.argv
if CIR: q=q[((q.e<.05)|(q.e<2*q.e_err))&(q.e<.15)&(q.P>2)&(q.side=='A')].copy();q[['e','w','e_err','w_err']]=0.,90.,.0,0.      # control: near-circular rows, read as circular
q=q[((q.e>4*q.e_err)&(q.e>.1)|CIR)&(q.e<.8)&q.K1.notna()&(q.R1<8)&(q.side!='?')&(q.P<45)&~q.row_id.isin(don)].copy()
q['M1']=np.clip(10**(-.1*(q.MG-4.7)),.6,2.5);q['M2']=[brentq(lambda m:m**3/(a+m)**2-b,1e-4,90) for a,b in zip(q.M1,q.fm)];q['aR']=4.2083*((q.M1+q.M2)*q.P**2)**(1/3)/q.R1
q['S']=2/3*1.155*q.M2/q.M1/q.aR**3;q['peak']=2e6*q.S/(1-q.e)**3;q=q[(q.peak>100)&(q.aR*(1-q.e)>2)].reset_index(drop=True)
def anom(M,e):
    E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2)),1-e*np.cos(E)
def mean_at(nu,e): E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return E-e*np.sin(E)
def shapes(M,r,e=None,w=None):
    if e is None: e,w=r.e,r.w
    nu,s=anom(np.mod(M+np.pi,2*np.pi)-np.pi,e);w=np.radians(w);u=nu+w;x=14388/(.7865*r['T']);x=x/(1-np.exp(-x))
    tide=1e6*r.S*(1-3*np.sin(u)**2)/s**3;beam=-1e6*x*r.K1/299792.458*(np.cos(u)+e*np.cos(w));c=np.sin(u)    # star 1 recedes at nu+w=0; companion in front at nu+w=90
    th=np.arccos(np.clip(c,-1,1));return tide,beam,(np.sin(th)+(np.pi-th)*np.cos(th))/np.pi/s**2,u,s
def lcs(tic):
    for p in sorted(glob.glob(f'{qlp.CACHE}/{tic:016d}_*.fits')):
        try: d=fits.open(p)[1].data
        except Exception: continue
        k=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((k&~4096)==0);t,f=t[ok],f[ok]
        if len(t)<300: continue
        b=np.floor(t*48).astype(int);n=np.bincount(b-b[0]);g=n>0;yield int(os.path.basename(p).split('_')[1]),(np.bincount(b-b[0],t)[g]/n[g]),(np.bincount(b-b[0],f)[g]/n[g])/np.median(f)
def one(r):
    e,w=r.e,np.radians(r.w);nuc=(np.pi/2 if r.side=='A' else 1.5*np.pi)-w;Mc=mean_at((nuc+np.pi)%(2*np.pi)-np.pi,e);out=[];g_=np.random.default_rng(int(r.tic)%2**31);DR=[(np.clip(r.e+r.e_err*g_.standard_normal(),.0,.9),r.w+min(r.w_err,90)*g_.standard_normal()) for _ in range(12)]
    for s,t,f in lcs(int(r.tic)):
        M=2*np.pi*(t-r.T0)/r.P+Mc;_,_,_,u,sep=shapes(M,r);z=np.abs(np.cos(u))*sep*r.aR;g=np.diff(t)>.5;seg=np.r_[0,np.cumsum(g)];ed=np.zeros(len(t),bool)
        for a in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ed|=np.abs(t-a)<.25
        ok=(z>2.2)&~ed
        cols=[]
        for k in np.unique(seg):
            i=seg==k;L=np.ptp(t[i]);
            if (i&ok).sum()<60: ok&=~i;continue
            x=np.where(i,(t-t[i].mean())/max(L/2,.1),0);cols+=[i*1.,x]+([x*x*i] if L>5 else [])
        if ok.sum()<120: continue
        N=np.column_stack(cols)
        def fit(M_,data=None):
            td,bm,rf,_,_=shapes(M_,r);A=np.column_stack([N,rf*1e3,td]);y=(f-1)*1e6-bm if data is None else data;k=ok.copy()
            for _ in range(4):
                p,*_=np.linalg.lstsq(A[k],y[k],rcond=None);d=y-A@p;sd=1.4826*np.median(np.abs(d[k]-np.median(d[k])));k=ok&(np.abs(d)<4*sd) if data is None else ok
            B=np.linalg.pinv(A[k].T@A[k]);return p[-1],sd*np.sqrt(B[-1,-1]),sd
        x=fit(M);sy=[]
        for ee,ww in DR:      # light of the orbit Gaia's errors allow, read with Gaia's orbit
            nc=(np.pi/2 if r.side=='A' else 1.5*np.pi)-np.radians(ww);Md=2*np.pi*(t-r.T0)/r.P+mean_at((nc+np.pi)%(2*np.pi)-np.pi,ee);sy.append(fit(M,shapes(Md,r,ee,ww)[0])[0])
        out.append((s,*x,[fit(M+2*np.pi*j/15)[0] for j in range(1,15)],sy))
    if not out: return None
    ns=np.array([o[4] for o in out]);er=np.array([max(1.4826*np.median(np.abs(n)),o[2],1e-6) for n,o in zip(ns,out)]);W=1/er**2;X=np.array([o[1] for o in out]);x=(X*W).sum()/W.sum();nul=(ns*W[:,None]).sum(0)/W.sum()
    return dict(row_id=r.row_id,tic=r.tic,side=r.side,P=r.P,e=e,w=r.w,M1=r.M1,M2=r.M2,aR=r.aR,peak=r.peak,n_sec=len(out),X=x,X_err=max(1.4826*np.median(np.abs(nul)),1/np.sqrt(W.sum())/2),X_orb=np.average(np.array([o[5] for o in out]).mean(1),weights=W),X_orb_sd=np.average(np.array([o[5] for o in out]).std(1),weights=W),X_white=1/np.sqrt(sum(1/o[2]**2 for o in out)),null_max=np.abs(nul).max(),turn3=nul[2],turn7=nul[6],turn12=nul[11],rms=np.median([o[3] for o in out]),sectors=' '.join(str(o[0]) for o in out),Xs=' '.join(f'{v:.2f}' for v in X))
def main():
    from tess_stars2px import tess_stars2px_function_entry as S2
    i,_,_,sec,*_=S2(np.arange(len(q)),C.ra_deg[q.row_id].values,C.dec_deg[q.row_id].values);J={}
    for a,b in zip(i,sec):
        if b<=98 and b not in(80,): J.setdefault(int(a),[]).append(int(b))
    J=[(int(q.tic[a]),b) for a,v in J.items() for b in v[-(5 if CIR else 10):]];print(len(q),'rows,',len(J),'files',flush=True)
    with ThreadPoolExecutor(48) as p: list(p.map(lambda a:qlp.get(*a),J))
    with Pool(4) as p: R=[x for x in p.map(one,[r for _,r in q.iterrows()],chunksize=4) if x]
    pd.DataFrame(R).round(4).to_csv(os.path.join(H,'tides-circular.csv' if CIR else 'tides.csv'),index=False);print(len(R),'rows fitted')
if __name__=='__main__': main()
