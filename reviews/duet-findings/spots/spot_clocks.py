"""Which of the catalogue's wandering clocks are only spots?  The shapes of the eclipses alone (lean fitted with the time of each eclipse free) give each star's ratio; ratio times slope then says how far spots pull each eclipse time, and that is taken off.
A clock that spots drive goes quiet; one that a third star drives does not care.  Run from the repository root:  python3 reviews/duet-findings/spots/spot_clocks.py > reviews/duet-findings/spots/spot-clocks-output.txt   (20 s; writes spot-clocks.csv)"""
from spin import *
import glob
o=table().set_index('row_id');d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n']);d['W']=o.W.reindex(d.row_id).values
d=d[(d.kind<2)&(d.quality>.6)&(d.lean.abs()<3)&(d.lean_e<1.5)&(d.W<.25*d.Prot)].copy();d['fac']=-d.rho*d.shift_e/d.lean_e;d['tc']=d['shift']+d.fac*d.lean;d['te']=d.shift_e*np.sqrt(np.clip(1-d.rho**2,1e-4,1))
names=set()
for p in glob.glob(F+'timing/etv*sweep*.csv')+glob.glob(F+'timing/*etv*.csv')+[F+'timing/untimed-clocks.csv']:
    try: a=pd.read_csv(p)
    except Exception: continue
    k=[c for c in('review_id','row_id') if c in a]
    c2=[c for c in a.columns if c in('chi2r_lin','sector_chi2_red')]
    if k and c2: names|=set(a[k[0]][a[c2[0]]>6])
    elif k and 'chi2_line' in a and 'dof_line' in a: names|=set(a[k[0]][a.chi2_line>6*a.dof_line])
def line(t,y,e):
    X=np.c_[np.ones(len(t)),t-t.mean()][:,:2 if np.ptp(t)>60 and len(t)>3 else 1];w=1/np.hypot(e,.15)
    for _ in range(10): b=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0];r=y-X@b;w=1/np.hypot(e,.15)/np.sqrt(1+(r/3/np.hypot(e,1.4826*np.median(np.abs(r))+.05))**2)
    return r
R=[]
for (i,k),q in d.groupby(['row_id','kind']):
    if len(q)<8 or q.sector.nunique()<3: continue
    x=q.s.values;w=1/np.hypot(q.lean_e.values,.01)**2.;b=(w*x*q.lean.values).sum()/((w*x*x).sum());be=(w*x*x).sum()**-.5;y=q.lean.values-b*x;be*=max(1,np.sqrt((w*y*y).sum()/(len(q)-1)))
    f=lambda c:1.4826*np.median(np.abs(line(q.t.values,q.tc.values-c*q.fac.values*x,q.te.values)));r0,r1,r2=f(0),f(b),f(-1.9);R.append((i,int(k),len(q),q.sector.nunique(),b,be,np.sqrt((x*x).mean()),r0,r1,r2,q.te.median(),i in names))
t=pd.DataFrame(R,columns='row_id kind n sectors ratio_shape err wave scatter after after_model light_error listed'.split());t.round(3).to_csv(H+'spot-clocks.csv',index=False,lineterminator='\n')
g=t[(t.ratio_shape<-3*t.err)];print(len(t),'clocks with a clean wave;',len(g),'whose eclipse shapes alone show the wave to be the eclipsed star\'s (3 sigma);',(t.ratio_shape>3*t.err).sum(),'the other way');u=g[g.scatter>1.5*g.light_error]
print('of these',len(u),'scatter more than 1.5 times their light allows: median scatter %.2f min, %.2f once the spots\' share is taken off; quieter in %d of %d'%(u.scatter.median(),u.after.median(),(u.after<u.scatter).sum(),len(u)));z=t[(t.ratio_shape.abs()<2*t.err)&(t.err<.6)&(t.scatter>1.5*t.light_error)];print('waves not the eclipsed star\'s (|ratio| under 2 sigma, error under 0.6):',len(z),'with excess scatter; the standard correction (-1.9) would quiet',(z.after_model<z.scatter).sum(),'of',len(z))
print('\nclocks quieted by a quarter or more:');print(g[(g.after<.75*g.scatter)].sort_values('scatter',ascending=False).round(2).to_string(index=False));print('\nlisted as wandering in timing/ and scattering over 0.5 min, with the wave the star\'s own:');print(g[g.listed&(g.scatter>.5)].sort_values('scatter',ascending=False).round(2).to_string(index=False))
