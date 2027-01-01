"""The weight ratio of giant and vibrating partner, star by star: finer steps, the error from leaving out each sector and from Gaia's K1, and two false orbits (turned by a quarter either way).
LIGHT=cache/ python3 refine.py clock.csv out.csv"""
import waves as W,sys,collections,glob,os,json,numpy as np,pandas as pd
C=W.C;K2=np.round(np.arange(-4,4.001,.02),3)
def pieces(r,L):
    H=[]
    for fn in L:
        z=np.load(fn);i=list(z['K']).index(r);T,Y=z['T'][i],z['Y'][i].astype(float);s=int(os.path.basename(fn).split('-')[0]);mid=(T[0]+T[-1])/2
        for m in(T<mid,T>=mid):
            if m.sum()>120: H.append((s,T[m],Y[m]))
    return sorted(H,key=lambda h:h[1][0])
def tell(H,o,fs,shift=0.,KG=K2,drop=None):
    H=[h for h in H if h[0]!=drop];tm=np.array([h[1].mean() for h in H]);z=W.z1(tm+shift*o.period,o);span=np.ptp(tm);df=np.arange(-.012,.012,.15/max(span,30));tot=np.zeros(len(KG));full=0;B=[];P=np.exp(-2j*np.pi*np.outer(df,tm))
    for f0 in fs:
        c=np.array([(Y*np.exp(-2j*np.pi*f0*T)).sum()*2/len(T) for _,T,Y in H]);w=np.array([len(T)/2/np.var(Y) for _,T,Y in H]);X=np.exp(-2j*np.pi*f0*np.outer(KG,z));A=abs((X*(c*w)[None])@P.T)**2/w.sum();B.append((A.max(1),df[A[A.max(1).argmax()].argmax()]));tot+=B[-1][0];full+=(abs(c)**2*w).sum()
    return tot,full,B,len(H)
def series(f):   # are the waves one clock's multiples?  how many of them sit on k f0/n
    f=np.sort(f);best=(0,0)
    for b in f:
        for n in(1,2,3,4,5,6,7,8):
            p=b/n
            if p<.2: continue
            m=f/p;ok=abs(m-np.round(m))*p<.004*np.maximum(1,1);c=ok.sum()
            if c>best[0] or (c==best[0] and p>best[1]): best=(c,p)
    return best
def go(a):
    r,L,fs=a;o=W.q.loc[r];H=pieces(r,L);tot,full,B,n=tell(H,o,fs);i=int(tot.argmax());k=K2[i];rest=max((full-tot[i])/max(n*len(fs)-1.5*len(fs)-.5,1),1.)
    pos=K2>.1;neg=K2<-.1;z0=tot[int(abs(K2).argmin())];q1=tell(H,o,fs,.25)[0].max();q3=tell(H,o,fs,-.25)[0].max();half=tot[neg].max()
    near=(tot>tot[i]-rest*2)&(abs(K2-k)<1.5);e1=max(np.ptp(K2[near])/2/np.sqrt(2)*1.,.01);S=sorted({h[0] for h in H});J=[]
    if len(S)>=3:
        for s in S: t=tell(H,o,fs,drop=s)[0];w=abs(K2-k)<1.5;J.append(K2[w][t[w].argmax()])
        m=len(J);ej=np.sqrt((m-1)/m*((np.array(J)-np.mean(J))**2).sum())
    else: ej=np.nan
    ek=k*o.k1_error/o.k1;e=np.hypot(max(e1,ej if np.isfinite(ej) else 0),ek);fr=[f+b[1] for f,b in zip(fs,B)];nser,f0=series(np.array(fr));mp=o.f*(1+k)**2
    return dict(gaia_dr4=r[1:],ra=round(o.ra_deg,5),dec=round(o.dec_deg,5),G=round(o.g,2),bp_rp=round(o.bp_rp,2),M_G=round(o.m_g,2),orbit_d=round(o.period,3),e=round(o.eccentricity,3),K1=round(o.k1,2),ratio=k,ratio_err=round(e,3),err_light=round(e1,3),err_sectors=round(ej,3) if np.isfinite(ej) else '',partner_msun=round(mp,2),partner_err=round(mp*np.hypot(3*o.k1_error/o.k1,2*e/(1+k)),2),giant_msun=round(mp*k,2),giant_err=round(abs(mp*k)*np.hypot(3*o.k1_error/o.k1,e*(1/k+2/(1+k))),2),swing_s=round(np.ptp(W.z1(np.linspace(0,o.period,400),o))*86400*k,0),sectors=len(S),laps=round(np.ptp([h[1].mean() for h in H])/o.period,2),gain_steady=round((tot[i]-z0)/rest,1),gain_wrong_side=round((tot[i]-half)/rest,1),gain_quarter=round((tot[i]-max(q1,q3))/rest,1),left=round(rest,2),waves_per_day=' '.join('%.4f'%f for f in fr),each_ratio=' '.join('%.2f'%K2[b[0].argmax()] for b in B),each_gain=' '.join('%.0f'%((b[0].max()-b[0][int(abs(K2).argmin())])/rest) for b in B),on_one_clock='%d of %d'%(nser,len(fr)),clock_d=round(1/f0,5) if nser>=max(3,len(fr)-1) else '')
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]);fs=np.maximum(d.rest,1);d=d[((d.with_-np.maximum(d.zero,d.against))/fs>4)|((d.against-np.maximum(d.zero,d.with_))/fs>4)];G=collections.defaultdict(list)
    for f in glob.glob(C+'wv/*.npz'):
        if 'tmp' not in f:
            for r in np.load(f)['K']: G[r].append(f)
    with W.Pool(4) as p: O=p.map(go,[(r.row,G[r.row],[float(x) for x in r.waves.split()]) for r in d.itertuples()],chunksize=4)
    pd.DataFrame(O).sort_values('gain_steady',ascending=False).to_csv(sys.argv[2],index=False);print(len(O))
