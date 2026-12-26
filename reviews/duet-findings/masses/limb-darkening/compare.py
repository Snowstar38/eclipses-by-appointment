"""Stars locked to a red dwarf beside planet hosts: how far each star's edge is from Claret's (2017) non-magnetic atmospheres, h1 (brightness at mu 2/3) and h2 (its drop to mu 1/3).
Means are weighted by each star's error with 0.012 of real spread added.   Run from the repository root:  python3 reviews/duet-findings/masses/limb-darkening/compare.py > reviews/duet-findings/masses/limb-darkening/compare-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.path.insert(0,os.path.join(H,'..','..','old-stars'))
import measure as M,isofit as IF;R=lambda f:pd.read_csv(os.path.join(H,f));rng=np.random.default_rng(0)
c=pd.read_csv(os.path.join(H,'..','companions','companions.csv')).set_index('row_id');g=pd.read_csv(os.path.join(H,'..','companions','gaia-dr3.csv')).set_index('source_id');sm=pd.read_csv(os.path.join(H,'..','companions','sample.csv')).set_index('row_id');G=g.reindex(sm.sid).set_index(sm.index)
ro=pd.read_csv(os.path.join(H,'..','..','circularisation','spin','rotation.csv')).groupby('row_id').rms.median()
def mean(v,e): w=1/(e**2+.012**2);return (w*v).sum()/w.sum(),w.sum()**-.5
def cut(d,e): return d[d.h1.notna()&(d.chi<3)&(d.b<.65)&(d.h1_e<e)]
T_=((4800,5500),(5500,5800),(5800,6100),(6100,6500),(6500,7000))
for f,e,nm in(('',.02,'only the companion\'s light in the aperture'),('-free-light',.06,'any other light in the aperture left free')):
    a=cut(R(f'stars{f}.csv').set_index('row_id'),e);b=cut(R(f'control{f}.csv'),e);print(f'\n{nm}\n  Teff        locked stars: n   h1 - model        h2 - model          planet hosts: n   h1 - model        h2 - model        difference in h1')
    for lo,hi in T_+((4800,6100),(6100,7000)):
        o=[]
        for d in(a,b): k=d[d.Teff.between(lo,hi-1)];o.append((len(k),*mean(k.h1-k.mod1,k.h1_e),*mean(k.h2-k.mod2,k.h2_e)))
        x,y=o;print(f'  {lo}-{hi}  {x[0]:15d}  {x[1]:+.4f} +- {x[2]:.4f}  {x[3]:+.4f} +- {x[4]:.4f} {y[0]:15d}  {y[1]:+.4f} +- {y[2]:.4f}  {y[3]:+.4f} +- {y[4]:.4f}   {x[1]-y[1]:+.4f} +- {np.hypot(x[2],y[2]):.4f}')
    if f: continue
    a['d']=a.h1-a.mod1;b['d']=b.h1-b.mod1;A=a;B_=b
print('\nis it the temperature scale?')
t=(G.phot_bp_mean_mag-G.phot_rp_mean_mag).reindex(A.index);A['Tc']=5772/IF.Tcol(.82,0.)*IF.Tcol(t-.03,0.);q=A[A.Teff<6100];print(f'  locked stars under 6100 K: colour temperature (0.03 mag of reddening) minus the one used, median {np.nanmedian(q.Tc-q.Teff):+.0f} K')
s=pd.read_csv(os.path.join(H,'planet-hosts-sample.csv')).set_index('ID');print(f'  planet hosts: spectroscopic minus TIC temperature, median {np.nanmedian(s.hoststar_temperature-s.Teff):+.0f} K')
m=M.model(q.Tc.fillna(q.Teff).values,q.logg.values);print('  locked stars under 6100 K, h1 - model on colour temperatures: %+.4f +- %.4f'%mean(q.h1-m[:,0],q.h1_e));slope=(M.model(6000,4.4)[0]-M.model(5600,4.4)[0])/400;print(f'  model h1 rises by {slope*100:.4f} per 100 K, so the excess would need temperatures {mean(q.d,q.h1_e)[0]/slope:.0f} K too low')
for z in(-.5,.2): print(f'  model h1 at [M/H] {z:+.1f} minus solar, 5700 K: {M.model(5700,4.4,z)[0]-M.model(5700,4.4)[0]:+.4f}')
print('\nwhat the excess goes with, locked stars (weighted fit of h1 - model on temperature and one more; per 1000 K, per tenfold)')
A['P']=c.P;A['rms']=ro;
for nm,x in(('orbital (= spin) period',np.log10(A.P)),('spot wave amplitude',np.log10(A.rms)),('k (radius ratio, per 0.1)',A.k*10),('impact parameter',A.b)):
    for lab,k in(('under 6100 K',A.Teff<6100),('all',A.Teff>0)):
        i=k&x.notna();X=np.c_[np.ones(i.sum()),(A.Teff[i]-5800)/1000,x[i]-x[i].median()];w=1/np.hypot(A.h1_e[i],.012).values;C=np.linalg.inv((X*w[:,None]).T@(X*w[:,None]));v=C@((X*w[:,None]).T@(A.d[i]*w));print(f'  {nm:28s}{lab:14s} n {i.sum():3d}  {v[2]:+.4f} +- {C[2,2]**.5:.4f}')
q=A[A.Teff<6100]
for lo,hi in((0,4),(4,7),(7,12),(12,60)): k=q[(q.P>=lo)&(q.P<hi)];print(f'  period {lo}-{hi} d: n {len(k):2d}, h1 - model %+.4f +- %.4f'%mean(k.d,k.h1_e))
i=R('inject.csv');i=i[i.h1_e<.02];print(f'\nknown edges put into the stars\' own residuals: {len(i)} come back with h1 off by {np.mean(i.h1-i.h1_in):+.4f} +- {np.std(i.h1-i.h1_in)/len(i)**.5:.4f}, scatter {np.std((i.h1-i.h1_in)/i.h1_e):.2f} of the errors')
h=R('planet-hosts.csv');print(f'ten hosts measured by Maxted (2023): h1 here minus his %+.4f +- %.4f, h2 %+.4f'%(np.mean(h.h1-h.h1_pub),np.std(h.h1-h.h1_pub)/10**.5,np.mean(h.h2-h.h2_pub)))
print('\nall at once, locked stars under 6100 K: temperature (1000 K), log period, k (0.1), impact parameter')
i=(A.Teff<6100);X=np.c_[np.ones(i.sum()),(A.Teff[i]-5800)/1000,np.log10(A.P[i])-.85,A.k[i]*10-2,A.b[i]-.25];w=1/np.hypot(A.h1_e[i],.012).values;C=np.linalg.inv((X*w[:,None]).T@(X*w[:,None]));v=C@((X*w[:,None]).T@(A.d[i]*w));print('  '+'  '.join(f'{n} {a:+.4f} +- {b:.4f}' for n,a,b in zip(('level','temperature','log period','k','b'),v,np.diag(C)**.5)))
for nm,d in(('locked',A),('hosts',B_)):
    for lo,hi in((0,.3),(.3,.65)): k=d[(d.Teff<6100)&(d.b>=lo)&(d.b<hi)];print(f'  {nm}, impact parameter {lo}-{hi}: n {len(k):2d}, h1 - model %+.4f +- %.4f'%mean(k.d,k.h1_e))
p=[];q=A[A.Teff<6100];h=B_[B_.Teff<6100]
a_,b_=mean(q.d,q.h1_e)[0],mean(h.d,h.h1_e)[0];d=np.r_[q.d,h.d];e=np.r_[q.h1_e,h.h1_e];n=len(q)
for _ in range(20000): j=rng.permutation(len(d));p.append(mean(d[j[:n]],e[j[:n]])[0]-mean(d[j[n:]],e[j[n:]])[0])
print(f'  labels shuffled between the two samples: a difference as large {np.sum(np.abs(p)>=abs(a_-b_))} times in 20000')
r=np.corrcoef(np.argsort(np.argsort(q.P)),np.argsort(np.argsort(q.d)))[0,1];z=np.array([np.corrcoef(np.argsort(np.argsort(q.P)),rng.permutation(len(q)))[0,1] for _ in range(20000)]);print(f'  rank correlation of excess and period {r:+.2f}, chance {np.mean(np.abs(z)>=abs(r)):.4f}')
print('\nsigns of magnetic activity')
u=R('galex.csv').set_index('id').nuv;s['x']=u.reindex(s.index.astype(str)).values-s.G;k=s.x.notna()&s.bp_rp.between(.6,1.2);f=np.polyfit(s.bp_rp[k],s.x[k],2);k&=(s.x-np.polyval(f,s.bp_rp)).abs()<.6;f=np.polyfit(s.bp_rp[k],s.x[k],2)
W=R('stars.csv').set_index('row_id');Z=G.reindex(W.index);W['col']=Z.phot_bp_mean_mag-Z.phot_rp_mean_mag;W['r']=u.reindex(W.index)-Z.phot_g_mean_mag-np.polyval(f,W.col);k=W.col.between(.65,1.05)&W.r.notna()
print(f'  near-ultraviolet (GALEX) against planet hosts of the same BP-RP: {k.sum()} locked stars {W.r[k].median():+.2f} mag (median; hosts scatter by {1.48*(s.x-np.polyval(f,s.bp_rp))[s.bp_rp.between(.65,1.05)].abs().median():.2f})')
q=A[A.Teff<6100].join(W.r);q=q[q.r.notna()];r=np.corrcoef(q.r.rank(),q.d.rank())[0,1];z=np.array([np.corrcoef(q.r.rank(),rng.permutation(len(q)))[0,1] for _ in range(20000)]);print(f'  the {len(q)} measured ones: rank correlation of h1 excess and ultraviolet colour residual {r:+.2f} (minus: brighter edge, brighter ultraviolet), chance {np.mean(np.abs(z)>=abs(r)):.3f}')
x=pd.read_csv(os.path.join(H,'..','..','xrays','counts.csv')).set_index('row_id').rename(columns=dict(n='nx'));q=W[W.Teff<6100][['Teff']].join(x[['nx','bkg','exp']],how='inner').join(c.P);q=q[q.exp>0]
for lo,hi in((0,7),(7,12),(12,60)): k=q[(q.P>=lo)&(q.P<hi)&(q.nx<60)];print(f'  X-rays (eRASS1), period {lo}-{hi} d: {len(k)} stars, {k.nx.sum()} counts over {k.bkg.sum():.0f}, {(k.nx.sum()-k.bkg.sum())/k.exp.sum()*1e3:+.1f} +- {k.nx.sum()**.5/k.exp.sum()*1e3:.1f} per ks')
