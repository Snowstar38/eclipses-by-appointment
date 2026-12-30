"""Do as many hidden pairs change their eclipses as the leans of tilts.py foretell?  A third star turns a leaning pair about the common axis once in about (4/3)(P3^2/P1)(M_all/m3)(1-e3^2)^1.5/cos j, and the eclipses grow or fade with it; a flat pair keeps them.
  measure   depth of the main eclipse, sector by sector, of every confirmed row with P3 > 5 P1, from crossings.py's light: the median of its cycles, best of nine shifts within 0.4 T14, against light on both sides; time and depth go to changes.csv
  more      the same test on rows R6100 on, which tilts.py's law has not seen: changes-more.csv, from ../turning/sweep.py -> changes-more-rows.csv
  (none)    the share whose depth changed by over a third between two visits a year or more apart, against Monte Carlo pairs with the same P1, P3, e3, dates and noise, for leans from the law of tilts.py, for its flat group, its wide group, and tilts at random
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/changes.py [measure]"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);RV=H+'../../../2026-12-28-hidden-pairs/'
def meas(a):
    import crossings as K
    row,tic,P,T0,du=a;O=[];h=np.clip(du if du==du else 3,1.2,14)/24
    for s,(c,t,f) in sorted(K.star(tic).items()):
        x=((t-T0)/P+.5)%1*P-.5*P;f=f.astype(float);n=np.round((t-T0-x)/P);D,E=[],[]
        for k in np.unique(n[np.abs(x)<h*.5]):
            i=n==k;l=i&(x<-.75*h)&(x>-1.8*h);r=i&(x>.75*h)&(x<1.8*h)
            if l.sum()<4 or r.sum()<4: continue
            y=f[i]/(.5*(np.median(f[l])+np.median(f[r])));z=x[i];sg=1.48*np.median(np.abs(np.r_[f[l]/np.median(f[l]),f[r]/np.median(f[r])]-1));D.append((z,1-y));E.append(sg)
        if not D: continue
        best=None
        for q in np.linspace(-.4,.4,9)*h:                 # one shift for the sector; the median of its cycles, so that one spoilt cycle does not count
            v=[y[np.abs(z-q)<.22*h].mean() for z,y in D if (np.abs(z-q)<.22*h).sum()>(1 if s<27 else 5)]
            if len(v)>=min(3,max(1,int(.6*len(D)))) and (best is None or np.median(v)>best[0]): best=(np.median(v),1.48*np.median(np.abs(v-np.median(v)))/len(v)**.5,len(v))
        if best: O.append((row,tic,s,c,np.median(t),1e3*best[0],1e3*max(best[1]*1.25,np.median(E)*1.25/np.sqrt(best[2]*(3 if s<27 else 12))),best[2]))
    return O
def measure():
    h=pd.read_csv(RV+'host-stars.csv');h=h[(h.tier=='confirmed')&(h.dr4_period_days/h.period_days>5)&(h.eclipse_period_is_gaia_period=='no')]
    with Pool(4) as p: R=[x for r in p.imap(meas,list(zip(h.review_id,h.tic,h.period_days,h.epoch_btjd,h.duration_h)),chunksize=8) for x in r]
    d=pd.DataFrame(R,columns='row_id tic sector camera btjd depth_ppt err_ppt cycles'.split()).round(3);d.to_csv(H+'changes.csv',index=False);print(len(d),'sector depths of',d.row_id.nunique(),'rows')
def depth(ci,r1,r2,k):      # share of star 1's disc (even light) under star 2 at closest, separation ci/(R1+R2)... in units of a
    d=np.abs(ci);R,r=r1,r2;out=np.zeros(np.broadcast(d,R,r).shape);d,R,r=np.broadcast_arrays(d,R,r);f=d<=np.abs(R-r);out[f]=np.minimum(1,(r[f]/R[f])**2);p=(d<R+r)&~f;D,a,b=d[p],R[p],r[p]
    out[p]=(b*b*np.arccos(np.clip((D*D+b*b-a*a)/2/D/b,-1,1))+a*a*np.arccos(np.clip((D*D+a*a-b*b)/2/D/a,-1,1))-.5*np.sqrt(np.maximum((-D+b+a)*(D+b-a)*(D-b+a)*(D+b+a),0)))/np.pi/a/a;return out
if __name__=='__main__':
    MORE=sys.argv[1:]==['more']
    if len(sys.argv)>1 and not MORE: measure();sys.exit()
    from tilts import W,fit,PB,ray,iso
    h=pd.read_csv(RV+'host-stars.csv').set_index('review_id');d=pd.read_csv(H+'changes.csv')
    if MORE: h=pd.concat([pd.read_csv(H+'../../../'+x+'/host-stars.csv',low_memory=False) for x in('2026-12-28-more-hidden-pairs','2026-12-29-fainter-pairs')]).set_index('review_id');d=pd.read_csv(H+'changes-more.csv');d=d[(d.eclipse=='main')&(d.row_id.map(h.tier)=='confirmed')]
    rng=np.random.default_rng(0);C=[]
    for r,g in d.groupby('row_id'):
        g=g[(g.err_ppt<.05*g.depth_ppt.max())&(g.cycles>1)]
        if len(g)<2 or g.btjd.max()-g.btjd.min()<350 or g.depth_ppt.max()<5: continue
        C.append((r,h.period_days[r],h.dr4_period_days[r],h.dr4_e[r],g.btjd.values,g.depth_ppt.values,g.err_ppt.values))
    def visits(c):       # sectors within 120 d of each other make one visit; its depth is their median
        t,D,e=c[4:7];g=np.r_[0,np.cumsum(np.diff(t)>120)];return c[:4]+tuple(np.array([f(x[g==k]) for k in np.unique(g)]) for x,f in((t,np.median),(D,np.median),(e,np.max)))
    C=[visits(c) for c in C];THR=1/3
    def chg(t,D,e):      # largest fall or rise between visits over 350 d apart, as a share of the deeper one, allowing 2 sigma
        i,j=np.triu_indices(len(t),1);o=np.abs(t[i]-t[j])>350;i,j=i[o],j[o];m=np.maximum(D[...,i],D[...,j]);s=np.hypot(e[i],e[j]);return ((np.abs(D[...,i]-D[...,j])-2*s)/np.maximum(m,1e-9)).max(-1)
    obs=np.array([chg(c[4],c[5],c[6]) for c in C]);z=np.load(H+'hosts.npz');H0=pd.read_csv(H+'hosts.csv');N,M=z['N'].astype(float),z['M'].astype(float);good=H0.outcome.isin(['confirmed','already claimed by others']).values;P=H0.gaia_period_days
    LAW=[fit('flat + wide',N[m],M[m])[0] for m in(good&P.between(*b).values for b in PB)];lg=lambda z:1/(1+np.exp(-z))
    def sim(c,w,n=4000):
        r,P1,P3,e3,t,D,e=c;j=np.radians(rng.choice(90,n,p=w)+rng.random(n));m1=rng.uniform(.7,1.2,n);m2=m1*rng.uniform(.5,1,n);m3=rng.uniform(.6,1.4,n);a=4.208*(m1+m2)**(1/3)*P1**(2/3);R1,R2=m1**.9/a,m2**.9/a
        T=4/3*P3**2/P1*(m1+m2+m3)/m3*(1-min(e3,.9)**2)**1.5/np.maximum(np.cos(j),.05);G=np.sqrt(m1+m2+m3)*0+1            # days
        ci3=rng.uniform(-1,1,n);ph=rng.uniform(0,2*np.pi,n);q=(m1*m2/(m1+m2)*np.sqrt((m1+m2)*a))/(m3*(m1+m2)/(m1+m2+m3)*np.sqrt((m1+m2+m3)*(a*(m1+m2+m3)**(1/3)/(m1+m2)**(1/3)*(P3/P1)**(2/3))));jt=j/(1+q)             # the pair does most of the turning
        ci=np.cos(jt)[:,None]*ci3[:,None]+np.sin(jt)[:,None]*np.sqrt(1-ci3[:,None]**2)*np.cos(ph[:,None]+2*np.pi*(t-t.mean())[None]/T[:,None]);x=depth(ci,R1[:,None],R2[:,None],None);top=x.max(1);k=(x>.02).sum(1)>=2     # found: eclipses in two sectors at least
        x=x[k];s=D.max()/np.maximum(x.max(1),1e-9);y=x*s[:,None];y=y*np.exp(rng.normal(0,.05,y.shape))+rng.normal(0,1,y.shape)*e;return (chg(t,y,e)>THR).mean() if k.sum()>20 else np.nan
    S={'the law of tilts.py':lambda c:W('flat + wide',LAW[np.digitize(c[2],[300,1000])]),'its flat group alone':lambda c:ray(2.5),'its wide group alone':lambda c:ray(35.),'tilts at random':lambda c:iso}
    P13=np.array([c[2]**2/c[1]/365.25 for c in C]);B=[(0,150),(150,1000),(1000,1e9)];print(len(C),'confirmed rows with depths good to 5% and over 5 ppt in visits a year or more apart')
    for nm,THR in(('a third',1/3),('a fifth',.2),('a half',.5)):
        X={k:np.array([sim(c,f(c)) for c in C]) for k,f in S.items()};print(f'changed by over {nm}, beyond 2 sigma.  P3^2/P1 (yr): rows, changed, foretold by '+', '.join(S))
        for lo,hi in B+[(0,1e12)]: m=(P13>=lo)&(P13<hi);print(f'   {lo:.0f}-{hi:.0f}: {m.sum():4d} {(obs[m]>THR).sum():4d}   '+'  '.join(f'{np.nansum(X[k][m]):6.1f}' for k in S))
    o=pd.DataFrame(dict(row_id=[c[0] for c in C],P=[c[1] for c in C],gaia_P=[c[2] for c in C],P3sq_over_P1_yr=P13,change=obs)).sort_values('change',ascending=False).round(3);o.to_csv(H+('changes-more-rows.csv' if MORE else 'changes-rows.csv'),index=False);print(o.head(40).to_string(index=False))
