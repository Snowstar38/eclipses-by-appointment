"""Pulsating stars beside giants: fast sine waves (3.5-23.9 a day) in the half-hour light that fetch.py keeps, for all the giants of pairs.py's two samples: pulse-search.csv in the cache.
Order: pulses.py 0/1; found; fetch.py all (GP=.../D); clocks; places; pulse_place.py pulse-places.csv placed-0.csv (split it: 20 min on 4 cores); census.   test: leave a visit out and foretell it.
A sector's spectrum is divided by its own running middle; the spectra are summed over the sectors."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,time,numpy as np,pandas as pd;from concurrent.futures import ProcessPoolExecutor
W=[os.path.expanduser(f'~/.cache/duet-giant-pairs/{x}/') for x in 'AB'];DF=.01;NF=int(48/DF);F=np.arange(NF//2+1)*DF;U=(F>3.5)&(F<23.95)
def spec(t,f):
    """power over its running middle, on the grid F, and the amplitude spectrum in ppt"""
    from bls import detr
    g=np.isfinite(f)&(f>0);t,f=t[g],f[g].astype(float)
    if len(t)<300: return None
    f=f/np.median(f);r=f/detr(t,f,.3)-1;s=1.4826*np.median(np.abs(r));g=np.abs(r)<4.5*s;t,r=t[g],r[g];r=r-r.mean();j=np.round(t*48).astype(np.int64);j-=j[0];y=np.zeros(max(NF,j[-1]+1));np.add.at(y,j,r)
    if len(y)>NF: y=y[:NF]
    A=np.abs(np.fft.rfft(y))*2/len(r);p=A**2;k=301;q=np.pad(p[U],k//2,mode='reflect')[::1];m=np.median(np.lib.stride_tricks.sliding_window_view(q,k)[::20],1);m=np.interp(np.arange(U.sum()),np.arange(len(m))*20,m);return p[U]/m*np.log(2),A[U]*1000
def shard(fn):
    d=np.load(fn);e=np.r_[0,np.cumsum(d['n'])];G={};O=[]
    for j,i in enumerate(d['id']): G.setdefault(int(i),[]).append(j)
    for i,J in G.items():
        X=[spec(d['t'][e[j]:e[j+1]],d['k'][e[j]:e[j+1]]) for j in J];X=[x for x in X if x]
        if not X: continue
        Z=np.sum([x[0] for x in X],0);A=np.median([x[1] for x in X],0);n=len(X);k=Z.argmax();f=F[U][k];far=np.abs(F[U]-f)>.15;k2=np.where(far,Z,0).argmax();O.append(dict(source_id=i,n=n,f=f,z=Z[k],each=np.mean([x[0][max(0,k-2):k+3].max()>9 for x in X]),amp=A[k],f2=F[U][k2],z2=Z[k2],amp2=A[k2]))
    return O
def chunks(i,L,f0,w=2.5):
    """the wave's complex size every w days: middle time, sum, frames, noise"""
    from bls import detr
    O=[]
    for s,t,f in L:
        g=np.isfinite(f)&(f>0);t,f=t[g],f[g].astype(float)
        if len(t)<300: continue
        f=f/np.median(f);r=f/detr(t,f,.3)-1;sd=1.4826*np.median(np.abs(r));g=np.abs(r)<4.5*sd;t,r=t[g],r[g];r=r-r.mean();a=2*np.pi*f0*(t-t[0]);X=np.c_[np.cos(a),np.sin(a),np.cos(2*a),np.sin(2*a)];c=np.linalg.lstsq(X,r,rcond=None)[0];sg=np.std(r-X@c);j=np.floor((t-t[0])/w).astype(int);z=r*np.exp(-2j*np.pi*f0*(t-2600))
        for u in np.unique(j):
            m=j==u
            if m.sum()>=30: O.append((t[m].mean(),z[m].sum()/sg**2,m.sum()/sg**2,s))
    return O
KG=np.arange(-4,4.01,.1)
def scan(C,f0,D,amp):
    """2 |sum|^2 / N over a frequency grid for every k of KG (k = delay in units of the giant's own); returns the best over frequency"""
    t=np.array([c[0] for c in C])-2600;z=np.array([c[1] for c in C]);n=np.array([c[2] for c in C]).sum();sp=max(np.ptp(t),27);df=np.arange(-.013,.013,.12/sp);E=np.exp(-2j*np.pi*np.outer(df,t));R=[];FB=[]
    for k in KG: v=2*np.abs(E@(z*np.exp(2j*np.pi*f0*k*D)))**2/n;R.append(v.max());FB.append(f0+df[v.argmax()])
    return np.array(R),np.array(FB)
