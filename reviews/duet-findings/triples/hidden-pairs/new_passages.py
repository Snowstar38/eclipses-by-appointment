"""R9288 (TIC 158671500) and R5646 (TIC 139570309): three stars under gravity against every eclipse and passage in TESS's full-frame cubes, sectors 7 to 111 (gravity, discs and depth factors from weigh.py).
Star A is the lone third star, B and C are the pair (B in front at the pair's main eclipse).  new-passages-light.npz: BTJD, light, error, windows; new-passages.json: solutions with the pair passing in front and behind.
Gaia DR4 enters as loose priors: wide period, eccentricity, side of periastron, size of the wobble (and K1 for R5646).
python3 reviews/duet-findings/triples/hidden-pairs/new_passages.py say           masses, sizes, chi2 of both sides, errors, dates to 2028 (1 min)
python3 reviews/duet-findings/triples/hidden-pairs/new_passages.py figure        new-passages.png
python3 reviews/duet-findings/triples/hidden-pairs/new_passages.py polish KEY SEC   random steps from a stored solution (4 processes), KEY as in the json"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import weigh as V;from weigh import *;from concurrent.futures import ProcessPoolExecutor
Z9=dict(np.load(H+'new-passages-light.npz')) if os.path.exists(H+'new-passages-light.npz') else {}
def paths(q):
    """K1 of star A, km/s, and the wobble of the light's middle, au"""
    a=(sum(q[:3])*(q[8]/365.25)**2)**(1/3);f=(q[1]+q[2])/sum(q[:3]);return a*f*149597870.7*2*np.pi/(q[8]*86400*np.sqrt(1-q[10]**2-q[11]**2)),a*(f-q[6]*(1+q[7]))
def p9288(q): return np.array([(q[8]-248.977)/1.2,(q[10]-.26)/.12,(q[11]-.21)/.12,(q[4]-r1(q[1]))/.08,(q[5]-r1(q[2]))/.08,(paths(q)[1]-.597)/.05,np.log(q[7]/(q[2]/q[1])**4.5)/.4,np.log(q[7]/(q[5]/q[4])**2/(q[2]/q[1])**2.5)/.2,(q[0]-1.5)/.4])
def p5646(q): K,a=paths(q);return np.array([(q[8]-353.858)/1.2,(q[10]-.005)/.06,(q[11]-.23)/.05,(q[4]-1.2*r1(q[1]))/.35,(q[5]-1.2*r1(q[2]))/.35,(K-29.714)/1.,(a-.637)/.04,np.log(q[7]/(q[2]/q[1])**4)/.6,(q[0]-2.6)/.8])
G1=([.7,.3,.4,.8,.3,.4,.004,.15,242,4084,-.1,-.3,-.06,8.52,-.1,-.3,-.3,-.12,-7],[3.,2.2,2.2,7,2.6,2.6,.45,8.,256,4087,.6,.6,.06,8.64,.1,.3,.3,.12,7],[.05,.03,.03,.05,.03,.03,.004,.05,.2,.03,.03,.03,.002,.0008,.001,.005,.01,.01,.1])
G2=([.8,.7,.7,3.,.7,.7,.01,.2,346,4338,-.3,-.3,-.10,11.9,-.05,-.4,-.4,-.2,-7],[5.,3.2,3.2,20,4,4,.45,4.,362,4346,.3,.5,.10,12.4,.05,.2,.4,.2,7],[.05,.03,.03,.1,.03,.03,.004,.05,.2,.05,.03,.03,.002,.002,.001,.005,.01,.01,.1])
KEY={'R9288 in front':('R9288',4079.12,False,p9288,G1),'R9288 behind':('R9288',4079.12,True,p9288,G1),'R5646 in front':('R5646',4333.1,False,p5646,G2),'R5646 behind':('R5646',4333.1,True,p5646,G2)}
def make(k):
    n,TE,be,p,b=KEY[k];S=Star({x:Z9[f'{n}_{x}'] for x in'tyegox'},[(a,int(s)) for a,s in zip(Z9[n+'_kind'],Z9[n+'_sector'])],TE,.1,be,p,*b,.08);S.kind=Z9[n+'_kind'];return S
