"""Adds up turning-light.csv: does the half of the eclipse that hides a star's approaching side run deeper, by the few parts in ten thousand that beaming asks?   Predicted lean of a star locked to its orbit and turning with it:
-alpha (V/c) (pi W/P) (h - K/V).  The second term is the star's own motion round its companion: it goes away from us before the middle of its eclipse and comes back after it, so the light being hidden grows by alpha K/c per radian while the
fitted light outside is taken to go on as the sum of both stars'.  K/V = q/(1+q) for the primary, 1/(1+q) for the second star, q from the ratio of the eclipses' depths (surface brightness) on the main sequence. V = 213 km/s (M / P)^(1/3) with M 1.7 times a single dwarf's mass at the star's colour or temperature; alpha of a black body of the star's temperature at 745 nm.
Spots lean eclipses either way by 1.5 times the wave's slope; that is fitted beside it (star by star the wave's own slope is known).  Errors: bootstrap over stars.
Run from the repository root:  python3 reviews/duet-findings/spots/turning_light_sum.py > reviews/duet-findings/spots/turning-light-output.txt   (15 s)"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';F=H+'../';a=pd.read_csv(os.path.expanduser('~/.cache/duet-spots/turning-light.csv'));k=pd.read_csv(F+'old-stars/kinematics.csv').dropna(subset=['row_id']).drop_duplicates('row_id').set_index('row_id')
a['col']=k.bp_rp.reindex(a.row_id).values;a['MG']=k.M_G.reindex(a.row_id).values
X=[-.1,0,.2,.4,.6,.8,1.,1.3,1.8,2.5];T_=[11000,9700,8100,7100,6400,5800,5300,4600,3900,3400];M_=[3.,2.4,1.85,1.5,1.25,1.05,.92,.75,.58,.35]
bp=pd.read_csv(H+'bright-pool.csv').set_index('row_id');a['Teff']=bp.Teff.reindex(a.row_id).values;a['Teff']=a.Teff.fillna(pd.Series(np.interp(a.col.fillna(.45),X,T_),index=a.index));a['M']=1.7*np.interp(a.Teff,T_[::-1],M_[::-1]);x=19310/a.Teff;AL=lambda T:(lambda x:x*np.exp(x)/(np.exp(x)-1))(19310/T);a['alpha']=AL(a.Teff);a['V']=213*(a.M/a.P)**(1/3);a['unit']=a.V/2.998e5*np.pi*a.W/a.P
TG=np.linspace(3000,30000,400);BB=1/(np.exp(19310/TG)-1)
def companion(T1,J):
    """temperature and mass ratio of a main-sequence companion of relative surface brightness J"""
    T2=np.interp(np.clip(J,.002,1)*np.interp(T1,TG,BB),BB,TG);return T2,np.interp(T2,T_[::-1],M_[::-1])/np.interp(T1,T_[::-1],M_[::-1])
def geometry():
    """grid of companion size k and path b: eclipse shape (on u = -1..1), share of the star's light hidden, and h (beaming_model.py)"""
    sys.path.insert(0,H);from model import x,y,L0;u=np.linspace(-1,1,61);O=[]
    for k_ in np.r_[np.arange(.15,1.,.07),np.arange(1.,1.9,.12)]:
        for b in np.linspace(0,.97,9)*(1+k_)*.95:
            U=np.sqrt((1+k_)**2-b*b);M=np.array([(x-v*U)**2+(y-b)**2<k_*k_ for v in u]).astype('f4');T=M@L0/L0.sum();d=T.max()
            if d<.005: continue
            Q=M@(L0*(1+x))/L0.sum()/d;T=T/d;E=np.c_[T,np.gradient(T,u),T*u];c=np.linalg.lstsq(E,Q,rcond=None)[0];O.append((k_,b,d,c[2]/c[0]/U,T))
    return O
