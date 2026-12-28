"""Do the stars that a dying giant fed spin fast, and how fast do they slow down?  Starspot waves of spun-sample.csv.gz in QLP's raw light: the neighbours of each kind of white dwarf, ordinary stars (stretched orbits, matched in temperature, weight and G), all under 6,250 K, and every star that uv.py looked at deeply enough to see a hot white dwarf.
Each spacecraft orbit is freed of a line; one sine a period (0.5-12 d) over all orbits together.  A star spins fast if the wave takes over 35% of the light's changes, six orbits in ten choose it by themselves, and its period is 0.6-9 d.
The white dwarf's age: its far-ultraviolet light on Bergeron et al.'s cooling tables at its weight (no hydrogen burning in helium cores: those may be older).
python3 reviews/duet-findings/white-dwarfs/spun.py fetch     (network, 12 min -> ~/.cache/duet-spun/light.pkl; needs tess-point 0.9.5.post1)
python3 reviews/duet-findings/white-dwarfs/spun.py measure   (30 s -> spun-waves.csv.gz)
python3 reviews/duet-findings/white-dwarfs/spun.py stretched <folder of the house's yardstick>    the same for orbits of e 0.1-0.75 with partners of 0.36-0.66 Msun, G under 13.4 (network, 12 min -> spun-stretched.csv.gz: GALEX for all, spots for the hot, the warm and 600 cold)
python3 reviews/duet-findings/white-dwarfs/spun.py say > reviews/duet-findings/white-dwarfs/spun-output.txt    (10 s; writes spun-hot.csv, spun.png)"""
import os,sys,io,pickle,warnings;warnings.filterwarnings('ignore');os.environ['OMP_NUM_THREADS']='1';import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-spun/');os.makedirs(C,exist_ok=True);PG=np.exp(np.arange(np.log(.5),np.log(12),.03))
def fetch():
    sys.path.insert(0,H);import lens_dates as L;from tess_stars2px import tess_stars2px_function_entry as tp;s=pd.read_csv(H+'spun-sample.csv.gz');z=tp(s.tic.values,s.ra.values,s.dec.values);d=pd.DataFrame(dict(tic=z[0],sector=z[3]));d=d[d.sector.between(1,98)&(d.sector!=14)].sample(frac=1,random_state=0);d['n']=d.groupby('tic').cumcount();d=d[(d.n<4)|(d.tic.isin(s.tic[s.MF<12.5])&(d.n<8))];J=[(int(a),int(b)) for a,b in zip(d.tic,d.sector)]
    with ProcessPoolExecutor(4) as p: O={(o[0],o[1]):o[2][:2] for x in p.map(L.job,[J[i::160] for i in range(160)]) for o in x}
    pickle.dump(O,open(C+'light.pkl','wb'));print(len(O),'star-sectors')
def resid(x,y): Q=np.linalg.qr(np.c_[np.ones(len(x)),x-x.mean()])[0];return Q,y-Q@(Q.T@y)
def power(S,P):
    D=np.zeros((len(S),len(P)));V=np.zeros(len(S))
    for j,(x,y) in enumerate(S):
        Q,z=resid(x,y);a=2*np.pi*x[:,None]/P[None];G=np.stack([np.cos(a),np.sin(a)],2);G-=np.einsum('ij,jkl->ikl',Q,np.einsum('ij,ikl->jkl',Q,G));N=np.einsum('ikl,ikm->klm',G,G)+1e-3*np.eye(2);b=np.einsum('ikl,i->kl',G,z);D[j]=np.einsum('kl,kl->k',b,np.linalg.solve(N,b[...,None])[...,0]);V[j]=(z**2).sum()
    return D,V
def star(a):
    i,L=a;S=[];w=[]
    for t,f in L:
        k=np.isfinite(t)&np.isfinite(f);t,f=t[k],f[k]/np.median(f[k]);c=np.r_[0,np.flatnonzero(np.diff(t)>.7)+1,len(t)]
        for u,v in zip(c[:-1],c[1:]):
            x,y=t[u:v],f[u:v];g=(x>x[0]+.7)&(x<x[-1]-.3) if v-u>60 else np.zeros(v-u,bool);x,y=x[g],y[g]
            if len(x)<250: continue
            r=y-np.convolve(y,np.ones(9)/9,'same');k=abs(r)<5*1.48*np.median(abs(r));x,y=x[k],y[k];S.append((x,y));w.append(np.diff(y).std()/2**.5)
    if len(S)<2: return None
    D,V=power(S,PG);n=np.array([len(x) for x,_ in S]);sh=(D/V[:,None]).mean(0);k=int(sh.argmax());own=PG[(D/V[:,None]).argmax(1)];fine=PG[k]*np.linspace(.96,1.04,41);d,_=power(S,fine);P=fine[(d/V[:,None]).mean(0).argmax()]
    return i,len(S),P,sh[k],np.median(np.sqrt(2*D[:,k]/n))*1e6,np.mean(abs(np.log(own/PG[k]))<.15),np.median(w)*1e6