def clock(a):
    from orbit import delay
    i,L,f0,r=a;O=[]
    try:
        C=chunks(i,L,f0)
        if len(C)<6: return None
        t=np.array([c[0] for c in C]);o=dict(source_id=i,f0=f0,n=len(C),sectors=len({c[3] for c in C}),visits=1+int((np.diff(np.sort(t))>60).sum()));Z=np.array([c[1] for c in C]);N=np.array([c[2] for c in C]);se=np.array([c[3] for c in C]);nt=N.sum();o['free']=np.sum([max(2*abs((Z[se==u]*np.exp(-2j*np.pi*q*(t[se==u]-2600))).sum())**2/N[se==u].sum() for q in np.arange(-.012,.012,.002)) for u in np.unique(se)])
        for nm,sh in(('',0.),('q',.25)):       # q: the same orbit a quarter turn late, for comparison
            D=delay(t,r,sh);S,F0=scan(C,f0,D,0);j=S.argmax();z=len(KG)//2;o.update({'swing_s'+nm:86400*np.ptp(D)/2,'S0':S[z],'k'+nm:KG[j],'gain'+nm:S[j]-S[z],'f'+nm:F0[j],'plus'+nm:S[z:].max()-S[z],'minus'+nm:S[:z+1].max()-S[z]});h=S>S[j]-4;o['lo'+nm],o['hi'+nm]=KG[h].min(),KG[h].max()
        return o
    except Exception as e: return dict(source_id=i,err=repr(e)[:80])
def clocks():
    w=os.path.expanduser('~/.cache/duet-giant-pairs/D/');o=pd.read_pickle(W[0]+'pul.pkl').set_index('source_id');s=pd.concat([pd.read_pickle(x+'sample.pkl') for x in W]).drop_duplicates('source_id').set_index('source_id');d=np.load(w+'lcall/0000.npz');e=np.r_[0,np.cumsum(d['n'])];t,k=d['t'],d['k'];G={}
    for j,(i,q) in enumerate(zip(d['id'],d['s'])): G.setdefault(int(i),[]).append((int(q),t[e[j]:e[j+1]],k[e[j]:e[j+1]]))
    with ProcessPoolExecutor(4) as p: R=[x for x in p.map(clock,[(i,L,o.f[i],s.loc[i]) for i,L in G.items()],chunksize=8) if x]
    pd.DataFrame(R).to_csv(W[0]+'pulse-clocks.csv',index=False);print(len(R))
SM=lambda: pd.concat([pd.read_pickle(x+'sample.pkl') for x in W]).drop_duplicates('source_id').set_index('source_id')
def found():
    """the finds: strong in the sum and in most sectors: pul.pkl, and the list of star-sectors for fetch.py all (GP=.../D)"""
    import tess_stars2px as T;o=pd.concat([pd.read_csv(f) for f in glob.glob(W[0]+'pulse-search-*.csv')]).drop_duplicates('source_id');o['s']=o.z-o.n;o=o.join(SM()[['kind','m60','R1','T','period','g','ra','dec','bp_rp']],on='source_id');o.to_pickle(W[0]+'pul.pkl');h=o[(o.s>25)&(o.each>.6)];t=pd.concat([pd.read_csv(x+'tic.csv') for x in W]).drop_duplicates('source_id').set_index('source_id').tic
    r=T.tess_stars2px_function_entry(np.arange(len(h)),h.ra.values,h.dec.values);x=pd.DataFrame(dict(source_id=h.source_id.values[r[0]],tic=t.reindex(h.source_id).values[r[0]],sector=r[3]));x=x[x.sector<99].dropna();x['tic']=x.tic.astype('int64');D=os.path.dirname(W[0][:-1])+'/D/';os.makedirs(D,exist_ok=True);x.to_pickle(D+'jobs_all.pkl');print(len(o),'searched,',len(h),'found')
