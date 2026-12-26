"""Field or scarce metals?  The locked stars' edge excess (h1 - Claret's model, compare.py's cut, under 6,100 K) against Gaia DR4's calcium-triplet activity index and spectroscopic [M/H] (activity-metallicity.csv, pulled by the house, Fable 5.1), and the excess again with each star's own [M/H] in the model.
Run from the repository root:  python3 reviews/duet-findings/masses/limb-darkening/activity.py > reviews/duet-findings/masses/limb-darkening/activity-output.txt"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../old-stars'];import measure as M;rng=np.random.default_rng(0)
s=pd.read_csv(H+'stars.csv').set_index('row_id');s=s[s.h1.notna()&(s.chi<3)&(s.b<.65)&(s.h1_e<.02)&(s.Teff>=4800)&(s.Teff<6100)];g=pd.read_csv(H+'activity-metallicity.csv').set_index('row_id').reindex(s.index);s['P']=pd.read_csv(H+'../companions/companions.csv').set_index('row_id').P
s['d']=s.h1-s.mod1;s['z']=g.mh_gspspec_calib.fillna(g.mh_gspspec);s['zp']=g.mh_gspphot;s['act']=g.activityindex.where(g.activityindex_input.astype(str).str.contains('ESPCS|EspCs|ESP',case=False,na=False));w=lambda e:1/(e**2+.012**2)
def mean(v,e): q=w(e);return (q*v).sum()/q.sum(),q.sum()**-.5
rk=lambda x:pd.Series(np.asarray(x)).rank().values
def corr(a,b): r=np.corrcoef(rk(a),rk(b))[0,1];z=[np.corrcoef(rk(a),rng.permutation(rk(b)))[0,1] for _ in range(5000)];return '%+.2f (chance %.4f, n %d)'%(r,np.mean(np.abs(z)>=abs(r)),len(a))
def partial(a,b,c):
    R=lambda y:rk(y)-np.polyval(np.polyfit(rk(c),rk(y),1),rk(c));return corr(R(a),R(b))
print('inputs of the activity index:',g.activityindex_input.value_counts().to_dict())
for n in('z','zp'): k=s[n].notna();print({'z':'GSP-Spec','zp':'GSP-Phot'}[n],'[M/H]: n %d, median %+.2f, middle 68%% %+.2f to %+.2f'%(k.sum(),s[n].median(),*s[n].quantile([.16,.84])))
print('excess as tabled %+.4f +- %.4f'%mean(s.d,s.h1_e))
for n in('z','zp'):
    k=s[s[n].notna()];m=np.array([np.ravel(M.model(t,l,float(np.clip(z,-1,.4))))[0] for t,l,z in zip(k.Teff,k.logg,k[n])]);print(f"  with each star's own [M/H] ({n}): %+.4f +- %.4f"%mean(k.h1-m,k.h1_e),' (same stars at solar %+.4f)'%mean(k.d,k.h1_e)[0]);s.loc[k.index,'d_'+n]=k.h1-m
for a,b,t in(('d','z','excess, [M/H]'),('d','act','excess, activity'),('act','P','activity, period'),('act','z','activity, [M/H]'),('d','P','excess, period')): k=s[s[a].notna()&s[b].notna()];print('  rank correlation of',t,corr(k[a],k[b]))
k=s[s.act.notna()&s.z.notna()];print('  excess and activity, period held',partial(k.d,k.act,k.P));print('  excess and activity, [M/H] held',partial(k.d,k.act,k.z));print('  excess and period, activity held',partial(k.d,k.P,k.act))
q=np.quantile(s.act.dropna(),[0,1/3,2/3,1])
for lo,hi in zip(q[:-1],q[1:]): k=s[(s.act>=lo)&(s.act<=hi)];print('  activity index %.4f to %.4f nm: n %d, median period %.1f d, excess %+.4f +- %.4f; at own [M/H] %+.4f +- %.4f'%(lo,hi,len(k),k.P.median(),*mean(k.d,k.h1_e),*mean(k.d_z.dropna(),k.h1_e[k.d_z.notna()])))
