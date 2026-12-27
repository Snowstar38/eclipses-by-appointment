"""Do the heavy partners of tide-stretched giants shine?  Green and red ZTF light and NEOWISE's 3.4 um, for the giants of Gaia DR4 with a mass function over 0.3 Msun and a tide.
A giant alone has a double wave 1.15 times as large in green as in red, and 0.6 times as large at 3.4 um.  Any partner's steady light shrinks each by its share there.  Dust dims both stars alike and leaves the ratios as they are.
Steps, from the repository root (python3 reviews/duet-findings/faint-giants/dark_partners.py <step>):
  again    ZTF's light once more for the 11,136 stars wide_giants.py asked, but for the 525 it found (40 min)
  more     ZTF's light of the 4,700 close or heavy giants wide_giants.py left out (tide foretold over 0.4%, or mass function over 0.5): close-giants-pool.csv.gz, light into ~/.cache/duet-ztf-giants
  tides    their double waves as in tides.py: close-giants-tides.csv.gz
  sample   the giants to weigh, with 2MASS and WISE from the TIC: dark-partners-sample.csv;  light: ZTF and NEOWISE of all of them (cache)
  waves    one and two waves an orbit in g, r, W1: dark-partners-waves.csv
  weigh    masses and the partner's light: dark-partners.csv
  check    the same weighing on giants whose partner's light is known because the giant hides it
  eclipses dips at Gaia's conjunctions, and at two control places, in all the light: close-giants-dips.csv.gz;  fits: trapezoids for the new ones, close-giants-eclipsers.csv;  tess: QLP's light on the new clocks, close-giants-tess.csv
  heavy    what is known of the partners of every giant with a mass function over 1 Msun: heavy-partners.csv
  discs, discwise   discs.py's search on the close giants, and their crossings in NEOWISE: close-giants-discs.csv
  show     close-giants.png, the new eclipsers
Weighing: dust from H - W2 (Majewski et al. 2011), temperature from J - K, radius from K and Gaia's parallax.  Over a grid of giant mass, inclination and radius the partner's mass follows from the mass function, the lobe share from the orbit,
and the waves from ellc's Roche shape; a star without eclipses must be tilted enough to have none.  chi_* = least chi2 (with the radius's prior) if the partner is dark; a main-sequence star; any single star, with that much light or twice it and any temperature
down to 4,600 K; a pair of equal main-sequence stars.  hot_* = the same with Gaia's GSP-Phot temperature where that is hotter, which makes the giant brighter in green and the test weaker."""
import os;os.environ['OMP_NUM_THREADS']='1'
import re,sys,glob,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../ztf',H+'../infrared',H+'../clusters'];C=os.path.expanduser('~/.cache/duet-ztf-giants/');GZ=dict(index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
def export():
    import giant_appointments as A;d=A.sizes().drop_duplicates('source_id').set_index('source_id',drop=False);d['fm']=1.0361e-7*(1-d.eccentricity.fillna(0)**2)**1.5*d.k1**3*d.period;return d
def more():
    import wide_giants as W,ztf_fast as F;d=export();p=W.table();n=d[~d.source_id.isin(p.source_id)&(d.dec>-29)&(d.period<2500)&((1.5*d.M2/1.4*(d.R1/d.a)**3>.004)|(d.fm>.5))]
    n[['source_id','ra','dec','g','bp_rp','period','period_error','t_periastron','eccentricity','arg_periastron','k1','k1_error','fm']].round(6).to_csv(H+'close-giants-pool.csv.gz',**GZ);F.fetch(n[['source_id','ra','dec']],'gb')
def again():
    import wide_giants as W,ztf_fast as F;p=W.table();f=set(pd.read_csv(H+'wide-giants-found.csv').source_id);F.fetch(p[~p.index.isin(f)&(p.dec>-29)][['source_id','ra','dec']],'gr')
def tides():
    import tides as T;d=pd.read_csv(H+'close-giants-pool.csv.gz').set_index('source_id',drop=False);O=[]
    with ProcessPoolExecutor(4) as ex:
        for s in sorted(glob.glob(C+'g*.parquet')):
            z=pd.read_parquet(s);O+=[y for x in ex.map(T.star,[(d.loc[i],q,None) for i,q in z.groupby('source_id') if i in d.index],chunksize=20) for y in x];print(s[-14:],len(O),flush=True)
    o=pd.DataFrame(O,columns='source_id band n scatter lock lock_err cross cross_err once_B once_sin noise'.split()).drop_duplicates(['source_id','band']);o.to_csv(H+'close-giants-tides.csv.gz',**GZ);return o
def table(t):
    g,r=(t[t.band==b].set_index('source_id') for b in 'gr');b=g.join(r,lsuffix='_g',rsuffix='_r',how='inner');b['size']=np.hypot(b.lock_r,b.cross_r);b['s']=b['size']/b.noise_r;b['angle']=np.degrees(np.arctan2(b.cross_r,b.lock_r));return b
