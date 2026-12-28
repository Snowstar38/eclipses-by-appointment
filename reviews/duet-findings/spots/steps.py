"""Do spins on stretched orbits come in steps?  Spin period over orbital period of red giants (ZTF, months) and of the catalogue's eclipsing pairs (TESS, days), tested on stars that no band was drawn on.
Sets: G1 the 105 giants of faint-giants/giant-spins.csv (35 drew the bands, 57 found them again); G2 6,654 more giants of 9-45 Rsun with orbits of 20-600 d; G3 2,114 smaller ones (2.5-9 Rsun, under 220 d); G4 1,080 more of these, with partners a little further off or e 0.12-0.2;
P1 the pairs of rotation.csv with e over 0.2, spins measured again on a fine grid; P2 297 pairs that rotation.csv lacks; P3 794 pairs of the main search that do not eclipse (20-60 d).
G2, G3, G4, P2 and P3 were opened after the tests were written down (steps-sealed.md).
Steps, from the repository root (python3 reviews/duet-findings/spots/steps.py <step>):
  light G2|G3|G4   ZTF into ~/.cache/duet-ztf-giants (20 min, 10 min);  waves   their waves as giant_spins.py reads them: steps-giants-waves.csv.gz (20 min)
  pairs         QLP light and fine periods: steps-pairs-waves.csv (5 min);  stats   steps.csv, steps-output.txt (1 min);  show   steps.png
inertial.py works out where theory puts the steps."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,io,contextlib,warnings,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__))+'/';F=H+'../faint-giants/';sys.path[:0]=[H,F,H+'../ztf'];R=H+'../../../';QC=os.path.expanduser('~/.cache/long-orbits-qlp')
import giant_spins as G
GW=H+'steps-giants-waves.csv.gz';PW=H+'steps-pairs-waves.csv';SB=dict(index=False,lineterminator='\n')
def giants(which):
    d,_,_=G.N.table();d=d[~d.index.duplicated()];w=pd.read_csv(F+'giant-waves.csv.gz').source_id;d=d[d.solution_type.str.contains('SB1')&(d.dec>-29)&~d.index.isin(w)&(d.eccentricity>4*d.eccentricity_error)&d.R.between(2.5,45)];x=d.R/(G.N.orb(1.2,d,d.eccentricity)*(1-d.eccentricity));y=d.eccentricity>.2
    g2=y&d.R.between(9,45)&d.period.between(20,600);g3=y&d.R.between(2.5,9)&d.period.between(20,220)&(x>.09)&~g2
    return d[dict(G2=g2,G3=g3,G4=~g2&~g3&(d.R<9)&((y&d.period.between(15,220)&(x>.06))|(d.eccentricity.between(.12,.2)&d.period.between(20,220)&(x>.09))))[which]]
def light(which):
    import ztf_fast as Z;n=giants(which);print(len(n));Z.fetch(n.sort_values('ra').reset_index()[['source_id','ra','dec']],dict(G2='gn',G3='gs',G4='gu')[which],4)
def waves():
    O=[]
    for tag,s in(('gn','G2'),('gs','G3'),('gu','G4')):
        for z in sorted(glob.glob(G.D.C+tag+'*.parquet')):
            J=[(int(i),q) for i,q in pd.read_parquet(z).groupby('source_id')]
            with ProcessPoolExecutor(4) as ex: O+=[dict(r,set=s) for r in ex.map(G.one,J,chunksize=8) if r]
            print(z[-14:],len(O),flush=True)
    pd.DataFrame(O).drop_duplicates('source_id').sort_values('source_id').round(5).to_csv(GW,compression=dict(method='gzip',mtime=0),**SB)
def pool():
    """row_id, tic, ra, dec, P, T0, W, e, e error, set"""
    c=pd.read_csv(R+'catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');num=lambda x:pd.to_numeric(x,errors='coerce');c['tic']=num(c.tic);r=pd.read_csv(H+'rotation.csv').drop_duplicates('row_id').set_index('row_id');s=pd.read_csv(H+'../masses/inverted/sides.csv').drop_duplicates('row_id').set_index('row_id');E={};T={}
    for f in sorted(glob.glob(R+'reviews/2026-12-*/orbits/orbit-inputs.csv')): d=pd.read_csv(f);E.update({int(t):(e,x) for t,e,x in zip(d.tic,d.eccentricity,d.eccentricity_error)})
    for f in sorted(glob.glob(R+'reviews/2026-1*/host-stars.csv')):
        d=pd.read_csv(f,low_memory=False);k=[x for x in d if x.endswith('epoch_btjd')]
        if k and 'tic' in d: T.update({int(t):e for t,e in zip(num(d.tic),num(d[k[0]])) if e==e and t==t})
    rv=pd.read_csv(R+'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv',low_memory=False).drop_duplicates('review_id').set_index('review_id');c['ra'],c['dec'],c['P'],c['W']=num(c.ra_deg),num(c.dec_deg),num(c.eclipse_period_d),num(c.primary_duration_h).fillna(6)/24
    a=c[c.index.isin(r.index)].copy();a['e']=s.e.reindex(a.index).fillna(num(a.gaia_eccentricity));a['ee']=s.e_err.reindex(a.index);a['P']=r.P.reindex(a.index);a=a[(a.P<45)&(a.e>.15)&(a.ee.isna()|(a.e>3*a.ee))].assign(set='P1',T0=np.nan)
    b=c[~c.index.isin(r.index)].copy();t=b.tic.fillna(0).astype(int);g=[E.get(x,(np.nan,np.nan)) for x in t];b['e']=num(b.gaia_eccentricity).fillna(s.e.reindex(b.index)).fillna(pd.Series([x[0] for x in g],b.index));b['ee']=s.e_err.reindex(b.index).fillna(pd.Series([x[1] for x in g],b.index)).fillna(rv.eccentricity_error.reindex(b.index));b['T0']=[T.get(x,np.nan) for x in t];b=b[(b.e>.2)&b.P.between(2.5,40)&~(b.e<=4*b.ee)].assign(set='P2')
    m=pd.read_csv(R+'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv').drop_duplicates('tic');m=m[~m.tic.isin(set(c.tic))&(m.eccentricity>.2)&(m.eccentricity>4*m.eccentricity_error)&m.period.between(2.5,40)&(m.period*(1-m.eccentricity)**1.5<14)&(m.bp_rp>.65)];m=pd.DataFrame(dict(tic=m.tic,ra=m.ra,dec=m.dec,P=m.period,T0=np.nan,W=0.,e=m.eccentricity,ee=m.eccentricity_error,set='P3')).set_index('T'+m.tic.astype(str));m.index.name='row_id'
    return pd.concat([x[['tic','ra','dec','P','T0','W','e','ee','set']] for x in(a,b,m)]).dropna(subset=['tic','ra'])
def get(j):
    import urllib.request;tic,s=j;t=f'{tic:016d}'
    for v in(('v02','v01') if 74<=s<=79 else ('v01',)):
        p=f'{QC}/{t}_{s}_{v}.fits'
        if os.path.exists(p): return
        try: x=urllib.request.urlopen(f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[:4]}/{t[4:8]}/{t[8:12]}/{t[12:]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits',timeout=60).read();open(p,'wb').write(x);return
        except Exception: pass
def fine(r):
    """the period that two harmonics fit best over all sectors, each counting alike, on a grid of 0.6%; how many sectors find it on their own"""
    import waves as W;PG=np.exp(np.arange(np.log(.5),np.log(16),.006));L=W.load(int(r.tic));S=W.prep(L,r) if L else []
    if not S: return
    S=S if len(S)<=10 else [S[i] for i in np.linspace(0,len(S)-1,10).astype(int)];p=np.zeros(len(PG));own=[]
    for s,g in S: d,v=W.power(g,PG);p+=d/v;own.append(PG[(d/v).argmax()])
    i=p.argmax();P0=PG[i]
    if 0<i<len(PG)-1: x=p[i-1:i+2];P0*=np.exp(.003*(x[0]-x[2])/(x[0]-2*x[1]+x[2]))
    g_=P0*np.linspace(.9,1.1,41);q=[]
    for s,g in S: d,v=W.power(g,g_);q.append(d.max()/v)
    return dict(row_id=r.row_id,set=r.set,P=r.P,e=r.e,e_error=r.ee,Prot=P0,quality=np.median(q),sectors=len(S),agree=np.mean(abs(np.log(np.array(own)/P0))<.1))
def pairs():
    from tess_stars2px import tess_stars2px_function_entry as X;from rows import table;os.makedirs(QC,exist_ok=True);q=pool().reset_index();i,_,_,sec,*_=X(np.arange(len(q)),q.ra.values,q.dec.values);J={}
    for a,b in zip(i,sec):
        if b<=98: J.setdefault(int(a),[]).append(int(b))
    J=[(int(q.tic[a]),b) for a,L in J.items() for b in(L if q.set[a]=='P1' or len(L)<=8 else [L[k] for k in np.linspace(0,len(L)-1,8).astype(int)])];print(len(q),'stars',len(J),'sectors',flush=True)
    with ThreadPoolExecutor(48) as p: list(p.map(get,J))
    t=table();t=t[t.row_id.isin(q.row_id[q.set=='P1'])].merge(q[['row_id','set','e','ee']],on='row_id');n=q[q.set!='P1'].copy();n['W']=n.W.where(n['T0'].notna(),0);n['T0']=n['T0'].fillna(0);n['W2']=n.W;n['phase']=.5
    with ProcessPoolExecutor(4) as p: O=[x for x in p.map(fine,[r for _,r in pd.concat([t,n]).iterrows()],chunksize=4) if x]
    pd.DataFrame(O).round(5).to_csv(PW,**SB);print(len(O))
# --- the tests
GX=np.linspace(np.log(.28),np.log(1.2),3000);hole=lambda v:np.minimum.reduce([abs(v*m-1) for m in(1,2,3)])<.03
def inside(v): v=np.asarray(v,float);return v[(v>.28)&(v<1.2)&~hole(v)]
def draws(v,r,n=2000,s=.15):
    """as many ratios from the same distribution blurred by 15% and drawn in again to its own width (errata's correction), with the tide's and the orbit's own periods cut out alike"""
    O=np.empty((n,len(v)));x=np.log(v);m,w=x.mean(),x.std();f=w/np.hypot(w,s)
    for i in range(n):
        c=[]
        while len(c)<len(v): c=np.r_[c,inside(np.exp(m+f*(r.choice(x,4*len(v)+8)-m+r.normal(0,s,4*len(v)+8))))]
        O[i]=c[:len(v)]
    return O
def dens(x,h): d=np.exp(-.5*((GX[:,None]-x)/h)**2).sum(1);return d/d.sum()/(GX[1]-GX[0])
def sets():
    o=pd.read_csv(F+'giant-spins.csv');o=o.assign(set='G1',wave_d=o.wave)[['source_id','set','period','eccentricity','wave_d','ratio','R','later']];d,_,_=G.N.table();d=d[~d.index.duplicated()];w=pd.read_csv(GW).set_index('source_id').join(d[['period','eccentricity','eccentricity_error','R']]);w['ratio']=w.wave/w.period
    print(len(pd.read_csv(F+'giant-waves.csv.gz')),'giants read before;',*[f'{s} {n}' for s,n in w.set.value_counts().items()])
    k=w[(w.share>.15)&(w.next_share<.6*w.share)&((w.peak_g/w.wave-1).abs()<.05)&((w.peak_r/w.wave-1).abs()<.05)&~w.wave.between(28.6,30.6)&(w.wave<300)&~hole(w.ratio.values)].reset_index();g=pd.concat([o,k.assign(wave_d=k.wave,later=True)[['source_id','set','period','eccentricity','wave_d','ratio','R','later']]]).rename(columns=dict(source_id='star'))
    p=pd.read_csv(PW);p['ratio']=p.Prot/p.P;a=pd.read_csv(H+'rotation.csv').drop_duplicates('row_id').set_index('row_id').amplitude;x=pd.read_csv(H+'other-star.csv').row_id
    p=p[(p.quality>.6)&(p.sectors>1)&(p.agree>=.5)&(p.Prot<12)&(p.e>.2)&~p.row_id.isin(x)&~((p.set=='P1')&~(p.e>4*p.e_error))];p=p.rename(columns=dict(row_id='star',P='period',e='eccentricity',Prot='wave_d'))[['star','set','period','eccentricity','wave_d','ratio']];return pd.concat([g,p])
def say(name,v,r,first=None):
    v=inside(v);D=draws(v,r)
    if first is None: S=None
    else: x=np.log(inside(first));S=np.log(dens(x,.035)/dens(x,.15)+.05)
    T=[('in the five bands of the first 35',lambda q:sum(((q>a)&(q<b)) for a,b in G.BANDS).sum(-1),1),('within 4.5% of 0.635 or 0.878',lambda q:((abs(np.log(q/.635))<.045)|(abs(np.log(q/.878))<.045)).sum(-1),1),('between 0.69 and 0.83',lambda q:((q>.69)&(q<.83)).sum(-1),-1),('comb k/2.61, mean cosine',lambda q:np.cos(2*np.pi*2.61/q).mean(-1),1),('comb k/2.69, theory\'s simplest star',lambda q:np.cos(2*np.pi*2.69/q).mean(-1),1),("errata's ladder, step 0.177",lambda q:np.cos(2*np.pi*(np.log(q)/.177-.413)).mean(-1),1)]
    if S is not None: T.append(("the giants' own pattern, 3.5% blur",lambda q:np.interp(np.log(q),GX,S).sum(-1),1))
    print(f'\n{name}: {len(v)} ratios of 0.28-1.2')
    for nm,f,up in T: a,z=f(v),f(D);print(f'    {nm:38s}{a:8.2f}   smooth {z.mean():6.2f} +- {z.std():5.2f}   {(a-z.mean())/z.std():+5.1f} sigma   chance {((z>=a) if up>0 else (z<=a)).mean():.4f}')
def slow(name,v,r,first=None):
    """ratios of 1.05-3 in the same way"""
    c=lambda q:np.asarray(q,float)[(np.asarray(q,float)>1.05)&(np.asarray(q,float)<3)];x=np.log(c(v));m,w=x.mean(),x.std();f=w/np.hypot(w,.15);D=[]
    for _ in range(2000):
        z=np.array([])
        while len(z)<len(x): z=np.r_[z,c(np.exp(m+f*(r.choice(x,3*len(x)+9)-m+r.normal(0,.15,3*len(x)+9))))]
        D.append(z[:len(x)])
    D=np.array(D);v=np.exp(x);T=[('within 6% of 1.24 or 1.55',lambda q:((abs(np.log(q/1.24))<.06)|(abs(np.log(q/1.55))<.06)).sum(-1),1),('between 1.40 and 1.50',lambda q:((q>1.4)&(q<1.5)).sum(-1),-1)]
    if first is not None:
        gx=np.linspace(np.log(1.05),np.log(3),2000);y=np.log(c(first));k=lambda h:(lambda d:d/d.sum())(np.exp(-.5*((gx[:,None]-y)/h)**2).sum(1));S=np.log(k(.035)/k(.15)+.05);T.append(("the first slow giants' pattern",lambda q:np.interp(np.log(q),gx,S).sum(-1),1))
    print(f'\n{name}: {len(x)} ratios of 1.05-3')
    for nm,g,up in T: a,z=g(v),g(D);print(f'    {nm:38s}{a:8.2f}   smooth {z.mean():6.2f} +- {z.std():5.2f}   {(a-z.mean())/z.std():+5.1f} sigma   chance {((z>=a) if up>0 else (z<=a)).mean():.4f}')
def stats():
    r=np.random.default_rng(2);a=sets();a.round(5).to_csv(H+'steps.csv',index=False,lineterminator='\n');print('spins used:',a.groupby('set').size().to_dict());v=lambda *s:a[a.set.isin(s)].ratio.values;g1=a[a.set=='G1']
    say('G1, the first giants',v('G1'),r);say('G2, blind',v('G2'),r,v('G1'));say('G3, smaller giants, blind',v('G3'),r,v('G1','G2'));say('G2 and G3, all the blind giants',v('G2','G3'),r,v('G1'));say('G4, more small giants, blind',v('G4'),r,v('G1','G2','G3'));say('all giants',v('G1','G2','G3','G4'),r);GG=v('G1','G2','G3','G4');slow('G1-G3, slow side (where the pattern was seen)',v('G1','G2','G3'),r);slow('G4, slow side, blind',v('G4'),r,v('G1','G2','G3'));say('P1, eclipsing pairs of Sun-like stars',v('P1'),r,GG);say('P2, blind',v('P2'),r,GG);say('P3, pairs that do not eclipse, blind',v('P3'),r,GG);say('all pairs under 20 d',a[a.set.isin(['P1','P2','P3'])&(a.period<20)].ratio.values,r,GG)
    print('\nthe spacing');spacing('G1',v('G1'));spacing('G2 and G3',v('G2','G3'));splits(a,r);edge();print('\nwhere they stand (mean of the ratios inside, its error, their scatter)')
    for nm,q in(('giants',GG),('pairs',v('P1','P2'))):
        for lo,hi in((.83,.95),(.57,.70),(.51,.57),(.41,.485),(.28,.325)):
            w=q[(q>lo)&(q<hi)&~hole(q)];e=a[(a.set.str[0]==('G' if nm=='giants' else 'P'))&(a.ratio>lo)&(a.ratio<hi)].eccentricity
            if len(w)>2: print(f'   {nm} {lo}-{hi}: {len(w):3d}, {np.mean(w):.4f} +- {np.std(w)/len(w)**.5:.4f}, scatter {np.std(w):.3f}; e {e.quantile(.16):.2f} {e.median():.2f} {e.quantile(.84):.2f}')
def spacing(name,v):
    """steps at c/k as wide as they like over a smooth floor: the best c, where 2 ln L falls by 1, and the gain over the floor alone"""
    from scipy.optimize import minimize
    x=np.log(inside(v));ok=~hole(np.exp(GX));dx=GX[1]-GX[0];b=np.exp(-.5*((GX[:,None]-x)/.15)**2).sum(1);n=lambda d:d*ok/(d*ok).sum()/dx;at=lambda d:np.interp(x,GX,d);B=at(n(b));C=np.arange(2.3,3.1,.01)
    def L(c):
        u=np.log(c/np.arange(2,12));w=np.interp(u,GX,b);f=lambda p:-np.log(B/(1+np.exp(p[1]))+at(n((np.exp(-.5*((GX[:,None]-u)/np.exp(p[0]))**2)*w).sum(1)))/(1+np.exp(-p[1]))).sum()+(50 if not -4.6<p[0]<-2.3 else 0);return max((minimize(f,[-3.4,a],method='Nelder-Mead',options=dict(maxiter=120)) for a in(-.5,.8)),key=lambda r:-r.fun)
    R=[L(c) for c in C];l=np.array([-r.fun for r in R]);j=l.argmax();k=C[l>l[j]-.5];print(f'   {name} ({len(x)}): c {C[j]:.2f} ({k.min():.2f}-{k.max():.2f}), width {np.exp(R[j].x[0]):.3f}, share in the steps {1/(1+np.exp(-R[j].x[1])):.2f}, 2 ln L over smooth {2*(l[j]-np.log(B).sum()):.1f}; at 2.69 {2*(l[abs(C-2.69).argmin()]-np.log(B).sum()):.1f}')
def splits(a,r):
    f=lambda q:np.cos(2*np.pi*2.61/q).mean(-1);d,_,_=G.N.table();d=d[~d.index.duplicated()];g=a[a.set.str[0]=='G'].copy();g['sig']=d.significance.reindex(g.star.astype('int64')).values;print('\nthe comb at 2.61 in parts of all the giants')
    for nm,m in(('e 0.2-0.35',g.eccentricity<.35),('e 0.35-0.5',g.eccentricity.between(.35,.5)),('e over 0.5',g.eccentricity>.5),('significance under 15',g.sig<15),('significance over 15',g.sig>=15),('orbit under 80 d',g.period<80),('orbit over 80 d',g.period>=80)):
        v=inside(g[m].ratio);z=f(draws(v,r,1000));print(f'   {nm:24s}{len(v):4d}  {f(v):+.2f}  {(f(v)-z.mean())/z.std():+.1f} sigma')
def edge():
    """the share of giants with a steady wave that is not the tide's, by how close the partner comes; every giant read, whatever its light"""
    d,_,_=G.N.table();d=d[~d.index.duplicated()];w=pd.concat([pd.read_csv(GW),pd.read_csv(F+'giant-waves.csv.gz').assign(set='G1')]).set_index('source_id').join(d[['period','eccentricity','eccentricity_error','R','k1','solution_type']]);w=w[w.solution_type.str.contains('SB1',na=False)&(w.eccentricity>.12)&(w.eccentricity>4*w.eccentricity_error)]
    w['near']=w.R/(G.N.orb(1.2,w,w.eccentricity)*(1-w.eccentricity));x=(w.wave/w.period).values;w['steady']=(w.share>.15)&(w.next_share<.6*w.share)&((w.peak_g/w.wave-1).abs()<.05)&((w.peak_r/w.wave-1).abs()<.05)&~w.wave.between(28.6,30.6)&(w.wave<300)&~hole(x);w['tide']=(w.share>.15)&(abs(2*x-1)<.03)
    print('\ngiants with a steady wave that is not the tide\'s, by giant\'s radius over closest approach (e over 0.12 at 4 sigma)')
    for a,b in((2.5,5),(5,9),(2.5,9),(9,16),(16,45)):
        print(f'   {a}-{b} Rsun: '+'  '.join(f'{lo}-{hi}: {int(q.steady.sum())}/{len(q)} = {q.steady.mean():.3f}' for lo,hi in((.03,.06),(.06,.09),(.09,.11),(.11,.13),(.13,.16),(.16,.2),(.2,.3),(.3,.5)) for q in [w[w.R.between(a,b)&w.near.between(lo,hi)]] if len(q)>30))
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':12,'axes.edgecolor':'#999','xtick.color':'#444','ytick.color':'#444','axes.labelcolor':'#222'})
    a=pd.read_csv(H+'steps.csv',dtype=dict(star=str));fig,ax=plt.subplots(1,3,figsize=(13.5,6.2),sharey=True,gridspec_kw=dict(width_ratios=[1.25,1.25,.8],wspace=.07));e=np.linspace(.12,.85,200)
    for x,k,c,t in((ax[0],'G','#3b6fb6','red giants, spins of weeks and months (ZTF)'),(ax[1],'P','#c4622d','Sun-like stars, spins of days (TESS)')):
        q=a[(a.set.str[0]==k)&a.ratio.between(.24,1.12)];b=q[q.set.isin(['G2','G3','G4','P2','P3'])];q=q.drop(b.index);x.plot(e,1/G.hut(e),c='#333',lw=1.8);x.plot(q.eccentricity,q.ratio,'o',ms=6.5,c=c,mec='white',mew=.7);x.plot(b.eccentricity,b.ratio,'o',ms=6,c='white',mec=c,mew=1.4);x.set_xlim(.15,.8);x.set_title(t,loc='left',fontsize=12.5);x.set_xlabel('eccentricity of the orbit');x.spines[['top','right']].set_visible(False)
        n=len(q)+len(b);v=np.log(inside(np.r_[q.ratio,b.ratio]));y=np.linspace(np.log(.28),np.log(1.12),500);ax[2].plot(np.exp(-.5*((y[:,None]-v)/.02)**2).sum(1)/len(v)/.05,np.exp(y),c=c,lw=2.2)
    ax[0].set_ylabel('time to turn once ÷ time to orbit once');ax[0].set_ylim(.25,1.1);fig.text(.125,-.01,'filled: seen first     open: stars opened after the test was written down     curve: turning in step with closest approach (Hut 1981)',fontsize=11,color='#444');ax[2].set_title('how many, by ratio',loc='left',fontsize=12.5);ax[2].set_xticks([]);ax[2].spines[['top','right','bottom']].set_visible(False);ax[2].set_xlim(0)
    fig.savefig(H+'steps.png',dpi=90,bbox_inches='tight')
if __name__=='__main__':
    if sys.argv[1]=='stats':
        x=io.StringIO()
        with contextlib.redirect_stdout(x): stats()
        open(H+'steps-output.txt','w').write(x.getvalue());print(x.getvalue())
    else: globals()[sys.argv[1]](*sys.argv[2:])
