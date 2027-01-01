"""Giants that show both eclipses: two discs on one orbit, which star is in front settled by the fit, and the small star's gravity from Gaia's velocities.   gpair.py clock.csv second.csv out.csv"""
import sys,numpy as np,pandas as pd,solve as S,eclfit as E,longfit as L,pairfit as F,json
from multiprocessing import Pool
S.FILES={}
for s in('plan.json','plan1.json'):
    for j in json.load(open(L.C+s)): S.FILES.setdefault(j[0],[]).append('%d-%d-%d'%tuple(j[3:6]))
def one(x):
    r=x.row;V=[]
    for f in S.FILES[r]:
        t,Cv,_,ok,cr=E.frame(f)
        if r not in Cv: continue
        t=t[ok];sh=E.L_delay(t.mean(),r,cr)
        for kind,ph in((0,0.),(1,x.ph2)):
            for n in range(int((t[0]-x.T0)/x.P-ph)-1,int((t[-1]-x.T0)/x.P-ph)+2):
                tc=x.T0+(n+ph)*x.P-sh;wd=x.w_h/24
                if (np.abs(t-tc)<.55*wd).sum()<.9*x.w_h or abs(t-tc).min()>.1: continue
                try: q=E.one((r,f,tc,x.w_h))
                except Exception: continue
                ref=x.ppt if kind==0 else x.ppt2*1.1
                if min(q['left'],q['right'])>6 and .55*ref<q['ppt']<1.7*ref and abs(q['t_raw']-tc)<.35*wd+(.1*wd if kind else 0): q['kind']=kind;V.append(q)
    V=pd.DataFrame(V)
    if not len(V) or V.kind.nunique()<2: return r,None,len(V)
    V=pd.concat([g.sort_values('rms').head(6) for _,g in V.groupby('kind')]);B=None
    for flip in(0,1):
        g=V.copy();g['transit']=g.kind==(1-flip);T=x.T0+(x.ph2*x.P if not flip else 0)
        g['ppt']=np.clip(g.ppt,.2,900)
        try: q=F.fit((r,g,x.P,T,None))
        except Exception as e: continue
        c=q[3]*q[4]
        if B is None: B=[(c,flip,q)]
        else: B.append((c,flip,q))
    if not B: return r,None,len(V)
    return r,sorted(B,key=lambda b:b[0]),len(V)
G=2942.2 # Rsun^3 / Msun / d^2
def msr(M): return .438*M*M+.479*M+.075     # Eker et al. 2018, 0.18-1.5 Msun
def weigh(P,ec,es,rs,k,ci,K):
    e=np.hypot(ec,es);r1=rs/(1+k);r2=r1*k;si=np.sqrt(1-ci*ci);KR=K*86400/695700.;g2=2*np.pi/P*KR*np.sqrt(1-e*e)/r2**2/si   # Rsun/d^2
    a1=KR*P*np.sqrt(1-e*e)/2/np.pi/si;f=a1**3*4*np.pi**2/G/P**2  # = M2^3/(M1+M2)^2
    M=np.linspace(.2,1.5,2601);i=np.argmin(np.abs(G*M/msr(M)**2-g2));m2=M[i];m1=np.sqrt(m2**3/f)-m2;a=(G*(m1+m2)*P*P/4/np.pi**2)**(1/3);return np.log10(g2*695700e5/86400**2),m2,m1,r1*a,r2*a,f
if __name__=='__main__':
    c=pd.read_csv(sys.argv[1]).merge(pd.read_csv(sys.argv[2]),on='row');c=c[(c.z2>6)&(c.z2>1.15*c.zneg)&(c.ph2.between(.06,.94))]
    if len(sys.argv)>4: c=c[c.row.isin(['G'+x for x in sys.argv[4].split(',')])];F.WIDE=True
    with Pool(4) as p: R=p.map(one,[x for _,x in c.iterrows()],chunksize=1)
    O=[];rng=np.random.default_rng(1)
    for r,B,n in R:
        if B is None: print(r,'no fit',n);continue
        cst,flip,(rr,p,er,c2,nn,_,_)=B[0];d=(B[1][0]-cst)/c2 if len(B)>1 else np.nan;q=E.q.loc[r];K,sK=q.get('k1',np.nan),q.get('k1_error',np.nan);P,T0,ec,es,rs,k,ci,l2,u1=p
        D=np.array([weigh(P,ec+rng.normal()*er[2],es+rng.normal()*er[3],rs+rng.normal()*er[4],max(k+rng.normal()*er[5],.01),max(ci+rng.normal()*er[6],0),K+rng.normal()*sK) for _ in range(400)]) if K==K else np.full((3,6),np.nan);w=np.nanmedian(D,0);sd=1.4826*np.nanmedian(np.abs(D-w),0)
        O.append(dict(row=r,g=q.gaia_g_mag,P=P,Pe=er[0],T_transit=T0,ecosw=ec,ecosw_e=er[2],esinw=es,esinw_e=er[3],r1=rs/(1+k),k=k,k_e=er[5],rsum=rs,rsum_e=er[4],inc=np.degrees(np.arccos(ci)),b=ci*(1+k)/rs,l2=l2,l2_e=er[7],J=l2/(1-l2)/k**2,chi2n=c2,n=nn,nev=n,flip_cost=d,K1=K,K1_e=sK,logg2=w[0],logg2_e=sd[0],M2=w[1],M2_e=sd[1],M1=w[2],M1_e=sd[2],R1=w[3],R1_e=sd[3],R2=w[4],R2_e=sd[4],fm=w[5],gaia_e=q.eccentricity,gaia_R1=q.get('R1')))
    d=pd.DataFrame(O);d.to_csv(sys.argv[3],index=False);pd.set_option('display.width',300);pd.set_option('display.max_columns',50);print(d.drop(columns=['T_transit','Pe','n','fm']).round(3).to_string())
