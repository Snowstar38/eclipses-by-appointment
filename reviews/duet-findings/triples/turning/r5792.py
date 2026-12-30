"""R5792 (TIC 307487369): three stars under gravity through its 44 TESS eclipses of 2018-2026, which fell all at once in 2022; the third star's close passage, the next one, and the eclipses from 1880 to 2100.
A is the faint third star, B and C the pair (gravity, discs and depth factors from ../hidden-pairs/weigh.py).  Priors: Gaia DR4's wide orbit (period, passage, eccentricity, direction, tilt with its error doubled, wobble), a pair of two 1.8 +- 0.3 Msun stars from the light, a third star that gives under 2% of it.
r5792-light.npz: eclipse windows from the full-frame cubes; r5792.json: the best fit at each wide period held.
python3 reviews/duet-findings/triples/turning/r5792.py say          -> r5792-output.txt, r5792.png (1 min)
python3 reviews/duet-findings/triples/turning/r5792.py profile SEC  each wide period refitted for SEC seconds (4 processes)"""
import sys,os;os.environ['OMP_NUM_THREADS']='1';H9=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H9+'../hidden-pairs')
from weigh import *;from concurrent.futures import ProcessPoolExecutor
NAME='r5792';P0,E0,TE=22.476053,3019.49904,3019.499
def tp(q):
    e=np.hypot(q[10],q[11]);w=np.arctan2(q[11],q[10]);E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan((np.pi/2-w)/2));return q[9]-(E-e*np.sin(E))/2/np.pi*q[8]
def a0(q): return (sum(q[:3])*(q[8]/365.25)**2)**(1/3)*((q[1]+q[2])/sum(q[:3])-q[6]*(1+q[7]))
def pr(q):
    e=np.hypot(q[10],q[11]);w=np.arctan2(q[11],q[10]);w0=np.radians(35 if q[10]*np.cos(np.radians(35))+q[11]*np.sin(np.radians(35))>0 else 215);t=tp(q);k=np.round((t-664.8)/q[8]);t0=t-k*q[8]
    p=[(q[8]-2208)/336,(t0-664.8)/25,(e-.668)/.08,((w-w0+np.pi)%(2*np.pi)-np.pi)/np.radians(9.5),(abs(q[12])-.384)/.08,(abs(a0(q))-.687)/.1]
    return np.array(p+[(q[1]-1.8)/.3,(q[2]-1.8)/.3,(q[4]-1.9)/.6,(q[5]-1.9)/.6,(q[0]-.7)/.6,(1-q[6]*(1+q[7])-.005)/.008])
BL=([.05,1.,1.,.1,1.,1.,.2,.2,1500,2500,-.9,-.9,-.75,22.40,-.02,.1,-.6,-.12,-7],[2.5,3.,3.,3.,5.,5.,.85,3.,3600,3400,.9,.9,.75,22.55,.02,.6,.6,.12,7],[.05,.05,.05,.05,.03,.03,.01,.02,10,5,.02,.02,.02,.001,.0005,.005,.01,.002,.1])
def make9(sf=.05):
    Z=np.load(H9+NAME+'-light.npz');S=Star({x:Z[x] for x in'tyegox'},[(a,int(s)) for a,s in zip(Z['kind'],Z['sector'])],TE,.15,False,pr,*BL,sf);S.kind=Z['kind'];return S
def prof(a):
    P,Q0,sd,TL=a;g=np.random.default_rng(sd);S=make9();o=S.prior;S.prior=lambda q:np.r_[o(q),(q[8]-P)/3.];t=time.time();B=(1e99,None);n=0
    while time.time()-t<TL or n<1:
        q=np.array(Q0[(sd+n)%len(Q0)]) if n<3 or B[1] is None else B[1].copy();pe=tp(q);q=q+(S.SC*g.normal(size=19)*(1. if n<3 else 2) if n else 0);q[8]=P;k=np.round((pe-tp(q))/P);q[9]+=pe-tp(q);q=S.clip(q)
        x=S.fit(S.fit(q,3.,'soft_l1',15),1.,'soft_l1',15);v=S.cost(x,30);n+=1
        if v<B[0]: B=(v,x)
    return P,B[0],list(B[1]),n
