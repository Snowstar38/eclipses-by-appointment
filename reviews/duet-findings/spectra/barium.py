"""Barium stars among DESI DR1's red giants, and the orbits Gaia DR4 gives them.
Each giant's spectrum (spectra_rows.py's cache) is set against a quadratic model in Teff, logg, [Fe/H], alpha and colour fitted to all of them; what is left at five Ba II lines, each in widths of its own scatter at
that temperature, is added up without the strongest of the five, so that one bad pixel cannot make a barium star.  Lanthanum and neodymium lines take no part in the choice and are the check.
Run from the repository root:  python3 reviews/duet-findings/spectra/barium.py measure (1 min) ; ... barium.py say > reviews/duet-findings/spectra/barium-output.txt (20 s)"""
import numpy as np,pandas as pd,os,sys
from scipy.stats import mannwhitneyu,fisher_exact
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);D=os.path.expanduser('~/.cache/duet-desi/')
from orbit import shape
BA={'Ba4554':(4555.31,'B'),'Ba4934':(4935.46,'B'),'Ba5853':(5855.30,'R'),'Ba6141':(6143.41,'R'),'Ba6497':(6498.69,'R')}
CHECK={'La4333':(4334.96,'B'),'La4921':(4922.8,'B'),'La6262':(6264.0,'R'),'La6390':(6392.2,'R'),'Nd5293':(5294.6,'B'),'Nd6740':(6742.0,'R'),'Y4883':(4885.05,'B')}
SG={'B':.95,'R':.85}
def left(F,I,A,ref):
    """flux minus model"""
    ok=np.isfinite(F)&(I>0);F=np.where(ok,F,1).astype('f4');B=np.linalg.lstsq(A[ref],F[ref],rcond=None)[0]
    for _ in range(2):
        r=F[ref]-A[ref]@B;s=1.4826*np.median(abs(r[::7]),0)+1e-4;B=np.linalg.lstsq(A[ref],F[ref]-r+np.clip(r,-3*s,3*s),rcond=None)[0]
    return np.where(ok,F-A@B,0).astype('f4')
def width(G,R,l,a):
    """equivalent width in mA of a line in absorption, over a local slope"""
    k=np.flatnonzero(abs(G-l)<9);x=G[k]-l;M=np.c_[-np.exp(-.5*(x/SG[a])**2)/(SG[a]*2.5066),np.ones(len(k)),x];return np.linalg.lstsq(M,R[:,k].T,rcond=None)[0][0]*1000
def measure():
    S=[];q={k:[] for k in('fb','ib','fr','ir')}
    for K in range(4):
        z=np.load(D+f'rows-{K}.npz');S.append(pd.read_parquet(D+f'rows-{K}.parquet'));GB,GR=z['GB'],z['GR'];[q[k].append(z[k]) for k in q]
    S=pd.concat(S,ignore_index=True);L=S[['teff','logg','feh','alpha','bp_rp']].astype(float).values
    ok=np.isfinite(L).all(1)&S.teff.between(3900,5700).values&S.logg.between(.5,4.2).values&(S.feh>-2).values&(S.vsini<20).values;ref=np.flatnonzero(ok);x=np.clip((np.nan_to_num(L)-L[ok].mean(0))/L[ok].std(0),-4,4);n=5
    A=np.array([np.ones(len(x))]+[x[:,i] for i in range(n)]+[x[:,i]*x[:,j] for i in range(n) for j in range(i,n)]+[x[:,0]**3,x[:,0]**2*x[:,2],x[:,0]*x[:,1]**2]).T.astype('f4')
    for a,G,f,i in(('B',GB,'fb','ib'),('R',GR,'fr','ir')):
        F=np.concatenate(q.pop(f));I=np.concatenate(q.pop(i));R=left(F,I,A,ref);del F,I
        for t in(BA,CHECK):
            for k,(l,b) in t.items():
                if b==a: S[k]=width(G,R,l,a)
        r=np.random.default_rng(1).uniform(G[0]+60,G[-1]-60,60);S['places'+a]=1.4826*np.median(abs(np.array([width(G,R,l,a) for l in r])),0);np.save(D+f'left-{a}.npy',R)
    S=S[ok].copy();c=pd.qcut(S.teff,20,labels=False)
    for k in [*BA,*CHECK]: m=S[k].groupby(c).transform('median');S['z'+k]=(S[k]-m)/((S[k]-m).abs().groupby(c).transform('median')*1.4826)
    Z=np.sort(S[['z'+k for k in BA]].clip(-8,12).values,1);s=Z[:,:4].sum(1);s-=np.median(s);S['ba']=s/(1.4826*np.median(abs(s)));t=np.sort(-S[['z'+k for k in BA]].clip(-8,12).values,1)[:,:4].sum(1);t-=np.median(t);S['anti']=t/(1.4826*np.median(abs(t)))
    S['row']=S.index;S=S.drop_duplicates('source_id');S.to_parquet(D+'barium.parquet');print(len(S))
