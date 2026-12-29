"""TIC 308384711 and TIC 100196036: three stars under gravity against all their TESS light, with the light-travel time across the outer orbit (gravity and discs from t259232393.py).
three-stars-light.npz: BTJD, light, error (QLP sectors to 98 in half hours; full-frame cubes of sectors 101, 104 and 105 for 100196036).  three-stars-solutions.json: the solutions, best first.
python3 reviews/duet-findings/triples/three_stars.py say    masses, leans, dates of every wide crossing, the last look at 308384711 in sector 111, the figure (2 min)
python3 reviews/duet-findings/triples/three_stars.py fit 308384711|100196036    polish the solutions from random steps (5 min, 4 processes)"""
import sys,os,json,time;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np;from scipy.optimize import least_squares;import t259232393 as M
from datetime import datetime,timedelta
RC=6.957e5/299792.458/86400;Z=np.load(H+'three-stars-light.npz');NAMES='mA mB mC RA RB RC fB fC/fB - P1 T1 e1cosw e1sinw cosi1 P2 phase2 e2cosw e2sinw cosi2 node2'.split()
def phot(q,g): f=g*q[6]*(1+q[7]);m=q[0]+q[1]+q[2];return m**(1/3)*(q[9]/365.25)**(2/3)*((q[1]+q[2])/m-f)      # the photocentre's orbit in au; g: the pair's share of G over its share of TESS's band
r1=lambda m:.97*m+.015
def p308(q): return np.array([(q[0]-2.1)/.3,(q[3]-5.6)/.5]+[max(0,.97*m-r)/.05+max(0,r-1.55*m)/.05 for m,r in((q[1],q[4]),(q[2],q[5]))]+[(q[9]-688.06)/1.2,(np.hypot(q[11],q[12])-.059)/.03,q[13]/.009,q[8]-.5,np.log(q[7]*(q[4]/q[5])**2)/.15,(phot(q,1.12)-.5707)/.012])
def p100(q): return np.array([(q[0]-1.12)/.07,(q[3]-1.35)/.1,(q[4]-r1(q[1]))/.03,(q[5]-r1(q[2]))/.03,(q[9]-343.5)/3,(np.hypot(q[11],q[12])-.235)/.04,q[13]/.0065,q[8]-.5,np.log(q[7]/(q[2]/q[1])**4)/.3,(q[1]+q[2]-1.18)/.12,(phot(q,.7)-.636)/.02])
C={'308384711':dict(prior=p308,TE=2512.,h=.1,band=1,LO=[1.5,.4,.4,4.5,.4,.4,.02,.6,0,684,2505,-.2,-.2,-.02,9.05,-.5,-.3,-.3,-.15,-7],HI=[3.2,1.7,1.7,7.5,2.2,2.2,.12,1.4,1,692,2519,.2,.2,.02,9.15,1,.3,.3,.15,7],SC=[.1,.05,.05,.1,.05,.05,.003,.02,1,.5,.3,.02,.02,.003,.002,.005,.02,.02,.01,.2]),
 '100196036':dict(prior=p100,TE=1655.7,h=.2,band=0,LO=[.85,.3,.3,.9,.25,.25,.005,.4,0,338,1645,-.4,-.4,-.03,20.8,-.6,-.6,-.6,-.08,-7],HI=[1.45,.9,.9,1.7,.9,.9,.15,1.6,1,348,1667,.4,.4,.03,22.8,1.1,.6,.6,.08,7],SC=[.04,.03,.03,.04,.03,.03,.004,.05,1,.3,.5,.03,.03,.002,.02,.01,.02,.02,.005,.2])}
def light(k,q,T,a=None,b=None):
    c=C[k];p=np.r_[q[:7],q[6],q[6],q[9:]];R,U,g0=M.path(p,c['TE'],(T.min() if a is None else a)-30,(T.max() if b is None else b)+30,c['h']);x=(T-g0)/c['h'];i=x.astype(int);z=(p[1]*R[:,1,2]+p[2]*R[:,2,2])/(p[1]+p[2]);z=z[i]+(z[i+1]-z[i])*(x-i)
    return M.lightN(p,T+z*RC,np.full(len(T),c['band']),np.empty(len(T)),R,U,g0,c['h'],q[7]),R,U,g0
def res(k,q,s=1.):
    if np.hypot(q[16],q[17])>.85 or np.hypot(q[11],q[12])>.9: return np.full(len(Z['t'+k])+len(C[k]['prior'](q)),50.)
    o=light(k,q,Z['t'+k])[0];r=np.r_[(Z['f'+k]-o)/Z['e'+k]/s,C[k]['prior'](q)];return np.where(np.isfinite(r),r,50.).clip(-1e3,1e3)
def polish(a):
    k,q,n=a;c=C[k];g=np.random.default_rng(n);lo,hi,sc=map(np.array,(c['LO'],c['HI'],c['SC']));q=np.array(q);best=(res(k,q)**2).sum();t=time.time()
    while time.time()-t<200:
        x=np.clip(q+sc*g.normal(size=20)*g.choice([.1,.3,1]),lo+1e-7,hi-1e-7)
        for s,l in((2.,'soft_l1'),(1.,'linear')): x=np.clip(least_squares(lambda p:res(k,p,s),x,bounds=(lo,hi),x_scale=sc,loss=l,max_nfev=20).x,lo+1e-7,hi-1e-7)
        v=(res(k,x)**2).sum()
        if v<best: best,q=v,x
    return best,q