def measure():
    G={}
    for (i,s),d in sorted(pickle.load(open(C+'light.pkl','rb')).items()): G.setdefault(i,[]).append(d)
    with ProcessPoolExecutor(4) as p: R=[r for r in p.map(star,list(G.items()),chunksize=30) if r]
    pd.DataFrame(R,columns='tic orbits P share amp_ppm agree noise_ppm'.split()).sort_values('tic').round(4).to_csv(H+'spun-waves.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(len(R),'stars')
def age(MF,m):
    sys.path.insert(0,H+'../ultraviolet');import cooling;X=cooling.tab((.4,.45,.5,.55,.6,.65,.7));ms=np.array(sorted(X));o=[]
    for M in ms: x=X[M][X[M].Teff.between(6500,60000)].sort_values('FUV');o.append(np.interp(MF,x.FUV,np.log10(x.Age.clip(lower=1e6))-6))
    o=np.array(o);return np.array([10**np.interp(np.clip(q,.4,.7),ms,o[:,i]) for i,q in enumerate(m)])
def single(T,t):
    """Barnes 2007: the period of a single star at an age (Myr), with B-V from the temperature (Ballesteros 2012)"""
    b=np.linspace(.42,1.,300);te=4600*(1/(.92*b+1.7)+1/(.92*b+.62));bv=np.interp(-np.asarray(T),-te,b);return .7725*(bv-.4)**.601*np.asarray(t)**.5189
def stretched(yd):
    import glob,healpy as hp,runpy,subprocess;from astropy.coordinates import SkyCoord;from tess_stars2px import tess_stars2px_function_entry as tp
    y=pd.concat([pd.read_csv(f) for f in glob.glob(yd+'/*.gz')]);y['snr']=y.a0_mas/y.a0_mas_error;y=y[y.solution_type.isin(['Orbital','AstroSpectroSB1'])].sort_values('snr').drop_duplicates('source_id',keep='last');y['ra'],y['dec']=hp.pix2ang(4096,y.source_id.values//2**35,nest=True,lonlat=True);b=SkyCoord(y.ra.values,y.dec.values,unit='deg').galactic.b.deg
    y=y[(y.teff<6350)&(y.parallax>1.6)&(abs(b)>20)&(y.logg>4)&y.m1.between(.8,1.3)&(y.g<13.4)&(y.snr>25)&y.m2_dark.between(.36,.66)&y.period.between(150,2500)&y.eccentricity.between(.1,.75)];d=C+'stretched/';os.makedirs(d,exist_ok=True);y.reset_index(drop=True).to_pickle(d+'sample.pkl')
    # the id gives the place to half a minute of arc: the one star of the TIC within 28 arcsec with the same G to 0.12 mag
    q=open(H+'../faint-giants/pairs/tic.py').read()
    for a,b_ in(('k=(d<3)&((t.GAIAmag-r.g).abs().values<.35)','k=(d<28)&((t.GAIAmag-r.g).abs().values<.12)'),('q.Tmag,q.rad,q.Teff))','q.Tmag,q.ra,q.dec,int(k.sum())))'),('source_id tic Tmag rad Teff','source_id tic Tmag tra tdec cand')): assert a in q;q=q.replace(a,b_)
    open(C+'tic28.py','w').write(q);subprocess.run([sys.executable,C+'tic28.py'],env={**os.environ,'GP':d},check=True);t=pd.read_csv(d+'tic.csv');t=t[t.cand==1]
    sys.path[:0]=[H,H+'../ultraviolet'];import giants_galex as GG,lens_dates as L;A=GG.A;Q={}
    for r in t.itertuples():
        for o in range(12):
            p=int(hp.ang2pix(2**o,r.tra,r.tdec,nest=True,lonlat=True))
            if (o,p) in A.U.P: Q.setdefault((o,p),[]).append((r.source_id,r.tra,r.tdec));break
    with ProcessPoolExecutor(12) as ex: a=pd.DataFrame([v for x in ex.map(A.grp,[(tuple(map(int,k)),v) for k,v in Q.items()]) for v in x]).rename(columns=dict(row='source_id'))
    s=y.drop(columns=['ra','dec']).merge(t,on='source_id').rename(columns=dict(tra='ra',tdec='dec')).set_index('source_id');a=a[(a.fov_radius<.58)&(a.sep<6)];s=s.join(a.groupby('source_id').agg(E=('E_bv','median'),w=('fuv_weight','max')),how='inner');s=s[s.w>60];f=a[(a.fuv_mag>0)&(a.fuv_magerr<.4)].sort_values('fuv_magerr').drop_duplicates('source_id').set_index('source_id');s=s.join(f[['fuv_mag','FUV_ALPHA_J2000','FUV_DELTA_J2000']])
    z=abs(np.sin(SkyCoord(s.ra.values,s.dec.values,unit='deg').galactic.b.rad));D=1000/s.parallax;E=s.E.clip(upper=1)*.86*(1-np.exp(-D*z/125));s['MF']=s.fuv_mag-5*np.log10(D)+5-7.25*E;s['off']=np.hypot((s.FUV_ALPHA_J2000-s.ra)*np.cos(np.radians(s.dec)),s.FUV_DELTA_J2000-s.dec)*3600;s=s[5*np.log10(D)-5+7.25*E+11.2<20];s.loc[~(s.off<3.5),'MF']=np.nan;s=s.reset_index()
    h=s[s.MF<12.5];u=pd.concat([h,s[~(s.MF<14)].sample(600,random_state=0)]);z=tp(u.tic.values,u.ra.values,u.dec.values);d=pd.DataFrame(dict(tic=z[0],sector=z[3]));d=d[d.sector.between(1,98)&(d.sector!=14)].sample(frac=1,random_state=0);d['n']=d.groupby('tic').cumcount();d=d[(d.n<3)|(d.tic.isin(h.tic)&(d.n<8))];J=[(int(x),int(v)) for x,v in zip(d.tic,d.sector)];G={}
    with ProcessPoolExecutor(4) as p:
        for x in p.map(L.job,[J[i::60] for i in range(60)]):
            for i,_,v in x: G.setdefault(i,[]).append(v[:2])
        R=[r for r in p.map(star,list(G.items()),chunksize=20) if r]
    s['source_id tic ra dec g teff period eccentricity m1 m2_dark parallax MF off'.split()].merge(pd.DataFrame(R,columns='tic orbits P share amp_ppm agree noise_ppm'.split()),on='tic',how='left').sort_values('source_id').round(5).to_csv(H+'spun-stretched.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0))
def say():
    from scipy.stats import fisher_exact,spearmanr
    s=pd.read_csv(H+'spun-sample.csv.gz').merge(pd.read_csv(H+'spun-waves.csv.gz'),on='tic').merge(pd.read_csv(H+'motions.csv.gz')[['source_id','W']],on='source_id',how='left');s['spins']=(s.share>.35)&(s.agree>=.6)&(s.amp_ppm>3*s.noise_ppm/80**.5)&s.P.between(.6,9);f=lambda q:f'{q.spins.sum()} of {len(q)} = {100*q.spins.mean():.1f}%';F=lambda a,b:fisher_exact([[a.spins.sum(),(~a.spins).sum()],[b.spins.sum(),(~b.spins).sum()]])[1];sg=lambda z:1.4826*np.median(abs(z-np.median(z)))
    a=s[s.kind.notna()&(s.teff<6250)];o=a[a.kind=='ordinary'];r=np.random.default_rng(0);print('stars of 5,300-6,250 K that spin in 0.6-9 d, by kind of partner; Fisher p against ordinary stars; spread of the up-and-down speed W of those that spin and those that do not (km/s)')
    for k in('ordinary','lighter','middle','heavy','lighter weight, other periods'):
        q=a[a.kind==k];v=[q.W[(q.spins==b)&q.W.notna()].values for b in(True,False)];print(f'   {k:32s}{f(q):22s} p {F(q,o):.1e};  W {sg(v[0]):.1f}+-{np.std([sg(r.choice(v[0],len(v[0]))) for _ in range(300)]):.1f} | {sg(v[1]):.1f}+-{np.std([sg(r.choice(v[1],len(v[1]))) for _ in range(300)]):.1f}')
    for x,m in((.5,.6),(.65,.6)): z=a.assign(spins=a.spins&(a.share>x));print(f'   with a wave of over {100*x:.0f}% of the changes: '+', '.join(f'{k} {f(z[z.kind==k])}' for k in('ordinary','lighter','middle','heavy')))
    u=s[s.uv_deep.astype(bool)&s.tic.notna()].copy();u.loc[~(u.off<3.5),'MF']=np.nan;B=[(-9,11.2,'white dwarf of M_FUV under 11.2 (15,000 K)'),(11.2,12.5,'11.2-12.5'),(12.5,14,'12.5-14 (a spinning star can do this itself)'),(14,30,'fainter')];cold=u[~(u.MF<14)];print('\nstars looked at deeply in the far ultraviolet (under 6,350 K), by what is seen there')
    for lo,hi,n in B: q=u[(u.MF>=lo)&(u.MF<hi)];print(f'   {n:48s}{f(q)}')
    print(f'   {"nothing":48s}{f(u[u.MF.isna()])}');h=u[u.MF<12.5].copy();h['age_myr']=age(h.MF.values,h.m2_dark.values);w=u[u.MF<11.2];print(f'   under 11.2 against all the rest: p {F(w,u[~(u.MF<11.2)]):.1e}')
    for n,q in(('partner 0.33-0.505 Msun',w[w.m2_dark<.505]),('0.505-0.59',w[w.m2_dark.between(.505,.59)]),('0.59-0.75',w[w.m2_dark>.59])): c=u[~(u.MF<12.5)&u.m2_dark.between(q.m2_dark.min(),q.m2_dark.max())];print(f'      {n}: hot {f(q)}, cold {f(c)}')
    print('\nthe white dwarf\'s age and the star\'s turn (M_FUV under 12.5): share that spin, median period, Barnes\'s period for a single star of that age and temperature')
    h['single']=single(h.teff,h.age_myr)
    for lo,hi in((0,15),(15,40),(40,80),(80,115),(115,160),(160,250),(250,900)):
        q=h[h.age_myr.between(lo,hi)];z=q[q.spins];print(f'   {lo:4d}-{hi:<4d} Myr {f(q):20s} median P {z.P.median():.2f} d, single {z.single.median():.2f}' if len(z) else f'   {lo}-{hi} {f(q)}')
    z=h[h.spins];print(f'   {len(z)} spinners: rank correlation of period and age {spearmanr(z.P,z.age_myr)[0]:.2f} (p {spearmanr(z.P,z.age_myr)[1]:.1e}), of period and temperature {spearmanr(z.P,z.teff)[0]:.2f} (p {spearmanr(z.P,z.teff)[1]:.1e})')
    y=z[z.age_myr>80];q=np.log(y.P/y.single);print(f'   older than 80 Myr: {len(y)}, period over a single star\'s: median {np.exp(q.median()):.2f}, middle half {np.exp(q.quantile(.25)):.2f}-{np.exp(q.quantile(.75)):.2f}')
    sd=lambda a:np.std(np.log(y.P.values/single(y.teff.values,a)));r=np.random.default_rng(1);R=[sd(r.permutation(y.age_myr.values)) for _ in range(5000)];T=[np.std(np.log(y.P.values/single(r.permutation(y.teff.values),y.age_myr.values))) for _ in range(5000)];print(f'      scatter of its logarithm {sd(y.age_myr.values):.3f}; with the ages dealt out anew {np.mean(R):.3f}, as small in {100*np.mean(np.array(R)<=sd(y.age_myr.values)):.2f}% of deals; with the temperatures dealt anew {np.mean(T):.3f}, {100*np.mean(np.array(T)<=sd(y.age_myr.values)):.2f}%')
    for nme,k in(('under 6,000 K',z.teff<6000),('over 6,000 K',z.teff>=6000)):
        q=z[k&(z.age_myr>15)];b=[];
        for i in range(400): v=q.sample(frac=1,replace=i>0,random_state=i);b.append(np.polyfit(np.log10(v.age_myr),np.log10(v.P),1)[0])
        print(f'   {nme}, over 15 Myr: {len(q)}, period grows as age to the {b[0]:.2f} +- {np.std(b):.2f}')
    S=pd.read_csv(H+'spun-stretched.csv.gz');e=[.1,.15,.2,.3,.45,.75];print(f'\nstretched orbits, e 0.1-0.75, partners of 0.36-0.66 Msun: {len(S)} looked at deeply; white dwarfs of M_FUV under 11.2 by e: '+', '.join(f'{x}-{y} {(q.MF<11.2).sum()} of {len(q)}' for x,y in zip(e[:-1],e[1:]) for q in [S[S.eccentricity.between(x,y)]]));S=S[S.P.notna()].copy();S['spins']=(S.share>.35)&(S.agree>=.6)&(S.amp_ppm>3*S.noise_ppm/80**.5)&S.P.between(.6,9);hs,cs=S[S.MF<11.2],S[~(S.MF<14)]
    print(f'   spin: under 11.2 {f(hs)}; 11.2-12.5 {f(S[S.MF.between(11.2,12.5)])}; none under 14 {f(cs)}; first against last p {F(hs,cs):.1e}; under 11.2 by e: '+', '.join(f'{x}-{y} {f(hs[hs.eccentricity.between(x,y)])}' for x,y in zip(e[:-1],e[1:])))
    v=S[(S.MF<12.5)&S.spins].copy();v['age_myr']=age(v.MF.values,v.m2_dark.values);v['single']=single(v.teff,v.age_myr);q=v[v.age_myr>80];x=np.log(q.P/q.single);sd=lambda a:np.std(np.log(q.P.values/single(q.teff.values,a)));r=np.random.default_rng(1);R=[sd(r.permutation(q.age_myr.values)) for _ in range(5000)]
    print(f'   {len(v)} spinners: rank correlation of period and age {spearmanr(v.P,v.age_myr)[0]:.2f} (p {spearmanr(v.P,v.age_myr)[1]:.1e}); {len(q)} older than 80 Myr keep {np.exp(x.median()):.2f} of a single star\'s period, middle half {np.exp(x.quantile(.25)):.2f}-{np.exp(x.quantile(.75)):.2f}, scatter {sd(q.age_myr.values):.3f} against {np.mean(R):.3f} with ages dealt anew (as small in {100*np.mean(np.array(R)<=sd(q.age_myr.values)):.2f}%)')
    h.sort_values('age_myr')[['source_id','tic','g','teff','m1','m2_dark','period','eccentricity','MF','age_myr','spins','P','share','agree','amp_ppm','single']].round(3).to_csv(H+'spun-hot.csv',index=False,lineterminator='\n')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#898781','text.color':'#0b0b0b','axes.labelcolor':'#52514e','xtick.color':'#52514e','ytick.color':'#52514e'})
    fg,ax=plt.subplots(1,2,figsize=(12.5,5));A=ax[0];t=np.logspace(.9,2.85,60)
    for k,c,T,l in((z.teff<6000,'#eb6834',5750,'5,300 to 6,000 K'),(z.teff>=6000,'#2a78d6',6200,'6,000 to 6,350 K')): A.plot(z.age_myr[k].clip(lower=6),z.P[k],'o',color=c,ms=7,mec='white',mew=1,label=l);A.plot(t[t>60],single(T,t)[t>60],'-',color=c,lw=2,alpha=.6)
    A.set_xscale('log');A.set_yscale('log');A.set_xticks([10,30,100,300],['10','30','100','300']);A.set_yticks([.5,1,2,5,10],['0.5','1','2','5','10']);A.minorticks_off();A.set_xlabel('Time since the white dwarf was laid bare (million years)');A.set_ylabel('The star turns once in (days)');A.set_title('Fed stars slow down as newborn ones do',loc='left',fontsize=12);A.legend(frameon=False,loc='upper left',handletextpad=.2);A.annotate('lines: single stars\nof that age',(110,single(5750,110)),(29,6.2),color='#52514e',arrowprops=dict(arrowstyle='-',color='#898781'))
    A=ax[1];G=[('hot white\ndwarf',u[u.MF<11.2]),('warm',u[u.MF.between(11.2,12.5)]),('faint',u[u.MF.between(12.5,14)]),('none seen',u[~(u.MF<14)])];p=[q.spins.mean() for _,q in G];A.bar(range(4),[100*v for v in p],color='#2a78d6',width=.62);A.errorbar(range(4),[100*v for v in p],[100*(v*(1-v)/len(q))**.5 for v,(_,q) in zip(p,G)],fmt='none',color='#52514e',lw=1)
    for i,(v,(_,q)) in enumerate(zip(p,G)): A.text(i+.05,100*v+100*(v*(1-v)/len(q))**.5+1.5,f'{q.spins.sum()} of {len(q):,}',ha='center')
    A.set_xticks(range(4),[n for n,_ in G]);A.set_ylabel('Stars that turn in under 9 days (%)');A.set_title('By the ultraviolet light of the partner',loc='left',fontsize=12);plt.tight_layout();plt.savefig(H+'spun.png',dpi=110)
if __name__=='__main__': globals()[sys.argv[1]]()