def places():
    """what pulse_place.py needs: each find's frequency and a trough in its last sector: pulse-places.csv, its answers in placed-*.csv beside it"""
    w=os.path.dirname(W[0][:-1])+'/D/';c=pd.read_csv(W[0]+'pulse-clocks.csv').set_index('source_id');o=pd.read_pickle(W[0]+'pul.pkl').set_index('source_id');z=np.load(w+'lcall/0000.npz');d={k:z[k] for k in z.files};e=np.r_[0,np.cumsum(d['n'])];tic=pd.read_pickle(w+'jobs_all.pkl').drop_duplicates('source_id').set_index('source_id').tic;R=[]
    for i in c.index[c.f0.notna()]:
        j=np.flatnonzero(d['id']==i)[-1];C=chunks(i,[(0,d['t'][e[j]:e[j+1]],d['k'][e[j]:e[j+1]])],c.f[i])
        if C: R.append(dict(tic=int(tic[i]),ra=o.ra[i],dec=o.dec[i],f=c.f[i],T0=2600+(.5-np.angle(sum(x[1] for x in C))/2/np.pi)/c.f[i],sector=d['s'][j],source_id=i))
    pd.DataFrame(R).to_csv(W[0]+'pulse-places.csv',index=False);print(len(R))
def kind(t,P=np.nan):
    """a pair's strong waves are all whole multiples of one frequency; strong waves in no such ratio are a pulsating star's.  Splits within 0.25 a day (a clock's swing, a spot's drift) are passed over; one lone wave stays open"""
    x=[tuple(map(float,q.split(':'))) for q in t.split('|')];f0=x[0][0]
    if P==P and abs(f0*P-round(f0*P))<.01*P*3: return 'pair'
    y=[f for f,a,z in x[1:] if z>min(100,max(15,.07*x[0][2])) and abs(f-f0)>.25]
    if not y: return 'pulsating' if f0>13 else 'open'
    if any(all(abs(f*n/f0-round(f*n/f0))*f0/n<.012 for f in y) for n in range(1,7 if len(y)>1 else 4)): return 'pair'
    return 'pulsating'
def census():
    H=os.path.dirname(os.path.abspath(__file__))+'/';s=SM();p=pd.concat([pd.read_csv(f) for f in glob.glob(W[0]+'placed-*.csv') if 'peak_snr' in open(f).readline()]);p['arcsec']=pd.to_numeric(p.arcsec,errors='coerce');p=p.sort_values('peak_snr').drop_duplicates('source_id',keep='last').set_index('source_id');p['seen']=p.peak_snr>6;p['on']=p.seen&(p.arcsec<6)&(p.here_snr>.85*p.peak_snr);p['m60']=s.m60.reindex(p.index);B=[0,.4,.95,1.2,1.4,1.6,1.8,2.2,3,5,20];S=s[s['T']<5600].copy();S['b']=pd.cut(S.m60,B);q=p[s['T'].reindex(p.index)<5600];qb=pd.cut(q.m60,B)
    print('cool giants (< 5,600 K): partner, giants searched, fast wave found, placed on the sky, on the giant, share of the giants [%]')
    for b,n in S.groupby('b',observed=True).size().items(): k=int(q.on[qb==b].sum());print(f'{str(b):14s} {n:6d} {int((qb==b).sum()):5d} {int(q.seen[qb==b].sum()):5d} {k:4d} {100*k/n:6.2f} +- {100*max(k,1)**.5/n:.2f}')
    a=weigh(list(p.index[p.on]));a=a.set_index('source_id').join(p[['tic','sector','arcsec','peak_snr']]).join(s[['ra','dec','g','period','eccentricity','k1','T','R1','m60']]).join(pd.read_pickle(W[0]+'pul.pkl').set_index('source_id')[['f','amp']]);g=pd.read_csv(H+'giants-with-pairs.csv').set_index('source_id');a['pair_listed']=g.pair_period.reindex(a.index);a['kind']=[kind(t,q) for t,q in zip(a.tones,a.pair_listed.where(g.standing.reindex(a.index)=='solid'))];a['gain']=a.steady-a.swing
    a=a[['tic','ra','dec','g','period','eccentricity','k1','T','R1','m60','kind','f','amp','tones','pair_listed','arcsec','peak_snr','sectors','steady','swing','gain','k','k_lo','k_mid','k_hi','Mg_lo','Mg_mid','Mg_hi','Mp_lo','Mp_mid','Mp_hi']].sort_values('m60',ascending=False);a.round(3).to_csv(H+'giants-with-pulses.csv',lineterminator='\n');print(len(a),'giants;',a.kind.value_counts().to_dict(),'; already among the pairs',a.pair_listed.notna().sum())
