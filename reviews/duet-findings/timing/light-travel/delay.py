"""Is the second eclipse late by the time light takes across the orbit?  On a circular orbit the eclipse in which the heavier star is in front comes late by
2 (a2 - a1)/c = 2 (a/c) (1 - q)/(1 + q), a1 and a2 the two stars' distances from the common centre: 10-30 s for the catalogue's pairs, nothing for twins, and early where the table's
primary hides the lighter star.  A single pair cannot show it (e cos w of 0.0001 moves the eclipse as far), a few hundred can: a leftover eccentricity points either way, light only one.
Prediction, from no eclipse time: (1) rows with Gaia's K1: masses/companions or an M_G mass for star 1, star 2 from the mass function; (2) rows without: near the main sequence in Gaia DR3's
colours, q from the ratio of the two eclipse depths (the relation the K1 rows give).  Observed: stars.csv and sectors.csv (fit.py), secondary minus primary minus half a period, sector by sector.
Model: observed = scale x predicted + constant, with a narrow and a wide Gaussian of e cos w for the leftover eccentricities.  Errors by bootstrap over stars.
Null: a sector's odd primaries against its even ones, run through the same fit.  Also: how round the orbits are, and whether small eccentricities go with Gaia's third bodies (gaia-geometry/pm-walk).
Writes delay.csv.  Run from the repository root:  python3 reviews/duet-findings/timing/light-travel/delay.py > reviews/duet-findings/timing/light-travel/delay-output.txt   (1 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]="1"
import warnings,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import minimize
warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';D=H+'../../';G,MS,c=6.674e-11,1.989e30,2.998e8;rd=lambda f:pd.read_csv(D+f).drop_duplicates('row_id').set_index('row_id')
S=pd.read_csv(H+'sample.csv').set_index('row_id');o=pd.read_csv(H+'stars.csv').set_index('row_id').join(S[['tic','tmag','K1','e','side']]);z=pd.read_csv(H+'sectors.csv')
h=rd('masses/inverted/hosts.csv');co=rd('masses/companions/companions.csv');sd=rd('masses/inverted/sides.csv')
C=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');sid=C.gaia_dr3_source_id.reindex(o.index).astype('int64')
def comb(x,v):      # weighted mean over sectors with the scatter they ask for
    t=0.;n=len(x);w=1/v;m=(w*x).sum()/w.sum()
    if n>2:
        for _ in range(50):
            w=1/(v+t);m=(w*x).sum()/w.sum();t=max(0.,t+((w*(x-m)**2).sum()-(n-1))/w.sum())
        w=1/(v+t);m=(w*x).sum()/w.sum()
    return m,w.sum()**-.5
R=[]
for k,g in z.groupby('row_id'):
    m,e=comb((g.ds-g.dp).values,(g.ds_e**2+g.dp_e**2).values);u=g[g.null.notna()&(g.null_e>0)];a,b=comb(u.null.values,u.null_e.values**2) if len(u) else (np.nan,np.nan);R.append((k,m,e,a,b,len(g)))
o=o.join(pd.DataFrame(R,columns=['row_id','D','De','N','Ne','ns']).set_index('row_id'))
# (1) masses with K1
mg=h.MG.reindex(o.index);m=pd.Series(np.interp(mg,[-3,.6,1.7,2.6,3.4,4,4.7,5.6,6.5,7.6],[3,2.4,1.8,1.5,1.3,1.15,1,.85,.72,.6]),o.index).where(mg.notna()).where(h.cls.reindex(o.index)!='giant',1.4)
o['K1']=o.K1.fillna(sd.K1.reindex(o.index));o['M1']=co.M1.reindex(o.index).where(lambda x:x.between(.5,2.6)).fillna(m).fillna(1.1);f=o.P*86400*(o.K1*1e3)**3/(2*np.pi*G)/MS;x=.5*o.M1
for _ in range(80): x=(f*(o.M1+x)**2)**(1/3)
o['q']=x/o.M1;size=lambda M:(G*M*MS*(o.P*86400)**2/4/np.pi**2)**(1/3)/c
o['pred']=2*size(o.M1*(1+o.q))*(1-o.q)/(1+o.q)*np.where(o.side=='B',-1,1);o['J']=o.d_sec/o.d_pri;o['how']=np.where(o.K1.notna(),'K1','')
# (2) q from the depth ratio
g=pd.read_csv(H+'gaia-dr3.csv').drop_duplicates('source_id').set_index('source_id').reindex(sid.values);g.index=o.index
br=[0,.2,.4,.6,.75,.82,.95,1.1,1.3,1.6,1.9];col=g.phot_bp_mean_mag-g.phot_rp_mean_mag-g.ebpminrp_gspphot.fillna(0)
ab=np.interp(col,br,[1,1.9,2.7,3.5,4.2,4.7,5.3,6,6.8,7.9,9])-(g.phot_g_mean_mag+5*np.log10(g.parallax.where(g.parallax>8*g.parallax_error)/100)-g.ag_gspphot.fillna(0));Mc=np.interp(col,br,[2.2,1.75,1.5,1.28,1.1,1,.9,.8,.72,.62,.55])
k=(o.how=='K1')&(o.sn2>20)&(o.q<1.1)&(o.J<1.05)&(ab<1.3)&(o.side!='B')&(o.K1>5);lj=np.log10(o.J.where(o.J<1,1/o.J).clip(.02,1));p=np.polyfit(lj[k],o.q[k],2);print(k.sum(),'rows give q from the depth ratio J: q at J = 0.02, 0.1, 0.4, 1:',np.polyval(p,np.log10([.02,.1,.4,1])).round(2),'scatter',round((o.q[k]-np.polyval(p,lj[k])).std(),3))
n=(o.how=='')&(ab<1.3)&(o.sn2>6);o.loc[n,'q']=np.polyval(p,lj[n]).clip(.2,1);o.loc[n,'M1']=Mc[n];o.loc[n,'pred']=(2*size(o.M1*(1+o.q))*(1-o.q)/(1+o.q)*np.where(o.J>1,-1,1))[n];o.loc[n,'how']='J'
o['unit']=2*o.P*86400/np.pi
A=o[o.D.notna()&(o.De<60)&(o.D.abs()<.02*o.unit)&o.pred.notna()&(o.q<1.6)].copy()
def fit(a,const=True):
    x,m,e,u=a.T
    def nll(v):
        s,c0,lt,f,lw=v;f=1/(1+np.exp(-np.clip(f,-30,30)));mu=s*m+(c0*10 if const else 0);v1=e**2+(np.exp(min(lt,0))*u)**2;v2=e**2+(np.exp(min(lw,0))*u)**2;r=(x-mu)**2/2
        return -np.log((1-f)*np.exp(-r/v1)/np.sqrt(v1)+f*np.exp(-r/v2)/np.sqrt(v2)+1e-300).sum()
    best=None
    for s0,l0 in((0.,-9.),(1.,-9.),(.5,-7.8)):
        q=np.array([s0,0,l0,-1,-5.5]);sx=np.vstack([q]+[q+d for d in np.diag([.5,.5,.7,.6,.6])]);r=minimize(nll,q,method='Nelder-Mead',options=dict(initial_simplex=sx,maxiter=3000,xatol=1e-3,fatol=1e-3))
        if best is None or r.fun<best.fun: best=r
    return np.r_[best.x[0],best.x[1]*10*const,np.exp(best.x[2]),1/(1+np.exp(-best.x[3])),np.exp(best.x[4]),best.fun]
def boot(t): a,cs,i=t;rng=np.random.default_rng(abs(i));return fit(a[rng.integers(0,len(a),len(a))],cs)[:2] if i>=0 else fit(np.c_[a[:,0],a[rng_perm(-i,len(a)),1],a[:,2:]],cs)[5]
def rng_perm(i,n): return np.random.default_rng(i).permutation(n)
if __name__=='__main__':
    arr=lambda q,x='D',e='De':q[[x,'pred',e,'unit']].values
    with Pool(4) as pool:
        def line(name,q,const=True,B=60,x='D',e='De'):
            a=arr(q,x,e);r=fit(a,const);b=np.array(pool.map(boot,[(a,const,i) for i in range(B)]));w=(np.percentile(b,84,0)-np.percentile(b,16,0))/2
            print(f'{name:46s}{len(q):5d}  scale {r[0]:5.2f} +- {w[0]:.2f}'+(f'  constant {r[1]:5.1f} +- {w[1]:.1f} s' if const else ' '*27)+f'  e cos w: {1-r[3]:.0%} within {r[2]:.1e}, rest {r[4]:.1e}');return r
        print(len(o),'rows;',o.D.notna().sum(),'with a second eclipse near half phase;',len(A),'with a prediction, an error under 60 s and |e cos w| < 0.02; predicted delay 10, 50, 90%:',A.pred.quantile([.1,.5,.9]).round(1).tolist(),'s\n')
        r1=line('all',A);line('all, no constant',A,False);line('Gaia velocity (K1)',A[A.how=='K1'],False);line('no velocity (q from the depths)',A[A.how=='J'],False);line('error < 20 s',A[A.De<20],False);line('error 20-60 s',A[A.De>=20],False)
        for a,b in((1.5,4),(4,6),(6,70)): line(f'period {a}-{b} d',A[A.P.between(a,b)],False)
        line('q < 0.55',A[A.q<.55],False);line('q 0.55-0.8',A[A.q.between(.55,.8)],False);line('q > 0.8 or lighter star hidden',A[(A.q>.8)|(A.pred<0)],False)
        a=arr(A);f0=fit(a*[1,0,1,1],False)[5];fc=fit(a*[1,0,1,1])[5];sh=pool.map(boot,[(a,True,-i) for i in range(1,61)])
        print(f'\n2 x log-likelihood gained by the delay: {2*(f0-r1[5]):.1f} over nothing, {2*(fc-r1[5]):.1f} over one constant for all; predictions shuffled among the rows, 60 times, gain at most {2*(fc-min(sh)):.1f} over the constant')
        N=A[A.Ne.between(0,60,inclusive='neither')];line('null: odd against even primaries',N,False,60,'N','Ne');line('the same rows, the real interval',N,False)
    print('\npredicted delay, rows, median observed (|e cos w| < 0.001 kept)')
    q=A[(A.D-A.pred).abs()<.001*A.unit+3*A.De]
    for a,b in((-60,3),(3,8),(8,12),(12,16),(16,20),(20,26),(26,40),(40,200)):
        t=q[q.pred.between(a,b)]
        if len(t)>4: w=1/(t.De**2+(1e-4*t.unit)**2);print(f'{t.pred.median():6.1f} s {len(t):4d}  median {t.D.median():6.1f}  weighted mean {(w*t.D).sum()/w.sum():6.1f} +- {w.sum()**-.5:.1f}')
    A['ecosw']=(A.D-A.pred)/A.unit;A['ecosw_e']=np.hypot(A.De,5)/A.unit;w=pd.read_csv(D+'gaia-geometry/pm-walk-corrected.csv').drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id');A['walk']=w.chi2_corrected.reindex(sid.reindex(A.index).values).values
    print('\nhow round: rows with e cos w known to 0.0002 or better; within 3 sigma of zero, off by more (4 sigma) but under 0.01; and those with a loud Gaia proper-motion walk (chi2 > 25)')
    for a,b in((1.5,3),(3,4),(4,5),(5,6),(6,8),(8,20)):
        t=A[A.P.between(a,b)&(A.ecosw_e<2e-4)];v=(t.ecosw/t.ecosw_e).abs();k0=v<3;k1=(v>4)&(t.ecosw.abs()<.01);wk=t.walk>25;print(f'{a}-{b} d: {len(t)} rows, {k0.sum()} round (median |e cos w| {t.ecosw[k0].abs().median():.1e}), {k1.sum()} slightly off;  loud: {(k0&wk).sum()} of {(k0&t.walk.notna()).sum()} round, {(k1&wk).sum()} of {(k1&t.walk.notna()).sum()} off')
    print('\nleftover |e cos w| (rows known to 0.00012 or better), by half decade: under 0.0003, to 0.001, to 0.0032, to 0.01; share per factor e between 0.0003 and 0.01')
    for a,b in((1.5,3),(3,4),(4,5),(5,6),(6,8),(8,11)):
        t=A[A.P.between(a,b)&(A.ecosw_e<1.2e-4)];n=np.histogram(t.ecosw.abs(),[0,3e-4,1e-3,3.16e-3,1e-2])[0];k=n[1:].sum();print(f'{a}-{b} d: {n.tolist()}  {k/len(t)/np.log(1e-2/3e-4):.3f} +- {max(k,1)**.5/len(t)/np.log(1e-2/3e-4):.3f}')
    A[['tic','P','how','M1','q','J','side','pred','D','De','ns','N','Ne','ecosw','ecosw_e','walk']].round(6).to_csv(H+'delay.csv',lineterminator='\n')
