"""What the leans of spin.py say about groups of stars, and what spots do to the eclipse clock.
Run from the repository root:  python3 reviews/duet-findings/spots/groups.py > reviews/duet-findings/spots/groups-output.txt   (after spin.py; 15 s; writes lean.png and clock-noise.csv)"""
from spin import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
t=pd.read_csv(H+'stars.csv');g=t[~t.aside&(t.wave>4*t.noise)&(t.quality>.6)&(t.Prot<12)].copy();o=table().set_index('row_id');rng=np.random.default_rng(2)
def pop(q,n):
    """share of stars turning with the orbit, against it, or whose wave belongs to another star, in a mixture: ratio ~ -2 +- 0.9, +2 +- 0.9, 0 +- 0.5, each widened by its error"""
    from scipy.stats import norm
    L=np.array([norm.pdf(q.ratio,m,np.hypot(s,q.err)) for m,s in((-2,.9),(2,.9),(0,.5))]).T+1e-4/20;p=np.ones(3)/3
    for _ in range(3000): w=L*p;w/=w.sum(1)[:,None];p=w.mean(0)
    # upper limit on the backwards share: 95% by profile
    best=np.log(L@p).sum();up=p[1]
    for x in np.linspace(p[1],1,400):
        r=np.array([p[0]+1e-9,p[2]+1e-9]);r/=r.sum()
        for _ in range(100): a=np.c_[L[:,0]*r[0]*(1-x),L[:,2]*r[1]*(1-x)];b=a/(a.sum(1)+L[:,1]*x)[:,None];r=b.sum(0);r/=r.sum()
        if best-np.log(L[:,0]*r[0]*(1-x)+L[:,2]*r[1]*(1-x)+L[:,1]*x).sum()>1.92: up=x;break
    print(f'  {n}: {len(q)} rows; with the orbit {p[0]:.2f}, against {p[1]:.2f} (under {up:.2f} at 95%), wave from elsewhere {p[2]:.2f}');return p
print('primary eclipses, error under 1:');q=g[(g.kind==0)&(g.err<1)&(g.P>1.6)];pop(q,'all');lock=np.abs(q.Prot/q.P-1);pop(q[lock<.1],'spin within 10% of the orbit');u=q[(lock>.1)&(np.abs(q.P/q.Prot-2)>.2)];pop(u,'spin off the orbit by more');pop(q[q.P>6],'P over 6 d')
w=1/(u.err**2+.5**2);print('  spin off the orbit: weighted mean ratio %.2f +- %.2f'%((w*u.ratio).sum()/w.sum(),w.sum()**-.5));print(u.sort_values('err')['row_id tic P Prot e n wave ratio err ctrl ctrl_e quality'.split()].round(3).to_string(index=False))
v=g[(g.kind==0)&g.pred.notna()&(g.err<1)&(g.P>2)&(g.b<1)].copy();v['f']=v.ratio/v.pred;v['fe']=v.err/np.abs(v.pred);from scipy.optimize import minimize
print('\nmeasured over model for rows with a weighed dark companion (b < 1), clipped at the median +- 3:');k=np.abs(v.f-v.f.median())<3*np.hypot(v.fe,.5);x=v[k]
for s in(0,.3,.5): w=1/(x.fe**2+s*s);print('  %d rows, own scatter %.1f: %.2f +- %.2f'%(len(x),s,(w*x.f).sum()/w.sum(),w.sum()**-.5))
for a,b in((0,.3),(.3,.55),(.55,1)):
    y=x[x.b.between(a,b)]
    if len(y)>2: w=1/(y.fe**2+.09);print(f'  impact parameter {a}-{b}: {len(y)} rows, {(w*y.f).sum()/w.sum():.2f} +- {w.sum()**-.5:.2f}')