TC=['Jmag','Hmag','Kmag','w1mag','w2mag']
def tic(r):
    """2MASS and WISE magnitudes from the TIC's copy on MAST's bucket, by place and Gaia magnitude"""
    import tic_photometry as X,healpy,pyarrow.parquet as pq;G=X.G;i,ra,de,gm=r;K=['ID','ra','dec','GAIAmag']+TC
    for o in range(12):
        x=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
        if (o,x) in X.P: break
    f=G.F(X.B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(j).name for j in range(m.num_columns)];h=N.index('_healpix_29');hp=int(healpy.ang2pix(2**29,ra,de,nest=True,lonlat=True));B=[]
    for g in range(m.num_row_groups):
        s=m.row_group(g).column(h).statistics
        if s and not (s.min-2**34<=hp<=s.max+2**34): continue
        for c in K:
            q=m.row_group(g).column(N.index(c));a=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=K,use_threads=False).to_pandas();f.c=f.c[:1];sep=np.hypot((t.ra-ra)*np.cos(np.radians(de)),t.dec-de)*3600;t=t.assign(sep=sep)[(sep<2.5)&((t.GAIAmag-gm).abs()<.6)]
        if len(t): B.append(t)
    if B: return pd.concat(B).sort_values('sep').head(1).assign(source_id=i)[['source_id','ID']+TC].rename(columns=dict(ID='tic'))
def tic_try(r):
    for _ in range(3):
        try: return tic(r)
        except Exception as e: err=e
    print(r[0],repr(err)[:90])
def sample():
    d=export();O=[]
    for f in [x for x in('tides.csv.gz','close-giants-tides.csv.gz') if os.path.exists(H+x)]: O.append(table(pd.read_csv(H+f)))
    t=pd.concat(O);t=t[~t.index.duplicated()].join(d[['fm']]);k=t[(t['size']>.035)&(t.fm>.3)&(t.s>4)&(t.angle.abs()<30)].index
    s=d.loc[k,['ra','dec','g','bp_rp','parallax','parallax_over_error','ruwe','teff_gspphot','solution_type','period','period_error','t_periastron','eccentricity','arg_periastron','k1','k1_error','fm','rv_n_good_obs_primary','significance','goodness_of_fit']];p=H+'dark-partners-sample.csv'
    old=pd.read_csv(p).set_index('source_id')[['tic']+TC].pipe(lambda x:x[~x.index.duplicated()]) if os.path.exists(p) else pd.DataFrame(columns=['tic']+TC);need=d.loc[[i for i in k if i not in old.index],['source_id','ra','dec','g']]
    if len(need):
        with ThreadPoolExecutor(16) as ex: R=[x for x in ex.map(tic_try,need.itertuples(index=False,name=None)) if x is not None]
        old=pd.concat([x for x in [old]+[r.set_index('source_id') for r in R] if len(x)])
    s=s.join(old[~old.index.duplicated()]);s.sort_values('fm',ascending=False).round(6).to_csv(p,lineterminator='\n');print(len(s),'stars',s.Kmag.notna().sum(),'with K')
def light():
    import ztf_fast as F,neowise as N;s=pd.read_csv(H+'dark-partners-sample.csv').set_index('source_id',drop=False);have=set().union(*[set(pd.read_parquet(x,columns=['source_id']).source_id) for x in glob.glob(C+'g*.parquet')])
    m=s[~s.index.isin(have)]
    if len(m): F.fetch(m[['source_id','ra','dec']],'gd')
    x=s[['ra','dec']].rename(columns=dict(ra='ra_deg',dec='dec_deg'));w=C+'dark-wise.csv';o=pd.read_csv(w,dtype=dict(row_id=str)) if os.path.exists(w) else pd.DataFrame(columns=['row_id']);x.index=x.index.astype(str);L=[i for i in x.index if i not in set(o.row_id)]
    for k in range(0,len(L),30): o=pd.concat([o,N.fetch(L[k:k+30],12,x)]);o.to_csv(w,index=False);print(k,len(L),flush=True)
def wave(t,y,P,T,ir=False):
    ph=2*np.pi*(t-T)/P;X=[np.cos(ph),np.cos(2*ph),np.sin(ph),np.sin(2*ph)]
    if ir or P>150: X+=[np.ones(len(t)),(t-t.mean())/1000]
    else: s=np.r_[0,np.cumsum(np.diff(t)>60)];X+=[(s==k)*1. for k in range(s[-1]+1)]
    X=np.array(X).T;u=np.ones(len(t),bool)
    for _ in range(5):
        c=np.linalg.lstsq(X[u],y[u],rcond=None)[0];r=y-X@c;s=1.4826*np.median(np.abs(r[u]));n=np.abs(r)<4*s
        if (n==u).all(): break
        u=n
    K=np.linalg.pinv(X[u].T@X[u])*(np.std(r[u])**2*u.sum()/max(u.sum()-X.shape[1],1));return c[:4],np.sqrt(np.diag(K)[:4]),np.std(r[u]),int(u.sum())
def clock(r):
    import wide_giants as W;return r['period'],r['t_periastron']+936.875+W.phase(np.nan_to_num(r['eccentricity']),np.nan_to_num(r['arg_periastron']),'B')*r['period']
def bands(q,w):
    """band, BTJD, flux over its median, infrared?: nightly means in g and r, one mean a visit in W1"""
    B=[]
    for b in 'gr':
        z=[h.assign(f=10**(-.4*(h.mag-h.mag.median()))) for _,h in q[q.band==b].groupby('obj') if len(h)>=30]
        if z: x=pd.concat(z).sort_values('t');g=x.groupby(np.floor(x.t-.2)).agg(t=('t','mean'),f=('f','median'));B.append((b,g.t.values.astype(float),g.f.values.astype(float),False))
    if w is not None and len(w):
        x=w[w.w1mpro.notna()];g=x.groupby(np.floor(x.btjd/3)).agg(t=('btjd','mean'),m=('w1mpro','median'),k=('btjd','size'));g=g[g.k>=4]
        if len(g)>=12: B.append(('w1',g.t.values,10**(-.4*(g.m-g.m.median())).values,True))
    return B
