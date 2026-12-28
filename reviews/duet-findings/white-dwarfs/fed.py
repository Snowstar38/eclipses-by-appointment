"""How old are the white dwarfs' neighbours, and how much gas were they given?  Stars born long ago move faster up and down through the Milky Way's disc (W).
1 the spread of W by the partner's weight, against stars of stretched orbits of the same weight, height, distance and direction; 2 the same for each kind of partner, told apart by weight, by the weight of the visible star; 3 the most that a star of that weight and metals can reach within its own life; 4 a population in which the giant's neighbour keeps a share of the lost gas.
Age and W: Sharma et al. 2021 (21.1 km/s at 10 Gyr, power 0.441, metals, height), set to the ordinary stars here.  Lives: old-stars/tracks.py (run it first).  Spreads are widths of a Student curve of 6 degrees, scaled so that a bell curve returns its sigma.
python3 reviews/duet-findings/white-dwarfs/fed.py > reviews/duet-findings/white-dwarfs/fed-output.txt   (80 s; needs motions.csv.gz; writes fed.png)"""
import os,sys,warnings;warnings.filterwarnings('ignore');os.environ.setdefault('OMP_NUM_THREADS','1');import numpy as np,pandas as pd
from scipy.optimize import minimize,minimize_scalar;from scipy.stats import norm,gaussian_kde,t as st;from scipy.spatial import cKDTree;from scipy.interpolate import RegularGridInterpolator as RI
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../old-stars');sys.path.insert(0,H);import tracks
from ridges import rappaport as rap
mo=pd.read_csv(H+'motions.csv.gz');rd=lambda n:pd.read_csv(H+n).merge(mo,on='source_id');R,S,D=rd('round-orbits.csv.gz'),rd('stretched-orbits.csv.gz'),rd('barium-orbits.csv.gz')
for q in(R,S,D): q['x_']=q.m2_dark-rap(q.period);q['h']=abs(q.z);q['r']=np.sqrt(q.x**2+q.y**2+(q.z-.021)**2)
def raw(w,p=None): w=np.asarray(w);p=1 if p is None else p;return np.exp(minimize_scalar(lambda l:-(p*np.log(st.pdf(w/np.exp(l),6)/np.exp(l))).sum(),bounds=(-3,6),method='bounded').x)
GS=raw(norm.ppf(np.linspace(.0005,.9995,1000)));sp=lambda w:raw(w)/GS
def err(w,n=40): r=np.random.default_rng(1);w=np.asarray(w);return np.std([sp(r.choice(w,len(w))) for _ in range(n)])
# lives
O=np.load(tracks.F)['O'];lg=np.log10(tracks.MG)[None,:,None]-2*O[0]+4.438;nz,nm=lg.shape[:2];t4=np.full((nz,nm),13800.);tr=t4.copy()
for i in range(nz):
    for j in range(nm):
        g=lg[i,j];f=np.isfinite(g);b=np.flatnonzero(f&(g<4));tr[i,j]=tracks.AG[np.flatnonzero(f)[-1]];t4[i,j]=tracks.AG[b[0]] if len(b) else 13800
def life(t):
    F=RI((np.log10(tracks.ZG),np.log10(tracks.MG)),np.log10(t),bounds_error=False,fill_value=None);return lambda fe,m:10**F(np.c_[np.clip(np.log10(.014)+fe+.21*np.clip(-fe/.8,0,1),-4,np.log10(.022)),np.log10(np.minimum(m,1.6))])/1e3*np.minimum(1.6/m,1)**2.8
dwarf,giant=life(t4),life(tr);sw=lambda t,fe,h:21.1*((t+.1)/10.1)**.441*(1-.52*fe)*(1+.2*h)
B=[.8,.9,1.,1.05,1.1,1.15,1.2,1.25,1.3];OLD=12.5
def kinds(a):
    lo,hi,seed=a;r=R[R.period.between(400,1000)&R.m1.between(lo,hi)&R.x_.between(-.13,.3)];s=S[S.period.between(320,1250)&S.m1.between(lo,hi)&S.x_.between(-.13,.3)]
    if seed: r=r.sample(frac=1,replace=True,random_state=seed)
    g=np.linspace(-.13,.3,300);b=gaussian_kde(s.x_,.15)(g);b=np.interp(r.x_,g,b/np.trapezoid(b,g));N=lambda c,w:norm.pdf(r.x_,c,w)/(norm.cdf(.3,c,w)-norm.cdf(-.13,c,w))
    def L(p): w=np.exp([p[4],p[5],0]);w/=w.sum();return 1e9 if not(-.04<p[0]<.03 and .01<p[1]<.045 and .08<p[2]<.2 and .02<p[3]<.11) else -np.log(w[0]*N(p[0],p[1])+w[1]*N(p[2],p[3])+w[2]*b).sum()
    p=min((minimize(L,x0,method='Nelder-Mead',options=dict(maxiter=2500)) for x0 in([-.005,.025,.13,.06,0,0],[-.01,.02,.11,.07,-1,1])[:1 if seed else 2]),key=lambda z:z.fun).x;w=np.exp([p[4],p[5],0]);w/=w.sum();P=np.array([w[0]*N(p[0],p[1]),w[1]*N(p[2],p[3]),w[2]*b]);P/=P.sum(0);W=r.W.values
    z=np.exp(minimize(lambda l:-np.log(sum(P[i]*st.pdf(W/np.exp(l[i]),6)/np.exp(l[i]) for i in range(3))).sum(),np.log([28,24,16.]),method='Nelder-Mead').x)/GS
    return [len(r),len(s),*w,*z,sp(s.W)]