print('\nwhose spots: both eclipses measured to better than 0.8, one lean past 3 sigma');m=g[g.kind==0].merge(g[g.kind==1],on='row_id',suffixes=('','2'));m=m[(m.err<.8)&(m.err2<.8)&((np.abs(m.ratio)>3*m.err)|(np.abs(m.ratio2)>3*m.err2))]
print(m['row_id tic P Prot wave ratio err ratio2 err2 d_pri d_sec'.split()].round(3).to_string(index=False))
# the clock
d=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n']);d['W']=o.W.reindex(d.row_id).values;d=d[(d.kind==0)&(d.quality>.6)&(d.lean.abs()<3)&(d.lean_e<1.5)&(d.W<.25*d.Prot)];d['fac']=-d.rho*d.shift_e/d.lean_e;d['tc']=d['shift']+d.fac*d.lean;d['tc_e']=d.shift_e*np.sqrt(np.clip(1-d.rho**2,1e-4,1))
print('\nprimary eclipse times about a straight line, before and after taking off what the spots do (the ratio learnt from the other sectors only), minutes rms:');R=[]
for i in g[(g.kind==0)&(g.ratio<-4*g.err)&(g.err<1.)].sort_values('err').row_id:
    q=d[d.row_id==i];S=q.sector.unique()
    if len(S)<3 or len(q)<15: continue
    c=np.empty(len(q))
    for s in S: a=(q.sector!=s).values;c[~a]=fit(q[a])['ratio']
    f=lambda y:1.4826*np.median(np.abs(y-np.median(y)));l=lambda y:clock(q.t.values,y,q.tc_e.values)[0];b,a_=l(q.tc.values),l(q.tc.values-q.fac.values*c*q.s.values);R.append((i,len(q),f(b),f(a_),np.median(q.tc_e)));print('  %-6s %4d eclipses  %.2f -> %.2f  (light alone allows %.2f)'%R[-1])
z=d.groupby('row_id').apply(lambda q:pd.Series(dict(P=o.P[q.name],Prot=q.Prot.median(),n=len(q),wave=np.sqrt((q.s**2).mean()),minutes=2*np.sqrt(((q.fac*q.s)**2).mean()),light_error=q.tc_e.median())),include_groups=False).reset_index();z.round(4).to_csv(H+'clock-noise.csv',index=False,lineterminator='\n');print('\nexpected spot noise of a primary time (ratio 2):',len(z),'rows with a clear wave; median %.2f min, over 0.5 min in %d, over 1 in %d, over 2 in %d; larger than the light\'s own error in %d'%(z.minutes.median(),(z.minutes>.5).sum(),(z.minutes>1).sum(),(z.minutes>2).sum(),(z.minutes>z.light_error).sum()))
# figure
E_=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/events.csv.gz')).merge(pd.read_csv(os.path.expanduser('~/.cache/duet-spots/slopes.csv.gz')),on=['row_id','kind','n']);E_['W']=o.W.reindex(E_.row_id).values;E_['P']=o.P.reindex(E_.row_id).values;E_=E_[(E_.quality>.6)&(E_.lean_e<.4)&(E_.W<.25*E_.Prot)&(E_.P>1.6)&~E_.row_id.isin(t[t.aside].row_id)];fig,ax=plt.subplots(1,3,figsize=(13,4));B=np.array([-.06,-.035,-.02,-.012,-.006,-.002,.002,.006,.012,.02,.035,.06])
for k,c,n in((2,'#999999','control windows'),(0,'#c0392b','primary eclipses')):
    q=E_[E_.kind==k];b=np.digitize(q.s,B);X=[];Y=[];Z=[]
    for j in range(1,len(B)):
        a=q[b==j];w=1/(a.lean_e**2+.05**2)
        if len(a)>8: m_=(w*a.lean).sum()/w.sum();X.append(a.s.mean());Y.append(m_);Z.append(np.sqrt((w*w*(a.lean-m_)**2).sum())/w.sum())
    ax[0].errorbar(X,Y,Z,fmt='o',color=c,label=n);print('\nlean by slope,',n+':',' '.join('%+.4f: %+.4f(%.4f)'%v for v in zip(X,Y,Z)))
s_=np.array([-.05,.05]);ax[0].plot(s_,-1.9*s_,'k--',lw=.8,label='star turning with its orbit (model)');ax[0].plot(s_,1.9*s_,'k:',lw=.8,label='turning against it');ax[0].set(xlabel='slope of the star\'s light, per radian of turning',ylabel='lean of the eclipse',title='All rows with a clear spot wave',ylim=(-.12,.12));ax[0].legend(fontsize=7)
for a,i in zip(ax[1:],('R361','R2330')):
    q=d[d.row_id==i];r,j=clock(q.t.values,q['shift'].values,q.shift_e.values);v=q.shift_e**2+j*j;L=q.lean-q.rho*q.lean_e*q.shift_e/v*r;e=q.lean_e*np.sqrt(1-q.rho**2*q.shift_e**2/v);a.errorbar(q.s,L,e,fmt='.',color='#c0392b',lw=.5,ms=4);x=g[(g.row_id==i)&(g.kind==0)].iloc[0];l=np.array([q.s.min(),q.s.max()]);a.plot(l,x.ratio*l,'k-',lw=1);a.set(title=f'{i}: orbit {x.P:.2f} d, spin {x.Prot:.2f} d, {x.ratio:.1f} ± {x.err:.1f}',xlabel='slope per radian',ylim=(-.25,.25))
plt.tight_layout();plt.savefig(H+'lean.png',dpi=110,metadata={'Software':None})