GEO=geometry();GT=np.array([g[4] for g in GEO]);GK,GB,GD,GH=(np.array([g[i] for g in GEO]) for i in range(4))
def size(D1,D2,tau,c):
    """k, b and h of the likeliest geometry for a primary of depth D1, second eclipse D2 and template shape (tau, c)"""
    z=np.abs(np.linspace(-1,1,61))/2;s=np.clip((.5-z)/tau,0,1);s=s*s*(3-2*s)*(1+c*(1-np.minimum(2*z,1)**2))/(1+c);need=D1*(1+D2/D1*GK**2);X=((GT-s)**2).mean(1)/.02**2+(np.log(GD/need)/.1)**2;w=np.exp(-.5*(X-X.min()));w/=w.sum();return (w*GK).sum(),(w*GB).sum(),(w*GH).sum()
a=a[(a.lean.abs()<.3)&(a.misfit<.02)&(a.phase.between(.47,.53))]
g=a.groupby(['row_id','kind']);R=[];dep=g.D.median()
for (i,kd),q in g:
    f=.6;w=1/((f*q.err)**2+.0007**2);m=(w*q.lean).sum()/w.sum();c=((w*(q.lean-m)**2).sum()+3)/(len(q)-1+3);e=(c/w.sum())**.5          # the formal errors run 1.7 times too large (misfit counted as noise): the sectors' own scatter decides, shrunk to it when few
    D1=dep.get((i,0),np.nan);D2=dep.get((i,1),.003);kk,bb,h=size(D1,D2,q.tau.iloc[0],q.curve.iloc[0]) if kd==0 and D1==D1 else (np.nan,)*3
    R.append((i,kd,q.P.iloc[0],q.W.iloc[0],q.D.median(),len(q),m,e,*(lambda T1,al,un,T2q:(( -al*un*(h-T2q[1]/(1+T2q[1])),-al*un*h) if kd==0 else (AL(T2q[0])*un/(1+T2q[1]),0.)))(q.Teff.iloc[0],q.alpha.iloc[0],q.unit.iloc[0],companion(q.Teff.iloc[0],D2/D1 if D1==D1 else .5)),kk,bb,h,(w*q.slope).sum()/w.sum(),q.col.iloc[0],q.Teff.iloc[0]))
t=pd.DataFrame(R,columns='row_id kind P W D n lean err pred turn k b h slope col Teff'.split());t.round(6).to_csv(H+'turning-light-stars.csv',index=False,lineterminator='\n');rng=np.random.default_rng(1)
def scatter(q):
    """each star's own scatter about the prediction, beyond its error, from the middle two thirds of the stars"""
    r=np.abs(q.lean-q.pred).values;e=q.err.values;f=lambda s:np.percentile(r/np.hypot(e,s),68.3)-1;lo,hi=0.,.02
    if f(0)<0: return 0.
    for _ in range(40): m=(lo+hi)/2;lo,hi=(m,hi) if f(m)>0 else (lo,m)
    return lo
def est(q,s0,X):
    A=np.c_[tuple(q[x] for x in X)] if 'one' not in X else np.c_[tuple(q[x] if x!='one' else np.full(len(q),1e-4) for x in X)];w=1/np.hypot(q.err.values,s0);r=np.ones(len(q))
    for _ in range(6): b=np.linalg.lstsq(A*(w*r)[:,None],q.lean.values*w*r,rcond=None)[0];z=(q.lean.values-A@b)*w;r=1/np.sqrt(np.sqrt(1+(z/2.5)**2))          # far stars count less
    return b
