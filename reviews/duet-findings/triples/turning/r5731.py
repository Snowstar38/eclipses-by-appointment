"""R5731 (TIC 344164828): three stars under gravity through its 11 TESS eclipses of 2021-2025, whose main one fades while the second holds; when its season opened and when it ends.  Machinery from r5792.py.
Priors: Gaia DR4's wide orbit (period, passage, eccentricity, direction, tilt, wobble), a pair of Sun-like stars from the light.  r5731-light.npz, r5731.json: the light and the fits.
python3 reviews/duet-findings/triples/turning/r5731.py   -> r5731-output.txt, r5731.png (1 min)"""
from r5792 import *;import r5792 as K
K.NAME,K.P0,K.E0,K.TE='r5731',17.2074556,3569.05206,3569.052
W0=35.
def pr(q):
    e=np.hypot(q[10],q[11]);w=np.arctan2(q[11],q[10]);w0=np.radians(W0 if q[10]*np.cos(np.radians(W0))+q[11]*np.sin(np.radians(W0))>0 else W0+180);t=K.tp(q);k=np.round((t-588.245)/q[8]);t0=t-k*q[8]
    return np.array([(q[8]-884.137)/6,(t0-588.245)/20,(e-.2624)/.025,((w-w0+np.pi)%(2*np.pi)-np.pi)/np.radians(8),(abs(q[12])-.007)/.02,(abs(K.a0(q))-.453)/.03,(q[1]-1.05)/.2,(q[2]-1.05)/.2,(q[4]-1.1)/.3,(q[5]-1.1)/.3,np.log(q[7]/(q[2]/q[1])**4)/.4,(q[0]-.7)/.5])
BL=([.05,.5,.5,.1,.5,.5,.05,.2,840,2900,-.6,-.6,-.1,17.12,-.02,-.1,-.6,-.12,-7],[2.5,2.,2.,3.,3.,3.,.85,3.,930,4400,.6,.6,.1,17.30,.02,.3,.6,.12,7],[.05,.05,.05,.05,.03,.03,.01,.02,1,5,.02,.02,.005,.001,.0005,.005,.01,.002,.1])
K.pr,K.BL=pr,BL
if __name__=='__main__':
    Q=json.load(open(H9+'r5731.json'));S=K.make9();n=len(S.T);L=[f'{n} points in {len(S.o)} eclipses']
    with ProcessPoolExecutor(4) as p: W=list(p.map(K.run,[q for c,q in Q]))
    for (c,q),(X,d) in zip(Q,W):
        q=np.array(q);r=S.res(q);g=lambda y:d[abs(year(X)-y).argmin()];y=year(X)
        L.append(f'chi2 {(r[:n]**2).sum():.0f} + priors {(r[n:]**2).sum():.0f}; third star {q[0]:.2f} Msun, pair {q[1]:.2f} {q[2]:.2f}, sizes {q[4]:.2f} {q[5]:.2f}, wide period {q[8]:.1f} d, e {np.hypot(q[10],q[11]):.2f}, orbits {K.tilt(q):.1f} deg apart, wobble {abs(K.a0(q)):.2f} au')
        L.append('   depths, main / second, %: '+', '.join(f'{v} {g(v)[0]:.1f}/{g(v)[1]:.1f}' for v in(1900,1920,1940,1960,1980,1990,2000,2005,2010,2015,2018,2020,2022,2025,2027,2028,2030,2035,2040,2050,2070,2090)))
        for j,w in enumerate(('main','second')):
            k=(d[:,j]>.3).astype(int);e=np.flatnonzero(np.diff(np.r_[0,k,0]));L.append(f'   {w} eclipse seasons: '+', '.join(f'{y[a]:.0f}-{y[b-1]:.0f}' for a,b in zip(e[::2],e[1::2])))
    open(H9+'r5731-output.txt','w').write('\n'.join(L)+'\n');print('\n'.join(L))
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    fig,ax=plt.subplots(1,2,figsize=(12,4.2))
    for a,(lo,hi) in zip(ax,((1880,2100),(2012,2036))):
        for X,d in W: a.plot(year(X),d[:,0],color='#2563a8',lw=1,alpha=.7);a.plot(year(X),d[:,1],color='#c2410c',lw=1,alpha=.7)
        a.set_xlim(lo,hi);a.set_ylim(-1,45);a.set_ylabel('eclipse depth, %');a.spines[['top','right']].set_visible(False)
    for w,c in(('main','#2563a8'),('second','#c2410c')): k=np.flatnonzero(S.kind==w);ax[1].plot([year(S.T[S.gr[i]:S.gr[i+1]].mean()) for i in k],[100*(1-S.Y[S.gr[i]:S.gr[i+1]].min()) for i in k],'o',ms=4,color=c,label=w+' eclipse, TESS')
    ax[1].legend(frameon=False,fontsize=9);ax[0].set_title('R5731: the fits, 1880 to 2100',loc='left',fontsize=10);ax[1].set_title('Now',loc='left',fontsize=10);fig.tight_layout();fig.savefig(H9+'r5731.png',dpi=110)