def tones(L,n=5):
    """a star's frequencies over all its sectors' spectra, strongest first: frequency, ppt, power over its surroundings; each taken out before the next is sought"""
    from bls import detr
    H=[]
    for s,t,f in L:
        g=np.isfinite(f)&(f>0);t,f=t[g],f[g].astype(float)
        if len(t)<300: continue
        f=f/np.median(f);r=f/detr(t,f,.3)-1;g=np.abs(r)<4.5*1.4826*np.median(np.abs(r));H.append([t[g],r[g]-r[g].mean()])
    fq=np.arange(3.5,23.95,.004);O=[];Es=[np.exp(-2j*np.pi*np.outer(fq,t-t[0])) for t,r in H]
    for _ in range(n):
        Z=0;A=[]
        for E,(t,r) in zip(Es,H): p=np.abs(E@r)*2/len(t);A.append(p);Z=Z+(p/np.median(p))**2*np.log(2)
        j=Z.argmax();w=np.abs(fq-fq[j])<1;O.append((fq[j],1000*np.median([a[max(0,j-4):j+5].max() for a in A]),(Z[j]-len(H))/np.sqrt(len(H))))
        for h in H:      # its own best frequency in each sector, to follow a swing
            t,r=h;q=fq[j]+np.arange(-.02,.0201,.002);i=np.abs(np.exp(-2j*np.pi*np.outer(q,t-t[0]))@r).argmax();X=np.c_[np.cos(2*np.pi*q[i]*(t-t[0])),np.sin(2*np.pi*q[i]*(t-t[0]))];h[1]=r-X@np.linalg.lstsq(X,r,rcond=None)[0]
    return O
def weigh1(a):
    """k and the two weights, Gaia's errors and the scatter from visit to visit let in"""
    from orbit import delay;from post import draws
    i,L,f0,r=a;C=chunks(i,L,f0);t=np.array([c[0] for c in C])-2600;z=np.array([c[1] for c in C]);N=np.array([c[2] for c in C]);se=np.array([c[3] for c in C]);nt=N.sum();T=tones(L);nv=len(np.unique(se));o=dict(source_id=i,sectors=nv,tones='|'.join(f'{x[0]:.3f}:{x[1]:.2f}:{x[2]:.0f}' for x in T))
    b=pd.Series(t).groupby(se).transform('min').values;vis=np.unique(se)
    free=sum(max(2*abs((z[se==u]*np.exp(-2j*np.pi*q*t[se==u])).sum())**2/N[se==u].sum() for q in np.arange(-.006,.006,.001)) for u in vis);sp=np.ptp(t);df=np.arange(-.013,.013,.12/max(sp,27));E=np.exp(-2j*np.pi*np.outer(df,t));kg=np.r_[np.arange(-1,4.01,.04)]
    rng=np.random.default_rng(1);K=[];M=[];best=None
    for n,q in enumerate([r]+draws(r,150,rng)):
        D=delay(t+2600,q);S=np.array([(2*np.abs(E@(z*np.exp(2j*np.pi*f0*k*D)))**2/nt).max() for k in kg])
        if n==0: S0=(2*np.abs(E@z)**2/nt).max();j=S.argmax();best=S[j];sc=max(1.,(free-best)/max(nv-3,1));o.update(k=kg[j],steady=(free-S0)/sc,swing=(free-best)/sc,scale=sc**.5,edge=bool(j in(0,len(kg)-1)))
        p=np.exp(-.5*(best-S)/sc);p[kg<=0]=0;K.append(p);e=q.eccentricity;f=1.0361e-7*(1-e*e)**1.5*q.k1**3*q.period;M.append(f*(1+kg)**2)
    p=np.array(K).clip(0,None);p[p>1e6]=1e6;w=p.sum()
    if not w>0: return o
    M=np.array(M);G=M*kg;kk=np.broadcast_to(kg,p.shape)
    for nm,v in(('k',kk),('Mg',G),('Mp',M)): s=np.argsort(v.ravel());c=np.cumsum(p.ravel()[s])/w;o[nm+'_lo'],o[nm+'_mid'],o[nm+'_hi']=np.interp([.16,.5,.84],c,v.ravel()[s])
    return o
def weigh(ids):
    w=os.path.expanduser('~/.cache/duet-giant-pairs/D/');c=pd.read_csv(W[0]+'pulse-clocks.csv').set_index('source_id');s=pd.concat([pd.read_pickle(x+'sample.pkl') for x in W]).drop_duplicates('source_id').set_index('source_id');z=np.load(w+'lcall/0000.npz');d={k:z[k] for k in z.files};e=np.r_[0,np.cumsum(d['n'])]
    J=[(i,[(int(d['s'][j]),d['t'][e[j]:e[j+1]],d['k'][e[j]:e[j+1]]) for j in np.flatnonzero(d['id']==i)],c.f[i] if abs(c.k[i])<3.9 else c.f0[i],s.loc[i]) for i in ids]
    with ProcessPoolExecutor(4) as p: return pd.DataFrame(list(p.map(weigh1,J)))