day=lambda t:(datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d %Hh')
def wide(k,q,a,b):
    g=np.arange(a,b,.01);y,R,U,g0=light(k,q,g);d=np.r_[False,y<.997,False];e=np.flatnonzero(np.diff(d.astype(int)));O=[]
    for u,v in zip(e[::2],e[1::2]):
        j=u+y[u:v].argmin();x=M.at(R,U,g0,C[k]['h'],g[j]);s=[np.hypot(*(x[i]-x[0])[:2])/(q[3]+q[3+i]) for i in(1,2)];i=int(np.argmin(s))
        if s[i]<1: O.append((g[j],'BC'[i]+(' in front' if x[i+1,2]>0 else ' behind'),100-100*y[j],(v-u)*.24))
    return O
if __name__=='__main__':
    S=json.load(open(H+'three-stars-solutions.json'))
    if sys.argv[1]=='fit':
        from concurrent.futures import ProcessPoolExecutor
        k=sys.argv[2]
        with ProcessPoolExecutor(4) as e: W=sorted(e.map(polish,[(k,q,i) for i,q in enumerate(S[k][:4])]),key=lambda w:w[0])
        S[k]=[[round(float(v),7) for v in q] for _,q in W];json.dump(S,open(H+'three-stars-solutions.json','w'),indent=0)
    for k in S:
        Q=np.array(S[k]);print(f'\nTIC {k}: {len(Z["t"+k])} points')
        for q in Q: print(f'  chi2 {(res(k,q)**2).sum():.0f} with {len(C[k]["prior"](q))} priors, lean {M.lean(q):.1f}, photocentre {phot(q,1.12 if k[0]=="3" else .7):.3f} au  '+' '.join(f'{a}={b:.4g}' for a,b in zip(NAMES,q) if a!='-'))
        print('  wide crossings, best solution (range of the first three):');E=[wide(k,q,*((1100,5300) if k[0]=='3' else (1640,5300))) for q in Q[:3]]
        for t,w,d,h in E[0]:
            n=[min((x for x in e if x[1][2:]==w[2:]),key=lambda x:abs(x[0]-t),default=(np.nan,))[0] for e in E];print(f'    BTJD {t:.2f} ({min(n):.1f}-{max(n):.1f})  {day(t)}  star {w}  {d:.1f}%  {h:.0f} h')
    T,y=Z['last_t'],Z['last_f'];g=np.arange(4371,4391,.01);m=light('308384711',np.array(S['308384711'][0]),g,1450,4720)[0];print('\n  TIC 308384711 in sector 111, in no fit:')
    for t0 in(4373.4,4377.98,4382.5,4387.1):
        k=abs(g-t0)<.5;tc=g[k][m[k].argmin()];i=abs(T-tc)<.06;o=(abs(T-tc)>.15)&(abs(T-tc)<.7)
        if i.sum()>1 and o.sum()>8: p=np.polyfit(T[o]-tc,y[o],2);v=(1-y[i]/np.polyval(p,T[i]-tc)).mean();e=1.48*np.median(abs(y[o]/np.polyval(p,T[o]-tc)-1))/np.sqrt(i.sum());print(f'    BTJD {tc:.2f}  foretold {100-100*m[k].min():.3f}%  seen {100*v:.3f} +- {100*e:.3f}%')
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    f,a=plt.subplots(2,5,figsize=(16,6.6),facecolor='#fcfcfb')
    for x,(k,c,h,s) in zip(a.ravel(),(('308384711',1479.25,.4,'2018 Dec'),('308384711',2511.6,2.3,'2021 Oct: crossing the giant'),('308384711',2534.89,.4,'2021 Oct'),('308384711',3258.41,.4,'2023 Oct'),('308384711',3681.57,.4,'2024 Dec'),('100196036',1655.68,.7,'2019 June: a red dwarf in front'),('100196036',2059.05,.4,'2020 July'),('100196036',3142.14,.4,'2023 July'),('100196036',4198.6,.75,'2026 June: the same one behind'),('100196036',4225.2,.4,'2026 July'))):
        q=np.array(S[k][0]);g=np.arange(c-h,c+h,.003);x.plot((g-c)*24,100*light(k,q,g,1450,4300)[0],color='#2a78d6',lw=2);t=Z['t'+k];m=abs(t-c)<h;x.plot((t[m]-c)*24,100*Z['f'+k][m],'.',color='#0b0b0b',ms=5);x.set_title(s,fontsize=10,loc='left');x.set_facecolor('#fcfcfb');x.grid(color='#e1e0d9',lw=.6);[x.spines[z].set_visible(False) for z in('top','right')]
        if h<.5: x.set_ylim(*((96.2,100.4) if k[0]=='3' else (94.8,100.6)))
        x.set_xlabel('hours')
    a[0,0].set_ylabel('TIC 308384711, light (%)');a[1,0].set_ylabel('TIC 100196036, light (%)');plt.tight_layout();plt.savefig(H+'three-stars.png',dpi=105)