def world(a):
    kept,q,c=a;g=np.random.default_rng(5);n=1200000;md=.85*(1-g.uniform(size=n)*(1-(2.2/.85)**-1.3))**(-1/1.3);mi=md*g.uniform(.3,1,n);fe=g.normal(-.45,.25,n).clip(-1.3,.3);T=g.uniform(0,OLD,n);td=giant(fe,md);k=(T>td)&(md<q*mi);md,mi,fe,T,td=[v[k] for v in(md,mi,fe,T,td)]
    mf=mi+kept*(md-.44);l1=dwarf(fe,mf);k=(td*l1/dwarf(fe,mi)*mi/mf+T-td<l1)&(mf>.8)&(mf<1.3);mf,T,fe=mf[k],T[k],fe[k];h=np.histogram(mf,B)[0]/np.diff(B)/1e4;s=[];ag=[]
    for i in range(8):
        j=np.flatnonzero((mf>=B[i])&(mf<B[i+1]))[:15000];s.append(sp(g.normal(size=len(j))*sw(T[j],fe[j],.33)*c[i]) if len(j)>150 else np.nan);ag.append(np.median(T[j]) if len(j)>150 else np.nan)
    return s,h,ag
if __name__=='__main__':
    X=ProcessPoolExecutor(4);F=lambda z:np.c_[z.m1/.04,z.h/.06,np.log(z.r)/.25,z.x/.15,z.y/.15];s0=S[S.m2_dark.between(.15,1.2)];T=cKDTree(F(s0));E=[.2,.28,.34,.38,.41,.44,.47,.5,.53,.56,.59,.62,.66,.72,.82,1.];fig=[]
    print('1  spread of W in km/s by the partner\'s weight, e < 0.1; in brackets stars of stretched orbits of the same weight, height, distance and direction')
    for lo,hi in((20,380),(380,1150),(1150,3000)):
        r=R[R.period.between(lo,hi)];o=[]
        for a,b in zip(E[:-1],E[1:]):
            z=r[r.m2_dark.between(a,b)];o.append((a,b,len(z),sp(z.W),err(z.W),sp(s0.W.values[T.query(F(z),k=5)[1].ravel()]))) if len(z)>60 else 0
        fig+=[o] if lo==380 else [];print(f'   {lo}-{hi} d: '+'  '.join(f'{a}-{b} {n} {s:.1f}+-{e:.1f} ({m:.1f})' for a,b,n,s,e,m in o))
    z=R[R.period.between(400,1000)&(abs(R.x_)<.03)&(abs(np.degrees(np.arcsin((R.z-.021)/R.r)))<20)];print(f'   lighter kind within 20 deg of the plane, where W is proper motion alone: {len(z)} {sp(z.W):.1f}+-{err(z.W):.1f} ({sp(s0.W.values[T.query(F(z),k=5)[1].ravel()]):.1f})')
    # 2-3
    n=10;J=[(a,b,k) for a,b in zip(B[:-1],B[1:]) for k in range(n+1)];K=np.array(list(X.map(kinds,J,chunksize=4))).reshape(8,n+1,-1);k0,ke=K[:,0],np.std(K[:,1:],1);g=np.random.default_rng(0);c=[];top=[]
    Y=D[(D.eccentricity<.1)&D.period.between(400,1000)&(abs(D.x_)<.04)&D.feh.between(-1.3,.3)];V=D[(D.eccentricity>.3)&D.feh.between(-1.3,.3)]
    for i in range(8):
        a,b=B[i],B[i+1];s=S[S.m1.between(a,b)];m,h=[g.choice(s[v],100000) for v in('m1','h')];fe=g.choice(V.feh[V.m1.between(a-.03,b+.03)],100000);c.append(k0[i,8]/sp((g.normal(size=100000)*sw(g.uniform(0,1,100000)*np.minimum(dwarf(fe,m),OLD),fe,h))[:20000]));m,fe,h=[g.choice(v,20000) for v in(Y.m1[Y.m1.between(a-.03,b+.03)],Y.feh[Y.m1.between(a-.03,b+.03)],R.h[R.m1.between(a,b)])];top.append(sp(g.normal(size=20000)*sw(np.minimum(dwarf(fe,m),OLD),fe,h))*c[-1])
    print('2-3  400-1,000 d, by the visible star\'s weight: shares of lighter and heavier kind; spread of W beside the lighter, the heavier, on stretched orbits; the most its own life allows (metals of the lighter kind\'s neighbours), and the factor that sets the age relation to the ordinary stars')
    for i in range(8): print(f'   {B[i]}-{B[i+1]}: n {k0[i,0]:.0f}  {k0[i,2]:.2f} {k0[i,3]:.2f} | {k0[i,5]:.1f}+-{ke[i,5]:.1f}  {k0[i,6]:.1f}+-{ke[i,6]:.1f}  {k0[i,8]:.1f} | {top[i]:.1f}  ({c[i]:.2f})')
    for nme,q,col in(('lighter kind, DESI metals, weight from tracks',Y,'m1_tracks'),('stretched, same',V,'m1_tracks')):
        for a,b in((.8,1.),(1.,1.1),(1.1,1.45)): z=q[q[col].between(a,b)];w=z.W/(sw(np.minimum(dwarf(z.feh.values,z[col].values),OLD),z.feh.values,z.h.values)*np.interp(z[col],np.convolve(B,[.5,.5],'valid'),c));print(f'   {nme}, {a}-{b}: {len(z)} stars, W over that limit {sp(w):.2f}+-{err(w):.2f}')
    # 4
    ks=[0,.15,.3,.45,.6,.75,.9];qs=[1.2,1.35,1.5,1.8,2.5,9];Z=list(X.map(world,[(k,q,c) for k in ks for q in qs]));use=np.arange(8)>=2;ord_=[];r=np.random.default_rng(1);m=.7*(1-r.uniform(size=2000000)*(1-(1.5/.7)**-1.3))**(-1/1.3);fe=r.choice(V.feh,2000000);o=np.histogram(m[r.uniform(0,OLD,2000000)<dwarf(fe,m)],B)[0]/np.diff(B)
    share=k0[:,2]*k0[:,0]/k0[:,1];se=share*np.hypot(ke[:,2]/k0[:,2],.15)
    print('4  a giant of up to 2.2 Msun loses all but 0.44 Msun; the neighbour keeps a share; chi2 of the spreads (1.0-1.3 Msun, 6 bins) + of the lighter kind\'s number against ordinary stars (8 bins, free scale); rows: share kept, columns: largest giant-to-neighbour weight ratio that ends on the line',qs)
    best=(1e9,)
    for i,k in enumerate(ks):
        o_=[]
        for j,qm in enumerate(qs):
            s,h,ag=Z[i*len(qs)+j];s=np.array(s);cs=np.where(np.isfinite(s),((s-k0[:,5])/ke[:,5])**2,30)[use].sum();y=h/o;f=(y*share/se**2).sum()/(y*y/se**2).sum();cn=((f*y-share)**2/se**2).sum();o_.append(f'{cs:.0f}+{cn:.0f}');best=min(best,(cs+cn,k,qm,s.round(1).tolist(),(f*y).round(2).tolist(),np.round(ag,1).tolist()),key=lambda v:v[0])
        print(f'   {k:.2f}  '+'  '.join(f'{v:>9s}' for v in o_))
    print('   best',best);print('   seen',k0[:,5].round(1).tolist(),share.round(2).tolist())
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt;plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#898781','text.color':'#0b0b0b','axes.labelcolor':'#52514e','xtick.color':'#52514e','ytick.color':'#52514e'})
    f,ax=plt.subplots(1,2,figsize=(12.5,5.2));f0=np.array(fig[0]);x=f0[:,:2].mean(1);a=ax[0];a.errorbar(x,f0[:,3],f0[:,4],fmt='o-',color='#2a78d6',lw=2,ms=7,capsize=0);a.plot(x,f0[:,5],'-',color='#898781',lw=2);a.text(.7,28,'beside a dark partner\non a round orbit',color='#0b0b0b');a.text(.6,17.6,'ordinary stars, like for like',color='#52514e');a.annotate('stripped white dwarfs',(.455,34),(.455,35.4),ha='center');a.set_ylim(10,37);a.set_xlabel('Weight of the unseen partner (Suns)');a.set_ylabel('Spread of up-and-down speed (km/s)');a.set_title('Orbits of 380 to 1,150 days',loc='left',fontsize=12)
    a=ax[1];x=np.convolve(B,[.5,.5],'valid');a.errorbar(x,k0[:,5],ke[:,5],fmt='o',color='#2a78d6',ms=8);a.plot(x,k0[:,8],'-',color='#898781',lw=2);a.plot(x,top,'--',color='#898781',lw=2);b=np.array(best[3]);a.plot(x,b,'-',color='#eb6834',lw=2);a.text(1.0,19.4,'the most the star\'s own life allows',color='#52514e');a.text(.84,16.5,'ordinary stars',color='#52514e');a.annotate('model: keeps 45% of\nthe gas the giant lost',(1.1,b[3:5].mean()),(1.13,46),arrowprops=dict(arrowstyle='-',color='#898781'));a.text(.98,54,'beside the stripped white dwarfs');a.set_ylim(10,64);a.set_xlabel('Weight of the visible star (Suns)');a.set_title('Neighbours of the stripped kind',loc='left',fontsize=12);plt.tight_layout();plt.savefig(H+'fed.png',dpi=110)