def cv(a):
    """each visit foretold from the others with a steady clock, with Gaia's orbit, and with that orbit turned by a half and by quarters"""
    from orbit import delay;i,L,f0,r=a;C=chunks(i,L,f0)
    if len(C)<6: return None
    t=np.array([c[0] for c in C]);Z=np.array([c[1] for c in C]);N=np.array([c[2] for c in C]);b=np.r_[0,np.cumsum(np.diff(np.sort(t))>60)];v=np.empty(len(t),int);v[np.argsort(t)]=b;o=dict(source_id=i,visits=v.max()+1)
    if v.max()<3: return None
    for nm,sh,KS in(('steady',0,[0.]),('swing',0.,np.arange(.2,2.51,.1)),('back',.5,np.arange(.2,2.51,.1)),('q1',.25,np.arange(.2,2.51,.1)),('q3',.75,np.arange(.2,2.51,.1))):
        D=delay(t,r,sh);x=0.
        for u in range(v.max()+1):
            m=v!=u;T=t[m]-2600;sp=np.ptp(T);df=np.arange(-.013,.013,.1/max(sp,27));E=np.exp(-2j*np.pi*np.outer(df,T));best=(-1,)
            for k in KS:
                A=E@(Z[m]*np.exp(2j*np.pi*f0*k*D[m]));j=np.abs(A).argmax()
                if abs(A[j])>best[0]: best=(abs(A[j]),A[j]/abs(A[j]),df[j],k)
            q=(Z[~m]*np.exp(2j*np.pi*(f0*best[3]*D[~m]-best[2]*(t[~m]-2600)))).sum();x+=2/N[~m].sum()*np.real(q*np.conj(best[1]))*abs(q)      # left-out visit's power times the cosine of its phase error
        o[nm]=x
    return o
def test():
    w=os.path.dirname(W[0][:-1])+'/D/';o=pd.read_pickle(W[0]+'pul.pkl').set_index('source_id');s=SM();z=np.load(w+'lcall/0000.npz');d={k:z[k] for k in z.files};e=np.r_[0,np.cumsum(d['n'])];G={}
    for j,(i,q) in enumerate(zip(d['id'],d['s'])): G.setdefault(int(i),[]).append((int(q),d['t'][e[j]:e[j+1]],d['k'][e[j]:e[j+1]]))
    with ProcessPoolExecutor(3) as p: R=[x for x in p.map(cv,[(i,L,o.f[i],s.loc[i]) for i,L in G.items() if len(L)>=4],chunksize=8) if x]
    v=pd.DataFrame(R).set_index('source_id');v.to_csv(W[0]+'pulse-test.csv');v=v.join(pd.read_csv(W[0]+'pulse-clocks.csv').set_index('source_id')[['free']]).join(s.m60);N=['swing','back','q1','q3'];print(len(v),'waves seen in four visits or more.  Those foretold by one orbit and by no other: gain > 20, over 85% of what a free phase gains, no other orbit half as good')
    for nm,m in(('partner over 1.2',v.m60>1.2),('under 0.95',v.m60<.95)):
        print(nm,{dict(swing="Gaia's",back='half a turn off',q1='a quarter on',q3='a quarter back')[n]:int(((v[n]-v.steady>20)&(v[n]-v.steady>.85*(v.free-v.steady))&(v[[x for x in N if x!=n]].max(axis=1)-v.steady<.5*(v[n]-v.steady))&m).sum()) for n in N})
if __name__=='__main__' and sys.argv[1] in('test','found','clocks','places','census'): globals()[sys.argv[1]]()
elif __name__=='__main__':
    L=[f for w in W for f in sorted(glob.glob(w+'lc/[0-9]*.npz'))];a,b=(int(x) for x in sys.argv[1].split('/'));L=L[a::b];t=time.time();O=[]
    with ProcessPoolExecutor(4) as p:
        for x in p.map(shard,L): O+=x
    pd.DataFrame(O).to_csv(W[0]+f'pulse-search-{a}.csv',index=False);print(len(L),len(O),round(time.time()-t))
