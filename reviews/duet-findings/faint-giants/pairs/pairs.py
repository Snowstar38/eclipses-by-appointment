"""Giants of Gaia DR4 whose unseen partner is an eclipsing pair: the steps between the searches.  Order of work, from the repository root with GP=<a cache folder> (default ~/.cache/duet-giant-pairs/A):
  pairs.py pool A | B      A: giants under 16 Rsun, orbits over 20 d, partner over 0.95 Msun (giant 1.2, tilt 60 deg), and 6,000 with partners under 0.4 to compare; B: partners of 0.65-0.95, and giants of 16-26 Rsun with heavy ones
  tic.py; sectors.py; fetch.py; bls.py       (12 min);  pairs.py weak and coh.py c3.csv coh3.csv for the weaker dips
  pairs.py cand; coh.py c1.csv coh1.csv; pairs.py cubes; ../../clusters/on_star.py cu.csv place.csv (30 min; split it); pairs.py placed      where on the sky the light goes
  pairs.py multiples; pairs.py late; fetch.py all; pairs.py newest; pairs.py merge; stage.py; multiples and stage.py again; post.py         which multiple of the period, all sectors, the full-frame cubes of sectors 99-111, clocks, masses
  inject.py; pairs.py rates; pairs.py table; figure.py
The sealed forecasts are sealed-1.csv and sealed-2.csv, what the cubes then showed blind-output.txt."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));H=os.path.dirname(os.path.abspath(__file__))+'/'
import re,glob,numpy as np,pandas as pd
W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-giant-pairs/A'))+'/';D=H+'../../'
def pool(which):
    sys.path.insert(0,H+'..');import dark_partners as DP;os.makedirs(W,exist_ok=True);d=DP.export();d=d[~d.solution_type.str.contains('Puls')].copy();m=np.full(len(d),.5)
    for _ in range(80): m=(d.fm*(1.2+m)**2)**(1/3)/.866
    d['m60']=m;d=d[d.period>20];a=d[d.R1<16];A=pd.concat([a[a.m60>.95].assign(kind='heavy'),a[a.m60<.4].sample(6000,random_state=1).assign(kind='light')])
    if which=='B': b=d[d.g<14.3];A=pd.concat([b[(b.R1<16)&b.m60.between(.65,.95)].assign(kind='middling'),b[b.R1.between(16,26)&(b.m60>.95)].assign(kind='big')]).loc[lambda x:~x.source_id.isin(A.source_id)]
    A.to_pickle(W+'sample.pkl');print(A.kind.value_counts().to_dict())
def table(): return pd.read_pickle(W+'sample.pkl').drop_duplicates('source_id').set_index('source_id')
def cand():
    b=pd.read_csv(W+'bls.csv').join(table()[['kind','m60','R1','T','period','g','ra','dec']],on='source_id');h=np.round(b.f/.002);b['crowd']=h.map(h.value_counts());b.to_pickle(W+'b.pkl');c=b[(b.z>45)&((b.P<6.2)|((b.P<8.3)&(b.crowd<60)&(b.z>80)))];c.to_csv(W+'c1.csv',index=False);print(len(b),'searched,',len(c),'to look at')
def weak():
    """the weaker dips (14-45), of which only those whose clock follows Gaia were placed on the sky; they stay out of the rates"""
    b=pd.read_pickle(W+'b.pkl');b[(b.z>14)&~b.source_id.isin(pd.read_csv(W+'c1.csv').source_id)&((b.P<6.2)|(b.crowd<100))].to_csv(W+'c3.csv',index=False)
def cubes():
    o=pd.concat([pd.read_csv(f) for f in glob.glob(W+'coh*.csv')]);o=o[(o.S>80)&(o.S/o.S_sin>.9)&(o.agree>.6)];s=table();t=pd.read_csv(W+'tic.csv').set_index('source_id').tic;j=pd.read_pickle(W+'jobs.pkl').groupby('source_id').sector.apply(list);r=[]
    for k in o.itertuples(): i=k.source_id;S=[x for x in j[i] if x>26][-2:] or j[i][-2:];r.append(dict(tic=t[i],ra=s.ra[i],dec=s.dec[i],P=k.P,T0=k.T0,dur_h=k.w_d*24,sectors='|'.join(map(str,S)),source_id=i))
    pd.DataFrame(r).to_csv(W+'cu.csv',index=False);print(len(r))
def placed():
    p=pd.concat([pd.read_csv(f) for f in glob.glob(W+'place*.csv')]);c=pd.concat([pd.read_csv(f) for f in glob.glob(W+'cu*.csv')]).drop_duplicates('tic').set_index('tic');p=p[p.tic.isin(c.index)].copy();p['source_id']=c.source_id.astype('int64').loc[p.tic].values;p['snr']=pd.to_numeric(p.snr,errors='coerce');p=p[p.snr>4].drop_duplicates(['tic','sector']);g=p.groupby('source_id').agg(n=('sector','size'),snr=('snr','max'),dx=('dx','median'),dy=('dy','median'));g['off']=21*np.hypot(g.dx,g.dy);g['kind']=table().kind.reindex(g.index);g['on']=(g.off<5.5)&(g.snr>8);g.round(3).to_csv(W+'placed.csv');print(g.groupby('kind').on.agg(['size','sum']))
def multiples():
    import alias,coh;from concurrent.futures import ProcessPoolExecutor
    g=pd.read_csv(W+'placed.csv').set_index('source_id');o=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(W+'coh*.csv'))]).drop_duplicates('source_id').set_index('source_id');I=coh.index();s=table();J=[];Q=pd.read_csv(W+'stage.csv').set_index('source_id') if os.path.exists(W+'stage.csv') else None     # second round: with the clock's own swing taken out
    for i in g[(g.off<7)&(g.snr>4.5)].index:
        P,T,k=o.P[i],o['T0'][i],0.
        if Q is not None and i in Q.index and Q.k[i]/Q.ek[i]>3.5 and .1<Q.k[i]<3: P,T,k=Q.P[i],Q['T0'][i],Q.k[i]
        J.append((int(i),P,T,k,s.loc[i],I[i]))
    with ProcessPoolExecutor(4) as p: R=list(p.map(alias.star,J))
    pd.DataFrame([dict(source_id=i,P0=P,times=round(p/P,4),P=p) for i,P,p,S in R]).to_csv(W+'alias.csv',index=False);print(len(R))
def late():
    import tess_stars2px as T;a=pd.read_csv(W+'alias.csv').source_id.values;s=table();t=pd.read_csv(W+'tic.csv').set_index('source_id').tic;r=T.tess_stars2px_function_entry(np.arange(len(a)),s.ra[a].values,s.dec[a].values);x=pd.DataFrame(dict(source_id=a[r[0]],sector=r[3]));x[x.sector.between(99,111)].to_csv(W+'late.csv',index=False);x=x[x.sector<99].copy();x['tic']=x.source_id.map(t).astype(int);x.to_pickle(W+'jobs_all.pkl');print(len(x),'star-sectors')
def _new(a):
    i,s,ra,de=a;fn=W+f'late-{i}-{s}.npz'
    if os.path.exists(fn): return 'have'
    for k in range(2):
        try:
            z=CL(s,ra,de)
            if z is None: return 'no cube'
            t,f=z[:2];o=np.argsort(t);t,f=t[o],f[o];j=np.floor(t*48).astype(int);u,st=np.unique(j,return_index=True);n=np.diff(np.r_[st,len(t)]);np.savez(fn,t=np.add.reduceat(t,st)/n,f=np.add.reduceat(f,st)/n);return 'read'
        except Exception as e: r=repr(e)[:70]
    return r
def newest():
    global CL
    from concurrent.futures import ProcessPoolExecutor
    f=D+'timing/cube_retime.py';g={'__file__':f};exec(open(f).read().split('rows = []')[0],g);CL=g['cube_lc'];s=table();x=pd.read_csv(W+'late.csv')
    with ProcessPoolExecutor(6) as p: print(pd.Series(list(p.map(_new,[(int(r.source_id),int(r.sector),s.ra[r.source_id],s.dec[r.source_id]) for r in x.itertuples()]))).value_counts().to_dict())
def merge():
    o=W+'lcall/qlp.npz';p=W+'lcall/0000.npz'
    if not os.path.exists(o): os.rename(p,o)
    d=dict(np.load(o));A={k:[d[k]] for k in d};e=np.r_[0,np.cumsum(d['n'])];Q=[d['k'][e[j]:e[j+1]] for j in range(len(d['n']))]
    low={i:min(np.nanpercentile(q/np.nanmedian(q),.5) for q,k in zip(Q,d['id']) if k==i)-.04 for i in np.unique(d['id'])}      # frames spoilt by the pointing go far below the star's own eclipses
    for f in sorted(glob.glob(W+'late-*.npz')):
        m=re.search(r'late-(\d+)-(\d+)\.npz',f);z=np.load(f);t,x=z['t'],z['f'].astype('f4');g=np.isfinite(t)&np.isfinite(x)&(x/np.nanmedian(x)>low[int(m[1])]);t,x=t[g],x[g]
        if len(t)<200: continue
        for k,v in dict(id=[int(m[1])],s=[int(m[2])],n=[len(t)],t=t,f=x,k=x).items(): A[k].append(np.asarray(v))
    np.savez(p,**{k:np.concatenate([np.asarray(v,dtype=A[k][0].dtype) for v in A[k]]) for k in A});print(len(A['id'])-1,'sectors added')
def ecl(P,M):
    """chance that a pair of two like main-sequence stars, M together, shows an eclipse"""
    m=M/2;R=np.where(m<1,m**.88,m**.6);return np.minimum(1.8*R/(4.208*M**(1/3)*P**(2/3)),.9)
def searched():
    L=[]
    for f in [W,W[:-2]+'B/']:
        if os.path.exists(f+'b.pkl') and os.path.exists(f+'placed.csv'):
            b=pd.read_pickle(f+'b.pkl');g=pd.read_csv(f+'placed.csv').set_index('source_id');P=pd.read_csv(f+'alias.csv').set_index('source_id').P;c=pd.read_csv(f+'coh1.csv');c=c[(c.S>80)&(c.S/c.S_sin>.9)&(c.agree>.6)];b['on']=b.source_id.isin(g[g.on].index)&b.source_id.isin(c.source_id)&~b.source_id.isin(NOT);b['Pin']=b.source_id.map(P).fillna(b.P);b.loc[b.Pin<.25,'Pin']*=2;s=pd.read_pickle(f+'sample.pkl').drop_duplicates('source_id').set_index('source_id');b['Tg']=b.source_id.map(s['T']);L.append(b)
    return pd.concat(L)
NOT=[2167357737298995584]     # its 4.07-d "pair" is a fifth of its own 20.35-d orbit, on which the giant eclipses
def rates():
    b=searched();b=b[b.kind!='big'];q=pd.read_csv(H+'inject.csv').groupby('Mp').ok.mean();r=np.random.default_rng(0);O=[]
    for nm,c in(('giants under 5,600 K',b.Tg<5600),('hotter',b.Tg>=5600)):
        O.append(nm)
        for lo,hi in((0,.4),(.65,.8),(.8,.95),(.95,1.2),(1.2,1.6),(1.6,2.2),(2.2,3),(3,5)):
            k=b[c&(b.m60>=lo)&(b.m60<hi)];n=int(k.on.sum());N=len(k)
            if not N: continue
            w=np.where(k.on,1/ecl(k.Pin,k.m60),0);e=np.interp(k.m60[k.on].mean() if n else lo,q.index,q.values);bt=[r.choice(w,N).mean() for _ in range(500)];O.append(f'  partner {lo}-{hi} Msun: {n} of {N} giants, {100*n/N:.2f} +- {100*n**.5/N:.2f}%'+(f'; would be seen {e:.2f} of the time if it eclipses; close pairs at any tilt {100*w.mean()/e:.0f} +- {100*np.std(bt)/e:.0f}%' if lo>=1.2 else ''))
    print('\n'.join(O));open(H+'rates-output.txt','w').write('\n'.join(O)+'\n')
def table_():
    """giants-with-pairs.csv: every on-star one, both samples"""
    L=[]
    for f in (W,W[:-2]+'B/'):
        if not os.path.exists(f+'placed.csv'): continue
        s=pd.read_pickle(f+'sample.pkl').drop_duplicates('source_id').set_index('source_id');g=pd.read_csv(f+'placed.csv').set_index('source_id');c=pd.concat([pd.read_csv(x) for x in sorted(glob.glob(f+'coh*.csv'))]).drop_duplicates('source_id').set_index('source_id');t=pd.read_csv(f+'tic.csv').set_index('source_id').tic;q=pd.read_csv(f+'stage.csv').set_index('source_id');p=pd.read_csv(f+'post.csv').set_index('source_id')
        a=pd.read_csv(f+'alias.csv').set_index('source_id').P
        for i in g[(g.off<7)&(g.snr>4.5)].index:
            if i in NOT or s.kind[i]=='light': continue
            r=s.loc[i];o=dict(source_id=i,tic=int(t[i]),ra=round(r.ra,5),dec=round(r.dec,5),G=round(r.g,2),giant_period=round(r.period,3),giant_e=round(r.eccentricity,3) if np.isfinite(r.eccentricity) else np.nan,giant_K1=round(r.k1,2),giant_R=round(r.R1,1),partner_least=round(r.m60,2),pair_period=round(a[i]*(2 if a[i]<.25 else 1),6),depth_ppt=round(1e3*c.dep[i],1),off_arcsec=round(g.off[i],1),image_snr=round(g.snr[i],1))
            if i in q.index and q.n[i]>=5:
                z=q.loc[i];ok=z.k/z.ek>3.5 and .1<z.k<3;o.update(times=int(z.n),k=round(z.k,2),k_err=round(z.ek,2),chi2_steady=round(z.raw0,1),chi2_swing=round(z.raw,1),clock='follows Gaia' if ok else '')
                if ok:
                    u=p.loc[i];o.update(pair_period=round(z.P,7),T0_btjd=round(z['T0'],4),**{n:round(u[n],2) for n in('k_lo','k_mid','k_hi','Mg_lo','Mg_mid','Mg_hi','Mp_lo','Mp_mid','Mp_hi')})
            o['standing']='solid' if o.get('clock') or r.m60>2.2 else 'may be a neighbour';L.append(o)
    d=pd.DataFrame(L).sort_values(['standing','partner_least'],ascending=[False,False]);d.to_csv(H+'giants-with-pairs.csv',index=False,lineterminator='\n');print(d.groupby(['standing',d.clock=='follows Gaia']).size(),len(d))
if __name__=='__main__': globals()[dict(table='table_').get(sys.argv[1],sys.argv[1])](*sys.argv[2:])