def notch(t,y,P,T):
    """light missing in the middle of each conjunction (B: partner hidden, A: partner in front) against waves fitted to the rest of the orbit, and its error"""
    ph=((t-T)/P+.5)%1-.5;B=np.abs(ph);A=.5-B;o=[]
    X=np.c_[np.cos(2*np.pi*ph),np.cos(4*np.pi*ph),np.sin(2*np.pi*ph),np.sin(4*np.pi*ph),np.ones(len(ph)),(t-t.mean())/1000];u=(A>.075)&(B>.075);v=u.copy()
    if u.sum()<30: return [np.nan]*4
    for _ in range(4): c=np.linalg.lstsq(X[v],y[v],rcond=None)[0];r=y-X@c;s=1.4826*np.median(np.abs(r[v]));v=u&(np.abs(r)<4*s)
    for x in(B,A):
        k=x<.022;o+=[-np.median(r[k]),1.25*s/np.sqrt(k.sum())] if k.sum()>=5 else [np.nan]*2
    return o
def hidden(a):
    """the deepest dip within 0.04 of an orbit of each conjunction (B, A) and, as a control, of two places a quarter orbit away, in both bands together: depth in g and r, z"""
    r,q=a;P,T=clock(r);o=dict(source_id=int(r['source_id']));L=[(b,t,y) for b,t,y,ir in bands(q,None) if len(t)>=60]
    if len(L)<2: return o
    cA=(places(r)-.5)%1-.5
    for n,c in(('B',0.),('A',cA),('Q1',cA/2),('Q2',cA/2+.5)):
        Y=[]
        for b,t,y in L:
            ph=((t-T)/P-c+.5)%1-.5;X=np.c_[np.cos(2*np.pi*ph),np.cos(4*np.pi*ph),np.sin(2*np.pi*ph),np.sin(4*np.pi*ph),np.ones(len(ph)),(t-t.mean())/1000];u=np.abs(ph)>.08;v=u.copy()
            for _ in range(4): k=np.linalg.lstsq(X[v],y[v],rcond=None)[0];e=y-X@k;s=1.4826*np.median(np.abs(e[v]));v=u&(np.abs(e)<4*s)
            Y.append((ph,e,s,np.floor((t-T)/P-c+.5)))
        m=None
        for x in np.arange(-.04,.041,.01):
            for h in(.012,.03):
                W=[(-np.median(e[k]),1.25*s/np.sqrt(k.sum()),k.sum(),len(np.unique(N[k]))) if (k:=np.abs(ph-x)<h).sum()>=4 else None for ph,e,s,N in Y]
                if None in W: continue
                z=(W[0][0]/W[0][1]+W[1][0]/W[1][1])/2**.5
                if m is None or z>m[0]: m=(z,W[0][0],W[1][0],min(W[0][0]/W[0][1],W[1][0]/W[1][1]),x,min(W[0][3],W[1][3]))
        if m: o.update({f'{a_}_{n}':v for a_,v in zip(('z','g','r','zmin','at','orbits'),m)})
    return o
def places(r):
    import wide_giants as W;e,w=np.nan_to_num(r['eccentricity']),np.nan_to_num(r['arg_periastron']);return W.phase(e,w,'A')-W.phase(e,w,'B')
def eclipses():
    d=export();O=[];F=set(pd.read_csv(H+'wide-giants-found.csv').source_id)
    with ProcessPoolExecutor(4) as ex:
        for s in sorted(glob.glob(C+'g*.parquet')): z=pd.read_parquet(s);O+=list(ex.map(hidden,[(d.loc[i].to_dict(),q) for i,q in z.groupby('source_id') if i in d.index],chunksize=20))
    o=pd.DataFrame(O).drop_duplicates('source_id').set_index('source_id');o['known']=o.index.isin(F);o=o.join(d[['ra','dec','g','period','k1','fm']]);o.round(4).to_csv(H+'close-giants-dips.csv.gz',lineterminator='\n',compression=dict(method='gzip',mtime=0))
    ok={n:(o['z_'+n]>8)&(o['zmin_'+n]>2.5)&(o['g_'+n]>.04)&(o['orbits_'+n]>=3) for n in('B','A','Q1','Q2')};print(len(o),'stars, dips at',{n:int(v.sum()) for n,v in ok.items()},'of them known',{n:int((v&o.known).sum()) for n,v in ok.items()})
    k=o[ok['B']&~o.known];print(k.sort_values('z_B',ascending=False)[['ra','dec','g','period','k1','fm','z_B','g_B','r_B','at_B','orbits_B','z_A','g_A','r_A','z_Q1','z_Q2']].round(3).to_string())
NOT={2003641894727723008:'spots',2198921997405388288:'spots',4319600415224581248:'pulsator',4529823430675942656:'spots',1961134946994958848:'tide of an eccentric orbit',4116243849902995328:'few points',2031767062922463360:'spots',2031335431536657536:'tide alone',3333568351742711296:'noise',1857772062192416128:'eclipses on another period (a triple)',2171263889791071744:'doubtful',2022901769382095232:'spots',1833257969430755968:'spots',4272427861693022464:'spots',2178827052324236544:'spots',1977722286790918272:'spots',2057010509811639040:'doubtful',2053944452915901952:'noise',4105080061688060928:'doubtful',4518840512116053120:'doubtful',2074068054023563392:'doubtful'}      # by eye, folded
EARLIER={5614727664217927808:'EO Pup',2005895760438393856:'skydex, eclipses on DR4 orbits',999038706202814720:'skydex, UCAC4 737-043323',1952408844757498880:'skydex, DR3 long-period eclipses',1979498444754047616:'skydex, UCAC4 698-102848'}      # by hand, from a search of the public lists cloned December 27
def newones(o):
    b=lambda a,c,e:(o['z_'+a]>12)&(o['g_'+a]>.04)&(o['zmin_'+a]>2.5)&(o['orbits_'+a]>=3)&(o['z_'+a]>2*o[['z_'+c,'z_'+e]].fillna(0).max(axis=1).clip(lower=0));print('dips at B',b('B','Q1','Q2').sum(),', at the two control places',b('Q1','Q2','Q2').sum(),b('Q2','Q1','Q1').sum());return o[b('B','Q1','Q2')&~o.known]