def polish(a):
    k,q,sd,TL=a;g=np.random.default_rng(sd);S=make(k);t=time.time();q=S.fit(np.array(q),1.,'linear',12);c=S.cost(q,30)
    while time.time()-t<TL:
        x=S.fit(S.fit(S.clip(q+S.SC*g.normal(size=19)*g.choice([.5,1.5,4])),2.,'soft_l1',10),1.,'linear',12);v=S.cost(x,30)
        if v<c: c,q=v,x
    return c,list(q)
def say(k):
    q=np.array(Q[k][0]);S=make(k);r=S.res(q);n=len(S.T);E=errors(S,q);K,a=paths(q);p=el(q,S.behind);o=[f'{k}: chi2 {(r[:n]**2).sum():.0f} for {n} points, {(r[n:]**2).sum():.1f} from the depth factors and priors']
    o.append('   '+', '.join(f'{x} {v:.4g} +- {e:.2g}' for x,v,e in zip(NAMES,q,E)));o.append(f'   K1 {K:.1f} km/s, wobble {a:.3f} au')
    c1,c2,O=q[12],q[17],q[18];d=np.degrees(np.arccos(c1*c2+np.sqrt((1-c1*c1)*(1-c2*c2))*np.cos(O)));o.append(f'   the pair leans {min(d,180-d):.1f} deg from the wide orbit, turning '+('with' if d<90 else 'against')+' it')
    for x in passages(S,q,4390,5300): o.append(f'   {day(x[0])} to {day(x[1])}, deepest {day(x[2])}, {x[3]:.1f}%, {x[4]}')
    return '\n'.join(o)
Q=json.load(open(H+'new-passages.json')) if os.path.exists(H+'new-passages.json') else {}
if __name__=='__main__':
    c=sys.argv[1]
    if c=='say':
        with ProcessPoolExecutor(4) as p: print('\n'.join(p.map(say,Q)))
    if c=='polish':
        k,TL=sys.argv[2],float(sys.argv[3])
        with ProcessPoolExecutor(4) as p: R=sorted(p.map(polish,[(k,Q[k][i%len(Q[k])],i,TL) for i in range(4)]),key=lambda z:z[0])
        print([round(r[0],1) for r in R]);Q[k]=[r[1] for r in R[:3]];json.dump(Q,open(H+'new-passages.json','w'))
    if c=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        fig,ax=plt.subplots(2,2,figsize=(12,6.6),gridspec_kw=dict(width_ratios=[2.2,1]))
        W=[(n,i) for n in('R9288','R5646') for i in np.flatnonzero(Z9[n+'_kind']=='pass')]
        fig.clf();ax=fig.subplots(len(W),1)
        for a,(n,i) in zip(ax,W):
            k=max((k for k in Q if k.startswith(n)),key=lambda k:-make(k).cost(np.array(Q[k][0]),30));S=make(k);q=np.array(Q[k][0]);m,_=S.scaled(q);b=base(m,S.x,S.Y,S.W,S.gr,S.od,True);j=slice(S.gr[i],S.gr[i+1]);a.plot(S.T[j],100*S.Y[j]/b[j],'.',ms=4,color='#8aa0b8');u=np.linspace(S.T[j].min(),S.T[j].max(),1500);a.plot(u,100*S.light(q,u),color='#c2410c',lw=1.3);a.set_ylabel('light, %');a.set_title(f"{n}: {day(S.T[j].min())[:10]}, TESS sector {S.SECT[i]}",loc='left',fontsize=10);a.spines[['top','right']].set_visible(False)
        ax[-1].set_xlabel('BTJD, days');fig.tight_layout();fig.savefig(H+'new-passages.png',dpi=110)
