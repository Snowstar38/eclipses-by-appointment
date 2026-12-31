"""Is the third star of a hidden-pair triple bright or dark?  The pair's eclipses at 3.4 and 4.6 microns (NEOWISE's single exposures, 2013-24) against the same eclipses in TESS.
A bright lone star swamps a pair of redder dwarfs in TESS's light more than in the infrared, so the eclipses come out two or three times deeper there; a pair that gives all the light itself shows them about equal.
infrared_depth.py fetch [R...]   NEOWISE at the stars of STARS (15 min, network): infrared-epochs.csv.gz
infrared_depth.py shapes         TESS's folded eclipses (TGLC's deblended light, or QLP's): /tmp/infrared-shapes.pkl (3 min, network, astropy)
infrared_depth.py ratio          TESS's shape fitted to the infrared light, one factor for both eclipses and one for each: infrared-depth.csv, infrared-depth-output.txt
STARS: every star of odds.csv with odds over 10 for a dark third body that has eclipse times, and controls with odds of 0.02-3."""
import os,sys,time,pickle,numpy as np,pandas as pd
os.environ['OMP_NUM_THREADS']='1'
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../';sys.path[:0]=[H,H+'../turning',H+'../../ffi-pixels',H+'../../infrared',R+'2026-12-19-dr4-fold-review/scripts']
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
PK='/tmp/infrared-shapes.pkl'
def stars():
    o=pd.read_csv(H+'odds.csv');t=pd.read_csv(H+'infrared-epochs.csv.gz',usecols=['id']) if os.path.exists(H+'infrared-epochs.csv.gz') else None
    if t is not None: return sorted(t.id.unique())
    a=o[o.odds>10].review_id.tolist()+'R7684 R7839 R7963 R8179 R8108'.split();c=o[(o.odds<3)&(o.odds>.02)&(o.gaia_g_mag<14.5)&(o.secondary_depth_ppt>0)&(o.period_days<4)];c=c[c.depth_ppt.between(40,600)].sort_values('significance',ascending=False).review_id.head(50);return a+[x for x in c if x not in a]
B='https://nasa-irsa-wise.s3.amazonaws.com/wise/neowiser/catalogs/p1bs_psd/healpix_k5/'
C=['mjd','w1mpro','w1sigmpro','w2mpro','w2sigmpro','w1rchi2','w2rchi2','cc_flags','qual_frame','qi_fact','saa_sep','moon_masked']
def nest(ra,de,k=5):
    N=2**k;z=np.sin(np.radians(de));t=(ra%360)/90;a=abs(z)
    if a<=2/3:
        x=N*(.5+t);y=N*z*.75;jp=int(x-y);jm=int(x+y);p=jp//N;m=jm//N;f=(p|4) if p==m else (p if p<m else m+8);ix=jm&(N-1);iy=N-(jp&(N-1))-1
    else:
        n=int(t);n=min(n,3);u=t-n;s=N*np.sqrt(3*(1-a));jp=min(int(u*s),N-1);jm=min(int((1-u)*s),N-1)
        if z>=0: f=n;ix=N-jm-1;iy=N-jp-1
        else: f=n+8;ix=jp;iy=jm
    r=0
    for i in range(k): r|=((ix>>i)&1)<<(2*i)|((iy>>i)&1)<<(2*i+1)
    return f*N*N+r
def year(a):
    i,ra,de,yr=a;k5=nest(ra,de);u=B+f'{yr}/neowiser-healpix_k5-{yr}.parquet/healpix_k0={k5//1024}/healpix_k5={k5}/part0.snappy.parquet'
    try: f=small_parquet.File(u)
    except FileNotFoundError: return None
    O=[]
    for g in range(len(f.rg)):
        d=f.col(g,'dec');k=np.flatnonzero(abs(d-de)<2.5/3600)
        if not len(k): continue
        r=f.col(g,'ra')[k];k=k[abs((r-ra+180)%360-180)*np.cos(np.radians(de))<2.5/3600]
        if len(k): O.append(pd.DataFrame({c:f.col(g,c)[k] for c in C}))
    return pd.concat(O).assign(id=i) if O else None
def fetch():
    global small_parquet
    import small_parquet;o=pd.read_csv(H+'odds.csv').set_index('review_id');L=sys.argv[2:] or stars();J=[(i,o.ra_deg[i],o.dec_deg[i],y) for i in L for y in [f'year{n}' for n in range(1,12)]+['addendum']]
    with ProcessPoolExecutor(5) as p: a=pd.concat([x for x in p.map(year,J,chunksize=12) if x is not None])
    save(a)