def fit1(a):
    import wide_giants as W;r,q,x=a;P,T=clock(r);k=round((2000-T)/P);T0=T+(k+x)*P;L=W.light(q,max(20,.25*P));L=W.smooth(L,P,T);t,f,v=L[:,0],np.clip(L[:,1],-9,9),1/L[:,2]**2
    b=W.scan(t,f,v,P,max(r['period_error'],1e-5*P),T0,.05*P,np.array([.01,.018,.03,.045])*P,T0);return W.one((dict(source_id=int(r['source_id']),kind='B',B_P=b[1],B_T=b[2],B_h=b[3],B_dep=b[4]),r,q))
def fits():
    """trapezoids (wide_giants.one) for the new eclipsers of close-giants-dips.csv.gz: close-giants-eclipsers.csv"""
    o=newones(pd.read_csv(H+'close-giants-dips.csv.gz').set_index('source_id'));d=export();o=o[~o.index.isin(NOT)];z=pd.concat([x[x.source_id.isin(o.index)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag'])
    with ProcessPoolExecutor(4) as ex: f=pd.DataFrame(list(ex.map(fit1,[(d.loc[i].to_dict(),q,o.at_B[i]) for i,q in z.groupby('source_id')])))
    f=f.set_index('source_id').join(d[['ra','dec','g','period','period_error','eccentricity','k1','fm']]);n=np.ceil((2461402.5-2457000-f['T'])/f.P);f['next_btjd']=f['T']+n*f.P;f['next_err']=np.hypot(f.T_err,n*f.P_err);f['next']=[pd.Timestamp('2000-01-01 12:00')+pd.Timedelta(days=x+2457000-2451545) for x in f.next_btjd];f['next']=f.next.dt.strftime('%Y-%m-%d')
    f['earlier']=[EARLIER.get(i,'Gaia DR4 EclipsingSpectroSB1' if d.solution_type[i]=='EclipsingSpectroSB1' else '') for i in f.index];f=f[['ra','dec','g','P','P_err','period','period_error','T','T_err','T14_d','T14_err','ingress','dg','dg_err','dr','dr_err','hits','misses','o_ph','o_gaia','o_z','o_dep','k1','fm','next','next_btjd','next_err','earlier']].sort_values('P');f.round(5).to_csv(H+'close-giants-eclipsers.csv',lineterminator='\n');print(len(f),'eclipsers');print(f.drop(columns=['ra','dec','next_btjd']).round(3).to_string())
def tess():
    """QLP's light where the new clocks put an eclipse in a TESS sector (wide_giants.tone): close-giants-tess.csv"""
    sys.argv=['x'];sys.path[:0]=[H+'../'+q for q in('host-table','long-orbits','timing','ffi-pixels','novelty','triples')];import gaia_only_periods,wide_giants as W;f=pd.read_csv(H+'close-giants-eclipsers.csv')
    with ThreadPoolExecutor(12) as ex: T=pd.concat([x for x in ex.map(tic_try,f[['source_id','ra','dec','g']].itertuples(index=False,name=None)) if x is not None]).set_index('source_id').tic
    f['tic']=f.source_id.map(T);f.to_csv(H+'close-giants-eclipsers.csv',index=False,lineterminator='\n');k=f[f.tic.notna()&(f.T14_d<13)]
    with ProcessPoolExecutor(4) as ex: R=pd.DataFrame([x for v in ex.map(W.tone,k.to_dict('records')) for x in v])
    R.round(5).to_csv(H+'close-giants-tess.csv',index=False,lineterminator='\n');R=R[R.state!='no baseline'];R['seen']=R.ratio>.4;print(len(k),'stars',R.source_id.nunique(),'with light,',len(R),'eclipses due,',int(R.seen.sum()),'seen; median depth over ZTF red',round(R.ratio.median(),2));print(R.groupby('source_id').agg(tic=('tic','first'),due=('seen','size'),seen=('seen','sum'),ratio=('ratio','median')).round(2).to_string());print(R[~R.seen].to_string())
def heavy():
    """what is known of the partners of every giant with a mass function over 1 Msun (3.5 sigma): heavy-partners.csv"""
    d=export();h=d[(d.fm>1)&(d.fm>3.5*3*d.fm*d.k1_error/d.k1)&(d.dec>-29)].copy();f=pd.read_csv(H+'wide-giants-found.csv').set_index('source_id');n=pd.read_csv(H+'close-giants-eclipsers.csv').set_index('source_id');c=pd.read_csv(H+'discs.csv').set_index('source_id');p=pd.read_csv(H+'dark-partners.csv').set_index('source_id');o=pd.read_csv(H+'close-giants-dips.csv.gz').set_index('source_id')
    z=pd.concat([x[x.source_id.isin(h.index)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag'])
    with ProcessPoolExecutor(4) as ex: w=pd.DataFrame(ex.map(star,[(h.loc[i].to_dict(),q,None,None) for i,q in z.groupby('source_id')])).set_index('source_id')
    h['tide_r']=w.c2_r;h['ratio']=w.c2_g/w.c2_r;h['ratio_err']=h.ratio.abs()*np.hypot(w.ec2_g/w.c2_g,w.ec2_r/w.c2_r);T=(w.c2_r>4*w.ec2_r)&(w.s2_r.abs()<.6*w.c2_r)&(w.c2_r>.008);h['tide']=T.reindex(h.index).fillna(False)
    k=lambda i:'hidden star eclipsed' if (i in n.index) or (i in f.index and f.conjunction[i]=='B' and f.dg[i]>.03 and f.grade[i]=='solid') else 'dark disc' if i in c.index and c.grade[i]=='solid' else 'the light is a warm star\'s' if h.teff_gspphot[i]>5800 else 'partner\'s blue light in the tide' if h.tide[i] and h.ratio[i]+2*h.ratio_err[i]<1.0 else 'no light found' if i in p.index and p.dark[i]=='no light found' else 'tide, open' if h.tide[i] else 'no tide seen' if i in w.index and w.c2_r.get(i)==w.c2_r.get(i) else 'no light'
    h['verdict']=[k(i) for i in h.index];h[['ra','dec','g','period','eccentricity','k1','k1_error','fm','teff_gspphot','tide_r','ratio','ratio_err','verdict']].sort_values('fm',ascending=False).round(4).to_csv(H+'heavy-partners.csv',lineterminator='\n');print(len(h),'giants;',h.verdict.value_counts().to_dict());x=h[h.period<150];print(len(x),'of them under 150 d;',x.verdict.value_counts().to_dict());print(h[h.verdict=='tide, open'].sort_values('fm',ascending=False)[['g','period','k1','fm','teff_gspphot','tide_r','ratio','ratio_err']].round(3).to_string())
def show():
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;f=pd.read_csv(H+'close-giants-eclipsers.csv').set_index('source_id');d=export();f=f[(d.solution_type.reindex(f.index)!='EclipsingSpectroSB1').values];z=pd.concat([x[x.source_id.isin(f.index)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);G=dict(list(z.groupby('source_id')))
    n=len(f);fig,ax=plt.subplots((n+6)//7,7,figsize=(24,2.6*((n+6)//7)),sharex=True)
    for a in ax.flat[n:]: a.axis('off')
    for a,(i,r) in zip(ax.flat,f.iterrows()):
        lo=1
        for j,(b,t,y,_) in enumerate(bands(G[i],None)): lo=min(lo,np.percentile(y,.3)-.3*j);ph=((t-r['T'])/r.P+.25)%1-.25;a.plot(ph,y-.3*j,'.',ms=3,c=('#2a7f4f','#b5352c')[j])
        a.set_title((f'TIC {int(r.tic)}' if r.tic==r.tic else f'Gaia …{str(i)[-6:]}')+f', {r.P:.1f} d, f(M) {r.fm:.2f}',loc='left',fontsize=10.5);a.set_ylim(lo-.05,1.2);a.set_yticks([]);a.spines[['top','right','left']].set_visible(False)
    for a in ax[-1]: a.set_xlabel('phase (0 = giant hides its partner)',fontsize=9)
    fig.suptitle(f'{n} giants that hide their partners: ZTF green, and red shifted down',fontsize=12);fig.tight_layout();fig.savefig(H+'close-giants.png',dpi=85)
def discs():
    """discs.py's search on the close giants: close-giants-discs.csv"""
    import discs as X;d=export();p=pd.read_csv(H+'close-giants-pool.csv.gz').source_id;d=d.loc[p];O=[];z=pd.concat([x[x.source_id.isin(p)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);G=dict(list(z.groupby('source_id')))
    for i,q in G.items():
        r=d.loc[i];T,A,B=X.places(r);o=[i]
        for bd in 'gr':
            x=q[q.band==bd];ph=((x.t.values-T)/r.period)%1;m=x.mag.values;near=lambda c,h:np.abs((ph-c+.5)%1-.5)<h;a,b,u=near(A,.035),near(B,.035),near((A+B)/2,.06)|near((A+B)/2+.5,.06)
            if min(a.sum(),b.sum(),u.sum())<6 or len(m)<60: o+=[np.nan]*4;continue
            Q=np.median(m[u]);mad=lambda y:1.4826*np.median(np.abs(y-np.median(y)));o+=[np.median(m[a])-Q,np.median(m[b])-Q,mad(m[u]),mad(m[a])]
        O.append(o)
    o=pd.DataFrame(O,columns='source_id A_g B_g sq_g sa_g A_r B_r sq_r sa_r'.split()).set_index('source_id').join(d[['period','k1','k1_error','fm']]);x,g=o.A_r-o.B_r,o.A_g-o.B_g;k=o[(x>.1)&(g>.1)&(g<1.6*x)&(g>.5*x)&(o.sa_r<.4*x+.03)&(o.sq_r<.35*x+.02)&(o.fm>5*X.FM)&(o.k1>8)&(o.B_r>-.02)&(o.period<1000)];print(len(o),'asked;',len(k),'picked')
    with ProcessPoolExecutor(4) as ex: F=pd.DataFrame([v for v in ex.map(X.three,[(i,d.loc[i],G[i]) for i in k.index]) if v]).set_index('source_id')
    F=F.join(d[['ra','dec','g','bp_rp','k1','k1_error','fm']]);F['grade']=np.where((F.A_low>.12)&(F.A_g>.1),'solid',np.where(F.A_low>.06,'tentative','tide alone'));F.sort_values('A_low',ascending=False).round(4).to_csv(H+'close-giants-discs.csv',lineterminator='\n');print(F.sort_values('A_low',ascending=False).drop(columns=['ra','dec','bp_rp']).round(3).to_string())
def discwise():
    """the same crossings in NEOWISE for those not 'tide alone': ir_w1, ir_w2 and visits, as in discs.py; a dip there under half the red one makes a star tentative"""
    import discs as X,neowise as N;d=export();o=pd.read_csv(H+'close-giants-discs.csv').set_index('source_id');k=o.index[o.A_low>.1];c=H+'close-giants-discs-wise.csv'
    if not os.path.exists(c): x=d.loc[k,['ra','dec']].rename(columns=dict(ra='ra_deg',dec='dec_deg'));x.index=x.index.astype(str);N.fetch(list(x.index),12,x).round(4).to_csv(c,index=False,lineterminator='\n')
    w=pd.read_csv(c,dtype=dict(row_id='int64'));o['ir_visits']=0
    for i,g in w.groupby('row_id'):
        r,x=d.loc[i],o.loc[i];T,A,B=X.places(r);p=((g.btjd-T-B*r.period)/r.period-x['shift'])%1;v=np.floor(g.btjd/3)
        for b,n in(('w1mpro','ir_w1'),('w2mpro','ir_w2')):
            q=g[b].notna();e=pd.DataFrame(dict(v=v[q],p=p[q],m=g[b][q])).groupby('v').agg(p=('p','median'),m=('m','median'),n=('m','size'));e=e[e.n>3]
            if len(e)<10: continue
            f=10**(-.4*(e.m-e.m.median()))/X.giant(e.p.values,min(x.lobe,1),x.inc,x.q,.15,.2);a=(e.p-.5).abs()<.045;u=((e.p-.5).abs()>.13)&(((e.p+.5)%1-.5).abs()>.03);f=f/f[u].median()
            if a.sum(): o.loc[i,n]=1-f[a].median();o.loc[i,'ir_visits']=a.sum()
    for n in('ir_w1','ir_w2'):
        if n not in o: o[n]=np.nan
    o.loc[(o.grade=='solid')&(o[['ir_w1','ir_w2']].max(axis=1)<.5*o.A_r),'grade']='tentative';o.round(4).to_csv(H+'close-giants-discs.csv',lineterminator='\n');print(o[o.index.isin(k)][['g','P','fm','A_g','A_r','A_low','B_g','B_r','ir_w1','ir_w2','ir_visits','grade']].round(3).to_string())
def star(a):
    r,q,w,fit=a;P,T=clock(r);D=0;o=dict(source_id=int(r['source_id']))
    if fit is not None: P,T,D=fit
    for b,t,f,ir in bands(q,w):
        if D: k=(np.abs((t-T+P/2)%P-P/2)>.55*D)&(np.abs((t-T)%P-P/2)>.55*D);t,f=t[k],f[k]
        if len(t)<(12 if ir else 40): continue
        c,e,s,n=wave(t,f,P,T,ir);N=np.zeros(4) if ir else 1.05*np.median(np.abs([wave(t,f,P*x,T)[0] for x in np.r_[np.geomspace(1/1.6,1/1.12,12),np.geomspace(1.12,1.6,12)]]),0)
        for k,m in enumerate(('c1','c2','s1','s2')): o[f'{m}_{b}']=-c[k] if m[0]=='c' else c[k];o[f'e{m}_{b}']=np.hypot(e[k],N[k])
        o[f'sc_{b}'],o[f'n_{b}']=s,n
        if not ir: o[f'notch_B_{b}'],o[f'enotch_B_{b}'],o[f'notch_A_{b}'],o[f'enotch_A_{b}']=notch(t,f,P,T)
    return o
def read():
    s=pd.read_csv(H+'dark-partners-sample.csv').set_index('source_id',drop=False);z=pd.concat([x[x.source_id.isin(s.index)] for x in map(pd.read_parquet,sorted(glob.glob(C+'g*.parquet')))]).drop_duplicates(['source_id','band','t','mag']);w=pd.read_csv(C+'dark-wise.csv',dtype=dict(row_id='int64'))
    return s,dict(list(z.groupby('source_id'))),dict(list(w.groupby('row_id')))
def waves():
    s,z,w=read();f=pd.read_csv(H+'wide-giants-found.csv');F={r.source_id:(r.P,r.mid_btjd,r.T14_d) for r in f.itertuples()}
    with ProcessPoolExecutor(4) as ex: o=pd.DataFrame(ex.map(star,[(s.loc[i].to_dict(),q,w.get(i),F.get(i)) for i,q in z.items()])).set_index('source_id')
    o['known_eclipse']=o.index.isin(f.source_id);o.round(5).to_csv(H+'dark-partners-waves.csv',lineterminator='\n');print(len(o),'stars',o.c2_w1.notna().sum(),'with W1')
# ---- weighing
def stars():
    import MeanStars;f=[l.split() for l in open(os.path.join(os.path.dirname(MeanStars.__file__),'EEM_dwarf_UBVIJHK_colors_Teff.txt'))];h=[l for l in f if l and l[0]=='#SpT'][0];R=[l for l in f if l and re.match(r'^[OBAFGKM]\d',l[0]) and len(l)>=len(h)-1]
    num=lambda x:float(re.sub(r'[^0-9.eE+-]','',x)) if re.search(r'\d',x) and '...' not in x else np.nan
    P=pd.DataFrame({n:[num(l[h.index(n)]) for l in R] for n in('Teff','Mv','B-V','V-Ks','Msun','logL')});return P.dropna(subset=['Msun','Mv','V-Ks']).drop_duplicates('Msun').sort_values('Msun')
MS=None
TG=np.r_[3500,3750,4000,4250,4500,4750,5000,5250,5500,6000];VK=np.r_[4.9,4.05,3.45,2.98,2.61,2.32,2.08,1.86,1.68,1.35];BV=np.r_[1.62,1.55,1.42,1.26,1.12,1.0,.90,.80,.72,.58];JK=np.r_[1.13,1.02,.89,.78,.69,.61,.545,.49,.44,.35];BCK=np.r_[2.95,2.75,2.52,2.29,2.09,1.92,1.77,1.62,1.50,1.24]   # giants, Alonso et al. 1999
gr=lambda v,b,k:dict(g=v+.6*b-.12,r=v-.42*b+.11,w=k)
def single(m,T=None):
    """magnitudes of a star of mass m on the main sequence, or with its light at temperature T (an evolved star)"""
    I=lambda c:np.interp(m,MS.Msun,MS[c])
    if T is None: return gr(I('Mv'),I('B-V'),I('Mv')-I('V-Ks'))
    X=MS.sort_values('Teff');J=lambda c:np.interp(np.minimum(T,I('Teff')),X.Teff,X[c]);v=J('Mv')+2.5*(J('logL')-I('logL'));return gr(v,J('B-V'),v-J('V-Ks'))
def giant(r,hot):
    AK=max(.918*(r.Hmag-r.w2mag-.05),0);T=np.interp(r.Jmag-r.Kmag-1.5*AK,JK[::-1],TG[::-1])
    if hot and r.teff_gspphot==r.teff_gspphot: T=max(T,r.teff_gspphot)
    T=np.clip(T,3500,5600);K=r.Kmag-AK-5*np.log10(1000/r.parallax)+5;R=np.sqrt(10**(-.4*(K+np.interp(T,TG,BCK)-4.74)))*(5772/T)**2;return AK,T,K,R,gr(K+np.interp(T,TG,VK),np.interp(T,TG,BV),K-.05)
FI,IN,QS=np.r_[.3,.4,.5,.6,.7,.78,.85,.91,.96,1.],np.r_[20,30,40,50,60,70,80,90.],np.r_[.3,.6,1,1.8,3,5,9,20.]
lobe=lambda q:.49*q**(-2/3)/(.6*q**(-2/3)+np.log(1+q**(-1/3)))      # the giant's; q = partner over giant
def shape(a):
    """one, two and three waves of a 4,500 K giant alone, in g, r and 3.4 um"""
    import ellc;f,i,q=a;g=np.linspace(0,.5,26);x=np.r_[g,-g[1:-1]];o=[]
    for l,u in((.476,.85),(.642,.72),(3.35,.2)):
        y=1.4388e4/(l*4500);y=y/(1-np.exp(-y))*.08
        for e in(.999,.99,.98):
            v=ellc.lc(g+.5,radius_1=e*lobe(q)*f,radius_2=1e-3,sbratio=0,incl=i,q=q,gdc_1=y,ld_1='lin',ldc_1=u,shape_1='roche',shape_2='sphere',grid_1='default',grid_2='very_sparse',verbose=0)
            if np.isfinite(v).all() and v.min()>0: break
        v=np.r_[v,v[1:-1]];v=v/v.mean();o.append([-2*np.mean(v*np.cos(2*np.pi*n*x)) for n in(1,2,3)])
    return o
M1,CI=np.geomspace(.2,8,50),np.linspace(.01,.95,48);S=np.r_[0,np.geomspace(.01,30,36)]
def quant(v,w,p=(.16,.5,.84)): o=np.argsort(v.ravel());c=np.cumsum(w.ravel()[o]);return np.interp(np.array(p)*c[-1],c,v.ravel()[o])
def weigh1(a):
    h,r,IP,hot=a;AK,T,K,R0,Mg=giant(r,hot);eR=np.hypot(.12,1/r.parallax_over_error);P,fm=r.period,r.fm;m,ci,x=np.meshgrid(M1,CI,np.linspace(-2.5,2.5,11),indexing='ij');inc=np.degrees(np.arccos(ci));y=fm/np.sin(np.radians(inc))**3;m2=y+1
    for _ in range(60): m2=np.cbrt(y*(m+m2)**2)
    a_=np.cbrt(.0002959122*(m+m2)*P*P/4/np.pi**2)*215.032;q=m2/m;R=R0*np.exp(x*eR);fill=R/(a_*lobe(q));lim=(R+1.7*m2**.6)/a_;ok=(fill<=1)&((ci<lim) if h.get('known_eclipse') else (ci>=lim))
    W=IP(np.stack([np.clip(fill,.3,1),np.clip(inc,20,90),np.clip(np.log10(q),np.log10(.3),1.3)],-1))
    def lnl(mags=None,s=1.,rho=None):
        c=0
        for b,n,i in(('g','g',0),('r','r',1),('w','w1',2)):
            if not h.get('c2_'+n,np.nan)==h.get('c2_'+n,np.nan): continue
            d=1/(1+rho*10**(-.4*(mags[b]-Mg[b]-mags['r']+Mg['r']))) if rho is not None else 1 if mags is None else 1/(1+s*10**(-.4*(mags[b]-Mg[b])));o=h['c2_'+n];c=c+((o-W[...,i,1]*d)/np.hypot(h['ec2_'+n],(.08 if b=='w' else .05)*abs(o)))**2+.5*((h['c1_'+n]-W[...,i,0]*d)/np.hypot(h['ec1_'+n],.015))**2
        return np.where(ok,-x**2/2-c/2,-np.inf)
    ms=single(m2);L=np.stack([lnl()]+[lnl(ms,s) for s in S[1:]]);mx=L.max();o=dict(AK=AK,T=T,M_K=K,R0=R0)
    if not np.isfinite(mx): return o
    p=np.exp(L-mx);w=p.sum(0);pl=L.max((1,2,3))-mx;half=single(m2/2)
    o.update(chi_dark=-2*L[0].max(),chi_ms=-2*lnl(ms).max(),chi_star=-2*max(lnl(single(m2,t),s).max() for t in(4600,5000,5500,6500,8000,1e5) for s in(1.,2.)),chi_pair=-2*lnl(half,2.).max(),chi_best=-2*mx,s_low=S[pl>-2].min(),s_high=S[pl>-2].max())
    for n,T2 in(('cool',4800),('hot',10000)):      # the most light in red, over the giant's, that a partner of this temperature can add (2 sigma)
        X=MS.sort_values('Teff');u=single(np.interp(T2,X.Teff,X.Msun));G_=np.r_[0,np.geomspace(.01,3,26)];l=np.array([lnl(u,rho=g).max() for g in G_]);o['light_'+n]=G_[l>l.max()-2].max();o['chi_'+n]=-2*l.max()
    for n,v in(('m1',m),('m2',m2),('inc',inc),('fill',fill),('R1',R)): o[n+'_lo'],o[n],o[n+'_hi']=quant(v,w)
    o['green_if_ms']=quant(10**(-.4*(ms['g']-Mg['g'])),w)[1];return o
def weigh(known=False):
    global MS
    from scipy.interpolate import RegularGridInterpolator as RG
    MS=stars();J=[(f,i,q) for f in FI for i in IN for q in QS]
    with ProcessPoolExecutor(4) as ex:
        IP=RG((FI,IN,np.log10(QS)),np.array(list(ex.map(shape,J,chunksize=16))).reshape(len(FI),len(IN),len(QS),3,3));h=pd.read_csv(H+'dark-partners-waves.csv').set_index('source_id');s=pd.read_csv(H+'dark-partners-sample.csv').set_index('source_id');h=h[(h.known_eclipse==known)&h.index.isin(s.index[s.Kmag.notna()&s.w2mag.notna()])]
    with ProcessPoolExecutor(4) as ex: A,B=[pd.DataFrame(list(ex.map(weigh1,[(h.loc[i].to_dict(),s.loc[i],IP,hot) for i in h.index],chunksize=4)),index=h.index) for hot in(False,True)]
    o=A.join(B[['T','chi_dark','chi_ms','chi_star','chi_pair','s_high','m2_lo']].add_prefix('hot_'));c=pd.read_csv(H+'discs.csv').set_index('source_id').grade
    o=s[['tic','ra','dec','g','period','eccentricity','k1','k1_error','fm']].join(o,how='right');o['ratio_gr'],o['ratio_wr']=h.c2_g/h.c2_r,h.c2_w1/h.c2_r;o['wave_r']=h.c2_r;o['disc']=c.reindex(o.index)
    o['dark']=np.where((o[['chi_ms','chi_star']].min(axis=1)-o.chi_dark>9)&(o[['hot_chi_ms','hot_chi_star']].min(axis=1)-o.hot_chi_dark>4),'no light found',np.where(o.chi_dark-o.chi_best>6,'shines','open'))
    for c in('notch_B_g','notch_B_r','notch_A_g','notch_A_r'): o[c]=h[c]
    e=((h.notch_B_g>.04)&(h.notch_B_g>3.5*h.enotch_B_g)&(h.notch_B_r>2.5*h.enotch_B_r));o['eclipse']=e
    o=o.sort_values('fm',ascending=False).round(4)
    o.loc[(s.teff_gspphot.reindex(o.index)>5800)|(o['T']>=5600)&~(s.teff_gspphot.reindex(o.index)<5300),'dark']='warm giant'
    if not known: o.loc[o.eclipse,'dark']='eclipse'
    if not known: o.to_csv(H+'dark-partners.csv',lineterminator='\n')
    return o
if __name__=='__main__':
    pd.set_option('display.width',300);k=sys.argv[1]
    if k=='weigh':
        o=weigh();print(len(o),'weighed',o.dark.value_counts().to_dict());print(o[(o.dark=='no light found')|((o.chi_ms-o.chi_dark>6)&(o.hot_chi_star-o.hot_chi_dark>2)&(~o.dark.isin(['warm giant','eclipse'])))].sort_values('fm',ascending=False)[['g','period','k1','fm','T','hot_T','R1','fill','inc','m1_lo','m1','m1_hi','m2_lo','m2','m2_hi','green_if_ms','ratio_gr','ratio_wr','s_high','hot_s_high','chi_dark','chi_ms','chi_star','chi_pair','hot_chi_dark','hot_chi_ms','hot_chi_star','hot_chi_pair','light_cool','light_hot','disc','dark']].round(2).to_string())
    elif k=='check':      # the same on giants whose partner's light is known, because the giant hides it: how often such light goes unnoticed
        o=weigh(True).join(pd.read_csv(H+'wide-giants-found.csv').set_index('source_id')[['conjunction','grade','ingress','dg','dr','T14_d']]);o=o[(o.conjunction=='B')&(o.grade=='solid')];o['expected']=1.15*(1-o.dg)/(1-o.dr);print(len(o),o.dark.value_counts().to_dict());print(o[['g','period','fm','T','hot_T','m2','dg','dr','ingress','expected','ratio_gr','ratio_wr','light_cool','light_hot','s_high','chi_dark','chi_ms','chi_star','hot_chi_dark','hot_chi_star','chi_best','dark']].round(2).to_string())
    else: globals()[k]()