def tilt(q): c=q[12]*q[17]+np.sqrt((1-q[12]**2)*(1-q[17]**2))*np.cos(q[18]);return np.degrees(np.arccos(c))
def run(q):
    """time, depths of the main and the second eclipse (%), one of each every 180 days, 1880-2100"""
    q=np.array(q);p=el(q,False);a,b=-49200.,31000.;R,U,g0=M.path(p,TE,a,b,.15);o=[]
    X=np.arange(a+200,b-200,180.);RA,RB,RC=q[3:6];fB=q[6];fC=fB*q[7]
    for x in X:
        t=np.arange(x-.5*q[13]-1,x+.5*q[13]+1,.05);r=np.array([M.at(R,U,g0,.15,u) for u in t]);s=r[:,1]-r[:,2];d=np.hypot(s[:,0],s[:,1]);v=[0.,0.]
        for side in(0,1):                         # B in front: the main eclipse, C's light goes
            k=(s[:,2]>0) if side==0 else (s[:,2]<0);i=np.flatnonzero(k)[d[k].argmin()];u=np.arange(t[i]-.06,t[i]+.06,.004);z=np.array([M.at(R,U,g0,.15,w) for w in u]);e=np.hypot(z[:,1,0]-z[:,2,0],z[:,1,1]-z[:,2,1]).min();v[side]=100*(fC*M.hid(e,RC,RB,.4) if side==0 else fB*M.hid(e,RB,RC,.4))
        o.append(v)
    return X,np.array(o)
year=lambda t:2014.94+np.asarray(t)/365.25
if __name__=='__main__':
    Q=json.load(open(H9+'r5792.json'))
    if sys.argv[1]=='profile':
        A=[q for c,q in Q[:3]]
        with ProcessPoolExecutor(4) as p: R=list(p.map(prof,[(P,A,i,float(sys.argv[2])) for i,P in enumerate(sorted(round(q[8]/50)*50. for c,q in Q))]))
        B={round(q[8]/50):(c,q) for c,q in Q}
        for P,c,q,n in R:
            if c<B[round(P/50)][0]: B[round(P/50)]=(c,q)
        Q=sorted([[float(c),list(map(float,q))] for c,q in B.values()]);json.dump(Q,open(H9+'r5792.json','w'))
    S=make9();n=len(S.T);L=[f'{n} points in {len(S.o)} eclipses']
    with ProcessPoolExecutor(4) as p: W=list(p.map(run,[q for c,q in Q]))
    for (c,q),(X,d) in zip(Q,W):
        q=np.array(q);r=S.res(q);g=lambda y:d[abs(year(X)-y).argmin()];L.append(f'wide period {q[8]:.0f} d: chi2 {(r[:n]**2).sum():.0f} + priors {(r[n:]**2).sum():.0f}; third star {q[0]:.2f} Msun, e {np.hypot(q[10],q[11]):.2f}, orbits {tilt(q):.0f} deg apart; closest {day(tp(q))[:10]}, then {day(tp(q)+q[8])[:10]}; wobble {abs(a0(q)):.2f} au')
        L.append('   depths, main / second, %: '+', '.join(f'{y} {g(y)[0]:.0f}/{g(y)[1]:.1f}' for y in(1900,1920,1930,1940,1950,1960,1980,2000,2010,2020,2024,2027,2029.5,2035,2050,2080)))
    open(H9+'r5792-output.txt','w').write('\n'.join(L)+'\n');print('\n'.join(L))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,2,figsize=(12,4.2))
    for a,(lo,hi) in zip(ax,((1880,2100),(2017,2036))):
        for (c,q),(X,d) in list(zip(Q,W))[:5]: a.plot(year(X),d[:,0],color='#2563a8',lw=1,alpha=.6);a.plot(year(X),d[:,1],color='#c2410c',lw=1,alpha=.6)
        a.set_xlim(lo,hi);a.set_ylim(-1,50);a.set_ylabel('eclipse depth, %');a.spines[['top','right']].set_visible(False)
    m=np.array([(year(S.T[i:j].mean()),100*(1-S.Y[i:j].min()),k=='main') for i,j,k in zip(S.gr[:-1],S.gr[1:],S.kind)]);ax[1].plot(m[m[:,2]==1,0],m[m[:,2]==1,1],'o',ms=4,color='#2563a8',label='main eclipse, TESS');ax[1].plot(m[m[:,2]==0,0],m[m[:,2]==0,1],'o',ms=4,color='#c2410c',label='second eclipse, TESS');ax[1].legend(frameon=False,fontsize=9)
    ax[0].axvspan(1885,1954,color='#999',alpha=.15,lw=0);ax[0].text(1887,46,'Harvard plates',fontsize=9);ax[0].set_title('R5792: five fits, 1880 to 2100',loc='left',fontsize=10);ax[1].set_title('Now, and the next step',loc='left',fontsize=10);fig.tight_layout();fig.savefig(H9+'r5792.png',dpi=110)