def show(q,n,X=('pred','slope'),quiet=False):
    q=q[(q.err<.02)&(q.lean.abs()<.04)]
    if len(q)<12: return
    s0=scatter(q);b=est(q,s0,X);G=np.arange(len(q));B=np.array([est(q.iloc[rng.choice(G,len(G))],s0,X) for _ in range(300)]);mb=[(lambda w:((w*v.lean).sum()/w.sum(),(w*v.pred).sum()/w.sum()))(1/(v.err**2+s0**2)) for v in(q,)][0];m1=est(q,s0,('one',))[0];M=np.std([est(q.iloc[rng.choice(G,len(G))],s0,('one',))[0] for _ in range(200)])
    if not quiet: print(f'  {n}: {len(q)} stars, lean {m1:+.2f} +- {M:.2f} (predicted {1e4*mb[1]:+.2f}) x 1e-4; '+', '.join(f'{ {"pred":"measured / predicted","slope":"spots","turn":"turning","move":"moving","one":"offset (1e-4)"}[x]} {u:+.2f} +- {e:.2f}' for x,u,e in zip(X,b,B.std(0)))+f'; own scatter {1e4*s0:.0f}')
    return b,B.std(0),m1,M,1e4*mb[1]
if __name__=='__main__':
    print(len(t),'eclipses of',t.row_id.nunique(),'stars');p=t[t.kind==0];s=t[t.kind==1]
    show(p,"all primaries");show(s,'all second eclipses');show(t,'both')
    for lo,hi in((0,1),(1,1.6),(1.6,2.5),(2.5,4.5)): show(p[p.P.between(lo,hi)],f'primaries, P {lo}-{hi} d')
    for lo,hi in((-1,.35),(.35,.65),(.65,1.),(1.,3)): show(p[p.col.between(lo,hi)],f'primaries, BP-RP {lo}-{hi}')
    for n,q in(("the catalogue's rows",p[p.row_id.str.match('[ARCP]')]),('known pulsating eclipsers',p[p.row_id.str.startswith('K')]),('bright hot pairs',p[p.row_id.str.startswith('B')])): show(q,n)
    for lo,hi in((5000,6500),(6500,7500),(7500,9000),(9000,20000)): show(p[p.Teff.between(lo,hi)],f'primaries, {lo}-{hi} K')
    for lo,hi in((0,.3),(.3,.6),(.6,1.1)): show(p[p.h.between(lo,hi)],f'primaries, h {lo}-{hi}')
    p['move']=p.pred-p.turn;show(p,'all primaries, turning and moving fitted apart',('turn','move','slope'));show(p[p.h>.6],'primaries, small companions, turning and moving fitted apart',('turn','move','slope'));show(p,'all primaries, with a constant offset',('pred','slope','one'));show(p[p.h>.6],'primaries, small companions, with a constant offset',('pred','slope','one'))
    q=p[(p.err<.02)&(p.lean.abs()<.04)];s0=scatter(q);sh=[]
    for _ in range(300): v=q.copy();v['lean']=v.lean.values*rng.choice([-1,1],len(v));sh.append(est(v,s0,('pred','slope'))[0])
    print('  signs of the leans drawn at random 300 times: measured / predicted %+.2f +- %.2f, farthest %.2f'%(np.mean(sh),np.std(sh),np.abs(sh).max()));Z=[]
    for lo,hi in((-5,.5),(.5,2),(2,3.5),(3.5,5),(5,7),(7,9),(9,30)):
        o=show(p[(-1e4*p.pred).between(lo,hi)],'',quiet=True)
        if o: Z.append((o[4],o[2],o[3]));print('  predicted %.1f to %.1f: predicted %+.2f, seen %+.2f +- %.2f'%(-lo,-hi,o[4],o[2],o[3]))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;Z=np.array(Z);fig,ax=plt.subplots(figsize=(5.2,4));ax.errorbar(-Z[:,0],-Z[:,1],Z[:,2],fmt='o',color='#c0392b');l=np.array([min(0,-Z[:,0].max()),-Z[:,0].min()*1.1]);ax.plot(l,l,'k--',lw=.9);ax.axhline(0,color='#999999',lw=.6);ax.set(xlabel='predicted: hidden half brighter by beaming (parts in 10,000)',ylabel='seen (parts in 10,000)',title='Lean of close pairs against what beaming asks');plt.tight_layout();plt.savefig(H+'turning-light.png',dpi=110,metadata={'Software':None})
    print('\nfirmest single stars');t['z']=t.lean/t.err;print(t[(t.err<.0012)].sort_values('err').head(40).round(5).to_string(index=False))