def save(a):
    a=a[(a.qual_frame>0)&(a.qi_fact>0)&(a.saa_sep>0)].copy();cc=a.cc_flags.apply(lambda s:s.decode() if isinstance(s,bytes) else str(s))
    for j,b in enumerate(('w1','w2')): bad=~((cc.str[j]=='0')&(a[b+'rchi2']<5)&a[b+'sigmpro'].notna());a.loc[bad,[b+'mpro',b+'sigmpro']]=np.nan
    a=a[a.w1mpro.notna()|a.w2mpro.notna()][['id','mjd','w1mpro','w1sigmpro','w2mpro','w2sigmpro']].drop_duplicates(['id','mjd']).sort_values(['id','mjd']);a.to_csv(H+'infrared-epochs.csv.gz',index=False,compression=dict(method='gzip',mtime=0));print(len(a),'exposures of',a.id.nunique())
def shape(i):
    r=h.loc[i];x=t.get(int(r.tic))
    if x is None or (x.second==0).sum()<4: return i,'no times'
    P,T0=L.ephem(x);S=sorted(set(x.sector));O=[];n=0
    for s in S[::max(1,len(S)//6)]:
        if n>=5: break
        z=W.qlp(int(r.tic),s) if s<=98 else None;src='qlp'
        if z is None and s<=55:
            for c,k,_,_ in FW.locate(s,r.ra_deg,r.dec_deg):
                z=W.tglc(int(r.gaia_dr3),s,c,k);src='tglc'
                if z: break
        if not z: continue
        a,y=z[0],z[1].astype(float);k=np.argsort(a);a,y=a[k],y[k];half=min(.75*P,.8);u=[v for v in np.arange(a[0],a[-1]+.3,.2) if (abs(a-v)<half).sum()>12]
        if len(u)<5: continue
        y=y/np.interp(a,u,[np.percentile(y[abs(a-v)<half],65) for v in u])-1;q=x[(x.sector==s)&(x.second==0)];n0=np.round((a-T0)/P);d=np.median(q.btjd-T0-np.round((q.btjd-T0)/P)*P) if len(q) else 0;O.append((s,src,((a-T0-d)/P)%1,y));n+=1
    if not O: return i,'no light'
    c=x[x.second==0];w=1/np.hypot(c.err_d,.002);cc=np.round((c.btjd-T0)/P);return i,dict(P=P,T0=T0,line=np.polyfit(cc,c.btjd,1,w=w),src=[o[1] for o in O],p=np.concatenate([o[2] for o in O]),y=np.concatenate([o[3] for o in O]),last=c.btjd.max(),first=c.btjd.min())
def shapes():
    global W,FW,L,h,t
    import sweep as W,ffi_wcs as FW,later_light as L
    h=pd.concat([pd.read_csv(R+x+'/host-stars.csv',low_memory=False) for x in('2026-12-28-hidden-pairs','2026-12-28-more-hidden-pairs','2026-12-29-fainter-pairs')]).drop_duplicates('review_id').set_index('review_id');t=pd.concat([L.light_times(),pd.read_csv(H+'times-new.csv.gz')]);t=dict(list(t[np.isfinite(t.btjd)].groupby('tic')))
    with ProcessPoolExecutor(4) as p: D=dict(p.map(shape,stars()))
    pickle.dump(D,open(PK,'wb'));print(len(D),pd.Series([v if isinstance(v,str) else v['src'][0] for v in D.values()]).value_counts().to_dict())
def rob(A,y,e,c=2.5):
    w=np.ones(len(y))
    for _ in range(12): W=w/e;k=np.linalg.lstsq(A*W[:,None],y*W,rcond=None)[0];r=(y-A@k)/e;w=1/np.sqrt(1+(r/c)**2)
    s=max(1,1.4826*np.median(abs(r)));return k,s*np.sqrt(np.diag(np.linalg.pinv((A*W[:,None]).T@(A*W[:,None])))),s
def ratio():
    import eclib as E;o=pd.read_csv(H+'odds.csv').set_index('review_id');D=pickle.load(open(PK,'rb'));N=pd.read_csv(H+'infrared-epochs.csv.gz');O=[]
    for i,g in N.groupby('id'):
        v=D.get(i)
        if not isinstance(v,dict) or g.w1mpro.notna().sum()<60 or g.w2mpro.notna().sum()<30: continue
        P,T0=v['P'],v['T0'];nb=int(np.clip(P*1440/25,50,400));ph=(np.arange(nb)+.5)/nb;p,y=v['p'],v['y'];j=(p*nb).astype(int);m=np.array([np.median(y[j==q]) if (j==q).sum()>2 else np.nan for q in range(nb)]);ok=np.isfinite(m);m=np.interp(ph,np.r_[ph[ok]-1,ph[ok],ph[ok]+1],np.tile(m[ok],3));m=np.convolve(np.r_[m[-1],m,m[0]],[.25,.5,.25],'valid')
        s=v['line'];q=((g.mjd.values-57000+.5+69.2/86400));q=q+E.bary_delay(q,o.ra_deg[i],o.dec_deg[i]);tb=(v['first']+v['last'])/2
        lvl=np.percentile(m,70);t=np.minimum(m-lvl,0);t[t>-.12*np.ptp(m)]=0;half=((ph<.25)|(ph>.75))
        def phase(h): return ((q-s[1]-h/24*(tb-q)/2200)/s[0])%1
        def bad(h):
            c=0;pp=phase(h);f=np.interp(pp,np.r_[ph-1,ph,ph+1],np.tile(t,3))
            for B in('w1','w2'):
                k=g[B+'mpro'].notna().values;F=g[B+'mpro'].values.astype(float)[k];F=10**(-.4*(F-np.median(F)));e=np.hypot(g[B+'sigmpro'].values.astype(float)[k]*.921,.01);S=np.floor(q[k]/90);Z=np.stack([S==u for u in np.unique(S)],1).astype(float);r=(F-np.c_[Z,f[k]]@rob(np.c_[Z,f[k]],F,e)[0])/e;c+=np.minimum(r*r,16).sum()
            return c
        G=np.arange(-4,4.01,.25);G=G[abs(G)<.12*P*24];c0=[bad(h) for h in G];drift=G[int(np.argmin(c0))] if min(c0)<bad(0.)-12 else 0.;pp=phase(drift)      # the clock may have run off by the years before TESS
        f=lambda z:np.interp(pp,np.r_[ph-1,ph,ph+1],np.tile(z,3));t1,t2=f(t*half),f(t*~half);row=dict(review_id=i,P=P,MG=o.MG[i],odds=o.odds[i],light3=o.ordinary_light[i],drift_h=drift,depth=-1e3*(t*half).min(),second=-1e3*(t*~half).min(),wave=1e3*(np.percentile(m,90)-lvl),src=v['src'][0])
        for B in('w1','w2'):
            k=g[B+'mpro'].notna().values;F=g[B+'mpro'].values.astype(float)[k];F=10**(-.4*(F-np.median(F)));e=np.hypot(g[B+'sigmpro'].values.astype(float)[k]*.921,.01);S=np.floor(q[k]/90);Z=np.stack([S==u for u in np.unique(S)],1).astype(float);Z=Z[:,Z.sum(0)>0]
            a,ae,sd=rob(np.c_[Z,(t1+t2)[k]],F,e);row.update({B+'_ratio':a[-1],B+'_err':ae[-1],B+'_n':int(k.sum())})
            if B=='w1' and (t*~half).min()<-.003: b,be,_=rob(np.c_[Z,t1[k],t2[k]],F,e);row.update(w1_first=b[-2],w1_first_err=be[-2],w1_second=b[-1],w1_second_err=be[-1])
            elif B=='w1': bx=((abs(pp-.5)<.03)[k]).astype(float);b,be,_=rob(np.c_[Z,t1[k],-bx],F,e);row.update(w1_unseen_second=1e3*b[-1],w1_unseen_err=1e3*be[-1])
        O.append(row)
    x=pd.DataFrame(O);x['ratio']=(x.w1_ratio/x.w1_err**2+x.w2_ratio/x.w2_err**2)/(x.w1_err**-2+x.w2_err**-2);x['err']=(x.w1_err**-2+x.w2_err**-2)**-.5;x=x.sort_values('light3',ascending=False);x.round(3).to_csv(H+'infrared-depth.csv',index=False);k=x[(x.err<.35)&(x.wave<.5*x.depth)];L=['%d stars, %d with the ratio known to 0.35 and no strong wave'%(len(x),len(k))]
    for n,a in(('lone star gives over 85% if ordinary',k[k.light3>.85]),('60 to 85%',k[k.light3.between(.6,.85)]),('20 to 60%',k[k.light3.between(.2,.6)]),('under 20%',k[k.light3<.2])): L.append('%-38s n %3d  middle ratio %.2f (half of them %.2f to %.2f); under 1.4: %s'%(n,len(a),a.ratio.median(),a.ratio.quantile(.25),a.ratio.quantile(.75),', '.join('%s %.2f +- %.2f'%tuple(v) for v in a[a.ratio+a.err<1.4][['review_id','ratio','err']].values[:12]))) if len(a) else 0
    a=k[k.odds>10];L.append('odds over 10 for a dark third body: %d; ratio past 1.4 by two errors in %d'%(len(a),(a.ratio-2*a.err>1.4).sum()));pd.set_option('display.width',300);L.append(x.round(2).to_string(index=False));open(H+'infrared-depth-output.txt','w').write('\n\n'.join(L)+'\n');print('\n'.join(L[:-1]))
if __name__=='__main__': dict(fetch=fetch,shapes=shapes,ratio=ratio)[sys.argv[1]]()