def joined():
    S=pd.read_parquet(D+'barium.parquet');g=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv').drop_duplicates('source_id');g['fm']=1.0361e-7*g.k1**3*g.period*(1-g.eccentricity**2)**1.5
    M=np.full(len(g),.5)
    for _ in range(80): M=(g.fm.values/.79**3*(1.3+M)**2)**(1/3)
    g['m2']=M;return S.drop(columns='g').merge(g[['source_id','g','solution_type','period','eccentricity','eccentricity_error','arg_periastron','t_periastron','k1','gamma','fm','m2','significance']],on='source_id',how='left').assign(gm=S.g.values)
if __name__=='__main__' and sys.argv[1]=='measure': measure()
def say():
    from scipy.stats import ks_2samp
    S=joined();rg=np.random.default_rng(0);P=lambda *a: print(*a)
    S['la']=(S.zLa4333+S.zLa6262+S.zLa6390)/3**.5;S['la']/=1.4826*np.median(abs(S.la));S['star']=(S.ba>5);S['sure']=S.star&(S.la>2)
    P(len(S),'red giants of DESI DR1, G under 14.6;',S.star.sum(),'with barium over 5 widths,',(S.anti>5).sum(),'as far short of it')
    q=S[S.star];r=S[S.anti>5];P('lanthanum (no part in the choice) over 2 widths: barium stars %d of %d, the short ones %d of %d, all giants %.3f'%((q.la>2).sum(),len(q),(r.la>2).sum(),len(r),(S.la>2).mean()));P('barium stars that lanthanum confirms:',S.sure.sum())
    for k in[*BA,*CHECK]: P('  %-7s median excess %4.0f mA in the barium stars, %4.1f widths'%(k,q[k].median()-S[k].median(),q['z'+k].median()))
    P('share by [Fe/H]:',', '.join('%.2f to %.2f: %.2f%% (%d)'%(a,b,100*x.sure.mean(),x.sure.sum()) for a,b in((-2,-.75),(-.75,-.5),(-.5,-.25),(-.25,0),(0,.25),(.25,1)) for x in[S[S.feh.between(a,b)]]))
    P('\nDo they move?  DESI against Gaia\'s mean velocity');c=S[~S.orbit&(S.nss.fillna(0)==0)&S.rv.notna()&S.vd.notna()].copy();c['dv']=(c.vd-c.rv);c['gb']=pd.cut(c.gm,[0,12,12.5,13,13.5,14,14.6]);b=c[c.sure];w=b.gb.value_counts(normalize=True)
    for v in(4,6,8,10): o=c[~c.star&(c.anti<3)];p=sum(w[k]*(abs(x.dv)>v).mean() for k,x in o.groupby('gb',observed=True) if k in w);y=(abs(b.dv)>v).mean();P('  over %2d km/s: barium %.3f +- %.3f (%d), ordinary giants as bright %.3f'%(v,y,(y*(1-y)/len(b))**.5,len(b),p))
    for a,x in(('barium',S[S.sure]),('ordinary',S[~S.star])): P('  %-9s RUWE over 1.4: %.3f; a binary in DR3: %.3f; both of %d'%(a,(x.ruwe>1.4).mean(),(x.nss>0).mean(),len(x)))
    o=S[S.orbit&~S.solution_type.fillna('').str.startswith('Puls')&S.period.notna()&(S.teff>4300)].copy();b=o[o.star];n=o[~o.star]
    P('\nGaia DR4 orbits:',len(o),'giants, of them barium stars',len(b));P('  period: barium %.0f-%.0f d, median %.0f; others median %.0f'%(b.period.min(),b.period.max(),b.period.median(),n.period.median()))
    P('  partner mass at a mean tilt (giant 1.3): barium %.2f-%.2f; as many barium stars per giant outside 0.35-1.1 Msun or under 100 d would give %.1f, seen %d'%(b.m2.min(),b.m2.max(),len(b)/(L:=(o.m2.between(.35,1.1)&(o.period>100))).sum()*(~L).sum(),(b.m2.lt(.35)|b.m2.gt(1.1)|(b.period<100)).sum()))
    P('  spread of partner masses against the others: Kolmogorov p %.3f; dispersion of ln m2 %.2f against %.2f'%(ks_2samp(b.m2,n.m2)[1],np.log(b.m2).std(),np.log(n.m2).std()));z=[np.log(n.m2.sample(len(b),random_state=i)).std() for i in range(4000)];P('  as narrow a spread by chance: %.4f'%np.mean(np.array(z)<=np.log(b.m2).std()))
    M=np.linspace(.2,3,800)
    for m1 in(1,1.5,2,2.5): f=[np.interp(rg.choice(b.fm.values,len(b)).mean(),.589*M**3/(m1+M)**2,M) for _ in range(800)];P('  one mass for all partners, orbits tilted at random, giants of %.1f Msun: %.2f +- %.2f'%(m1,np.interp(b.fm.mean(),.589*M**3/(m1+M)**2,M),np.std(f)))
    k=o[o.period.between(100,2500)&o.m2.between(.35,1.1)];P('  eccentricity: barium median %.2f, others like them %.2f (%d); one-sided p %.3f'%(k[k.star].eccentricity.median(),k[~k.star].eccentricity.median(),(~k.star).sum(),mannwhitneyu(k[k.star].eccentricity,k[~k.star].eccentricity,alternative='less')[1]))
    x=o[o.period.between(400,1300)&o.m2.between(.35,1.1)&~o.star]
    for l,h in((0,.1),(.1,1)): y=x[(x.eccentricity>=l)&(x.eccentricity<h)].ba;P('  light partners at 400-1,300 d, not barium stars, e %.1f-%.1f: mean barium score %+.2f +- %.2f (%d)'%(l,h,y.mean(),y.std()/len(y)**.5,len(y)))
    x=o[(o.period<100)&o.m2.between(.35,1.1)];P('  as many as among such partners beyond 100 d would make %.1f barium stars of the %d under 100 d; seen %d'%(b.period.gt(100).sum()/L.sum()*len(x),len(x),x.star.sum()))
    E=pd.read_parquet(D+'epochs-cal.parquet');E=E[E.source_id.isin(b.source_id)&E.vcal.notna()&(E.fiberstatus==0)]
    P('\nsource_id, DR4 period, e, K, partner at mean tilt; DESI velocity less gamma, seen / foretold')
    for _,r in b.sort_values('period').iterrows(): x=E[E.source_id==r.source_id];P('  %d %7.0f d  e %.2f  K %4.1f  %.2f Msun  barium %.1f lanthanum %.1f   '%(r.source_id,r.period,r.eccentricity,r.k1,r.m2,r.ba,r.la)+'%.1f / %.1f'%(x.vcal.mean()-r.gamma,(r.k1*shape(x.t,r.period,r.t_periastron+936.875,r.eccentricity,r.arg_periastron)).mean()))
    t=S[S.star].sort_values('ba',ascending=False)[['source_id','ra','dec','gm','bp_rp','teff','logg','feh','ba','la','sure',*BA,'rv','vd','ruwe','nss','period','eccentricity','k1','m2']].rename(columns={'gm':'g','rv':'gaia_rv','vd':'desi_rv','period':'dr4_period','eccentricity':'dr4_e','k1':'dr4_k1'});t.to_csv(H+'barium-giants.csv',index=False,float_format='%.5g' if False else None)
    for c_ in t.columns:
        if t[c_].dtype.kind=='f': t[c_]=t[c_].round(6 if c_ in('ra','dec') else 3)
    t.to_csv(H+'barium-giants.csv',index=False)
if __name__=='__main__' and sys.argv[1]=='say': say()
