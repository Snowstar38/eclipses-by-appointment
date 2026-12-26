"""Periods for the edge-on additions whose tabled period is still Gaia's because no eclipse was seen twice: every QLP sector (30-min bins) is laid on trial periods within 4.5 sigma of Gaia's (3.5 h of drift per step at most), each kind of eclipse on its own timed epoch.
At each trial every window the light covers is asked for the row's own eclipse (depth and length as timed): chi2 with it less chi2 without it, local straight line taken off, errors the scatter of the same box elsewhere in the sector.  A period is kept where at least one more eclipse is found at 8 sigma, over 70% of the tabled depth, and no covered window is empty.
Run from the repository root:  python3 reviews/duet-findings/host-table/gaia_only_periods.py > reviews/duet-findings/host-table/gaia-only-periods-output.txt   (writes gaia-only-periods.csv; needs extra-dips/search_all.py's cache, or fetches the light itself)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,re,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','long-orbits'));import qlp
B='reviews/2026-12-25-edge-on-appointments/';B2='reviews/2026-12-23-long-appointments/';SET=sys.argv[1] if len(sys.argv)>1 else 'rows';SHIFT=float(os.environ.get('SHIFT',0))   # SHIFT: control, trial periods moved by so many times the search's half-width
ev=pd.concat([pd.read_csv(d+'events/events.csv') for d in(B,B2)])
def table():
    """`rows`: counted rows with a Gaia period; `single`: the reviews' stars with one convincing eclipse, not counted.  Positions of the latter from the Gaia ids (to 1 arcmin), period errors from the size of DR4's at that period."""
    a=[pd.read_csv(d+'host-stars.csv').set_index('review_id') for d in(B,B2)];a=pd.concat([x[x.period_status.astype(str).str.contains("period is Gaia's")] for x in a])
    if SET=='rows': return a
    import healpy as hp
    x=pd.concat([pd.read_csv(d+'excluded.csv') for d in(B,B2)]);x=x[x.outcome.astype(str).str.startswith('plausible')].copy();x['ra_deg'],x['dec_deg']=hp.pix2ang(4096,x.gaia_dr4.astype('int64').values>>35,nest=True,lonlat=True)
    g=ev[(ev.used==1)&ev.btjd.notna()].sort_values('snr').drop_duplicates('tic',keep='last').set_index('tic');x['dr4_period_days']=x.gaia_period_days.fillna(x.period_days);x['duration_h']=[x_ if x_==x_ else 6. for x_ in x.duration_h];x['depth_ppt']=[d if d==d else g.depth_ppt.get(t,np.nan) for d,t in zip(x.depth_ppt,x.tic)];x['secondary_depth_ppt']=np.nan;x['period_status']=['+- %.4f d'%max(.003,1.5e-5*p*p) for p in x.dr4_period_days];x.index=['T%d'%t for t in x.tic];return x[~x.index.duplicated()&~x.tic.isin(set(pd.read_csv('catalogue/systems-table.csv',low_memory=False).tic))]
h=table()
def light(tic,ra,de):
    from tess_stars2px import tess_stars2px_function_entry as X
    O=[]
    for s in sorted({int(v) for v in X(0,ra,de)[3] if v<99}):
        L=qlp.lc(tic,s)
        if L is None or len(L[0])<200: continue
        t,f=L;b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>.4*np.median(n[n>0]);O.append((s,np.bincount(b,t)[g]/n[g],np.bincount(b,f)[g]/n[g]/np.median(f)))
    return O
def dip(t,y,c,T):
    """Depth of a box of 0.6 T about c against a line through the shoulders; how much of box and shoulders the light covers."""
    d=np.abs(t-c);i=d<.3*T;o=(d>.55*T)&(d<.55*T+max(.35,.6*T));l=(o&(t<c)).sum();r=(o&(t>c)).sum()
    if i.sum()<max(2,.45*.6*T*48): return np.nan,0
    if min(l,r)<3:
        if max(l,r)<8: return np.nan,0
        return np.median(y[o])-y[i].mean(),1       # one shoulder only
    q=np.polyfit(t[o]-c,y[o],1);return np.polyval(q,0)-y[i].mean(),2
def one(r):
    x=h.loc[r];D=light(int(x.tic),x.ra_deg,x.dec_deg);s=float(re.search(r'\+- ([\d.]+) d',x.period_status).group(1)) if '+-' in str(x.period_status) else .002*x.period_days;G=x.dr4_period_days+SHIFT*9*float(re.search(r'\+- ([\d.]+) d',x.period_status).group(1) if '+-' in str(x.period_status) else .002*x.period_days);K=[]
    e=ev[(ev.tic==x.tic)&ev.btjd.notna()]
    for kd,dep,T in(('reference',x.depth_ppt,x.duration_h),('other',x.secondary_depth_ppt,np.nan)):
        g=e[(e.kind==kd)&(e.used==1)]
        if len(g): a=g.loc[g.snr.idxmax()];K.append((kd,float(a.btjd),float(a.depth_ppt)/1e3,(x.duration_h if T==T else x.duration_h)/24,float(a.sector)))
    if not K and SET=='single' and x.epoch_btjd==x.epoch_btjd: K=[('reference',float(x.epoch_btjd),float(x.depth_ppt)/1e3,x.duration_h/24,0.)]
    if not K or not D: return None
    N={}
    for s_,t,y in D:
        for kd,c,dep,T,_ in K:
            rng=np.random.default_rng(int(s_));v=[dip(t,y,u,T)[0] for u in rng.uniform(t[0],t[-1],80) if all(abs(((u-k[1])/G+.5)%1-.5)*G>2*T for k in K)];v=np.array([q for q in v if q==q]);N[s_,kd]=(np.median(np.abs(v))*1.4826 if len(v)>10 else np.nan)
    best=[]
    base=max(abs(t[-1]-k[1]) for _,t,_ in D for k in K);n0=max(1,base/G);st=min(.03,.06/n0*K[0][3]*24/4)
    for P in np.arange(G-4.5*s,G+4.5*s,st):
        sc=0;hit=[];miss=[]
        for kd,c,dep,T,sec in K:
            for s_,t,y in D:
                for n in range(int(np.floor((t[0]-c)/P)),int(np.ceil((t[-1]-c)/P))+1):
                    if n==0: continue
                    u=c+n*P
                    if not t[0]-.2*T<u<t[-1]+.2*T: continue
                    d,q=dip(t,y,u,T);er=N[s_,kd]
                    if q==0 or er!=er: continue
                    er=np.hypot(er,.1*dep);sc+=(d/er)**2-((d-dep)/er)**2;(hit if d>.7*dep and d/N[s_,kd]>8 and d<1.6*dep else miss if d<.4*dep and dep/N[s_,kd]>6 else []).append((int(s_),kd,round(u,2),round(1e3*d,1)))
        best.append((len(miss)==0 and len(hit)>0,sc,P,hit,miss))
    ok=[b for b in best if b[0]]
    if not ok: return dict(row_id=r,tic=int(x.tic),gaia=G,gaia_err=s,P=np.nan,n_hit=0,hits='',depths=' '.join('%s %.2f %.0f'%(k[0],k[1],1e3*k[2]) for k in K))
    b=max(ok,key=lambda b:b[1]);near=[q[2] for q in ok if q[1]>.6*b[1]];return dict(row_id=r,tic=int(x.tic),gaia=G,gaia_err=s,P=b[2],P_lo=min(near),P_hi=max(near),n_hit=len(b[3]),sigma=(b[2]-G)/s,hits='; '.join('s%d %s %.2f %.0f'%z for z in b[3]),depths=' '.join('%s %.2f %.0f'%(k[0],k[1],1e3*k[2]) for k in K))
if __name__=='__main__':
    R=list(h.index)
    with Pool(4) as p: O=[o for o in p.imap_unordered(one,R,chunksize=1) if o]
    d=pd.DataFrame(O).sort_values('row_id').round(5);d.to_csv(os.path.join(H,'gaia-only-periods.csv' if SET=='rows' else 'single-eclipse-periods.csv'),index=False) if not SHIFT else None;print(len(R),'rows with only a Gaia period;',(d.n_hit>0).sum(),'show another eclipse');print(d[d.n_hit>0].drop(columns=['tic']).to_string(index=False))
