"""The 76 stars that the December 25 and 26 reviews hold as unsettled ("held" in excluded.csv): SPHEREx, NEOWISE and ZTF asked for the period of the 48 with one timed dip of 20 ppt or more.
Every period within three generous errors of Gaia's (0.6% at 100 d, growing with period) is tried with TESS's own dip as the epoch; the control moves that epoch to 16 other places in the orbit.
Steps, from the repository root (python3 reviews/duet-findings/spherex/held_stars.py <step>):
  stars            held-stars.csv, with their Gaia DR3 rows
  ztf | spherex | wise K     their light, into ~/.cache/duet-held (K = 0..3)
  solve            held-periods.csv
  tess             QLP's light at the eclipses that the periods below put in its sectors"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
D=os.path.dirname(os.path.abspath(__file__));C=os.path.expanduser('~/.cache/duet-held/');os.makedirs(C,exist_ok=True);sys.path[:0]=[D,D+'/../infrared',D+'/../ztf',D+'/../long-orbits'];F=D+'/held-stars.csv'
def stars():
    import gaia_rows as GR;x=pd.concat([pd.read_csv(f'reviews/{b}/excluded.csv') for b in('2026-12-25-edge-on-appointments','2026-12-26-wide-appointments')]);x=x[x.outcome.str.startswith('held')]
    GR.COL=['source_id','ra','dec','pmra','pmdec','parallax','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag'];g=GR.fetch(list(x.gaia_dr4.astype('int64')),12).set_index('source_id')
    x[['tic','gaia_dr4','period_days','gaia_period_days','epoch_btjd','depth_ppt','duration_h']].join(g,on='gaia_dr4').to_csv(F,index=False,lineterminator='\n')
def places():
    d=pd.read_csv(F);k=10/3.6e6;d['ra_deg']=d.ra+d.pmra.fillna(0)*k/np.cos(np.radians(d.dec));d['dec_deg']=d.dec+d.pmdec.fillna(0)*k;d.index='T'+d.tic.astype(str);return d
def light(k,i=0):
    d=places()
    if k=='ztf': import ztf_fast as Z;Z.OUT=C;Z.fetch(d.assign(source_id=d.gaia_dr4),'ztf',2)
    elif k=='wise': import neowise;neowise.fetch(list(d.index)[int(i)::4],6,d).to_csv(C+f'wise-{i}.csv',index=False)
    else:
        import spherex as S;E=[]
        for r,q in d.iterrows(): e=S.exposures(q.ra_deg,q.dec_deg);e=e.sample(min(len(e),1500),random_state=1);e.insert(0,'row_id',r);e['ra']=q.ra_deg;e['dec']=q.dec_deg;E.append(e)
        S.measure(pd.concat(E),4).drop(columns=['key','ra','dec','x','y','mjd']).to_parquet(C+'spherex.parquet')
def load():
    global d,Z,W,R,Q,search;import depths as Q
    src=open(D+'/single_eclipses.py').read();n={'np':np};exec('def search'+src.split('def search')[1].split('def solve')[0],n);search=n['search']   # the same search as for the catalogue's one-eclipse rows
    d=pd.read_csv(F);d=d[(d.depth_ppt>=20)&(d.gaia_period_days<2000)&d.duration_h.notna()].set_index('tic');Z=pd.read_parquet(C+'ztf-000.parquet');W=pd.concat([pd.read_csv(f) for f in glob.glob(C+'wise-*.csv')]).drop_duplicates();R=pd.read_parquet(C+'spherex.parquet');R=R[R.a2.notna()&(R.worst<.5)&(R.cx.abs()<.8)&(R.cy.abs()<.8)].reset_index(drop=True);R['corr']=1.
def survey(t):
    r=f'T{t}';A=[]
    g=R[R.row_id==r].copy()
    if len(g)>20: g['out']=True;z=Q.star(g);s=np.maximum(z.sc.values,.012)*np.sqrt(1+1/z.neff.clip(1).values);k=(z.neff.values>2)&(z.sc.values<.1);A.append(('spherex',g.t.values[k],1-np.exp(z.r.values[k]),s[k]))
    w=W[W.row_id==r]
    if len(w):
        y,v=0,0
        for b in('w1','w2'): m=w[b+'mpro']-w[b+'mpro'].median();u=(1/np.hypot(w[b+'sigmpro'],.01)**2).where(m.notna(),0).fillna(0);y=y+(m*u).fillna(0);v=v+u
        y=1-10**(-.4*(y/v));y=(y-y.median()).values;s=np.maximum((1/np.sqrt(v)).values,1.4826*np.nanmedian(np.abs(y)));k=np.isfinite(y)&np.isfinite(s);A.append(('neowise',w.btjd.values[k],y[k],s[k]))
    q=Z[Z.source_id==d.gaia_dr4[t]]
    for _,q in q.groupby('obj'):
        if len(q)>24: y=1-10**(-.4*(q.mag.astype(float)-q.mag.median()));A.append(('ztf',q.t.values,y.values,np.full(len(q),max(1.4826*np.median(np.abs(y)),.006))))
    return A
def hits(A,P,T0,Th,dep):
    H,M=set(),set()
    for nm,t,y,s in A:
        n=np.round((t-T0)/P);x=np.abs(t-T0-n*P)/Th
        for v in np.unique(n[x<.4]):
            if v==0: continue
            m=(x<.4)&(n==v);w=1/s[m]**2;o=np.sum(w*y[m])/w.sum();e=w.sum()**-.5
            if dep<3*e: continue
            if o>.5*dep and o>3.5*e: H.add(f'{nm[0]}{int(v)}')
            elif o<.35*dep: M.add(f'{nm[0]}{int(v)}')
    return H,M-H
def solve(t):
    q=d.loc[t];A=[a for a in survey(t) if len(a[1])]
    if not A: return dict(tic=t)
    P0=q.gaia_period_days;Th=min(q.duration_h,60)/24;er=max(.006*P0*(P0/100)**.5,.02);T0=q.epoch_btjd;dep=q.depth_ppt/1e3;span=max(np.abs(x-T0).max() for _,x,_,_ in A);step=Th/8/(span/P0);P=np.arange(P0-3*er,P0+3*er,step);P=P if len(P)<20000 else np.linspace(P[0],P[-1],20000)
    v,i,a,c,G,s=search(A,P,T0,Th,dep,[(a,c) for a in(.7,1,1.25) for c in(.9,1.1)]);near=np.abs(P-P[i])<3*Th/(span/P0);two=s[~near].max();ctl=max(search(A,P,T0+f*P0,Th,dep,[(a,c)])[0] for f in np.linspace(.08,.92,16));H,M=hits(A,P[i],T0,Th*c,dep*a)
    good=P[(s>v-4)&(np.abs(P-P[i])<2*Th/(span/P0))];return dict(tic=t,G=q.phot_g_mean_mag,gaia=P0,span=3*er,P=P[i],P_err=max(np.ptp(good)/2,step/2),gain=v,second=two,control=ctl,depth=dep*a,others=' '.join(sorted(H)),empty=len(M),images=sum(len(x) for _,x,_,_ in A))
KEEP={8362579:[117.0064],430286011:[92.7014],274454618:[126.7965],184941817:[130.1599],273934002:[28.6413],407136870:[85.3589],224421259:[86.9004],316313621:[90.9086],18504749:[37.7772],90509331:[153.4002],99233805:[89.8074],313759885:[77.6835],285139759:[249.4238],375743700:[38.2291,740.585/19,740.585/19.5,740.585/20],26395031:[56.618,57.2323]}
def tone(t):
    q=d.loc[t];L=G.light(int(t),q.ra,q.dec);Th=q.duration_h/24;O=[f'== TIC {t} gaia {q.gaia_period_days:.4f} depth {q.depth_ppt} T {q.duration_h} h, sectors {[s for s,_,_ in L]}']
    for P in KEEP[t]:
        for s,x,y in L:
            for n in range(int(np.floor((x[0]-q.epoch_btjd)/P)),int(np.ceil((x[-1]-q.epoch_btjd)/P))+1):
                c=q.epoch_btjd+n*P;w=np.arange(-.02*P*0-1.,1.01,Th/6);D=[(G.dip(x,y,c+u,Th)) for u in w];v,cov=G.dip(x,y,c,Th)
                if cov or any(z[1] for z in D): b=max([(z[0],u) for z,u in zip(D,w) if z[1]==2] or [(np.nan,0)]);O.append(f'   P {P:.4f} s{s} n{n} at {c:.2f}: dip {1e3*v:.1f} (cover {cov}); best within 1 d {1e3*b[0]:.1f} at {b[1]:+.2f}')
    return '\n'.join(O)
def tess():
    global G,d;sys.argv=['x'];sys.path[:0]=[D+'/../'+q for q in('host-table','timing','ffi-pixels','novelty','triples')];import gaia_only_periods as G;d=pd.read_csv(F).set_index('tic')
    with ProcessPoolExecutor(4) as ex: print('\n'.join(ex.map(tone,KEEP)))
if __name__=='__main__':
    k=sys.argv[1]
    if k=='stars': stars()
    elif k=='tess': tess()
    elif k!='solve': light(*sys.argv[1:3])
    else:
        load()
        with ProcessPoolExecutor(3) as ex: z=pd.DataFrame(list(ex.map(solve,d.index))).dropna(subset=['P']).sort_values('gain',ascending=False)
        z.round(5).to_csv(D+'/held-periods.csv',index=False,lineterminator='\n');pd.set_option('display.width',250);print(z.round(4).to_string(index=False))
