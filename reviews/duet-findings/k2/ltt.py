"""K2's clock points beside TESS's for the rows off a line: R1449 and R599 against Gaia DR4's outer orbits (only an amplitude free), and one light-travel orbit through R1188's epochs.
Run from the repository root:  python3 reviews/duet-findings/k2/ltt.py > reviews/duet-findings/k2/ltt-output.txt"""
import os,sys,math,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__));import importlib.util
from scipy.optimize import least_squares
d=pd.read_csv(D+'/events.csv')
def means(r,kinds=('pri','sec')):
    O=[];g=d[(d.row_id==r)&d.err_min.notna()]
    for k in kinds:
        q=g[g.kind==k];P,T0=q.P0.iloc[0],q['T0'].iloc[0];e=q[q.set=='tess'];c=((e.btjd-T0)/P-e.n).median()
        for s,x in q.groupby('seg'):
            m=x.depth.median();x=x[(x.depth>.75*m)&(x.depth<1.3*m)];
            if not len(x): continue
            oc=(x.btjd-T0-(x.n+c)*P)*1440;w=1/np.hypot(x.err_min,.15)**2;mu=np.median(oc);z=np.abs(oc-mu)<max(4*1.4826*np.median(np.abs(oc-mu)),1);mu=(w*oc)[z].sum()/w[z].sum();O.append((k,s,x.btjd[z].mean(),mu,np.hypot(w[z].sum()**-.5*max(1,np.sqrt((w[z]*(oc[z]-mu)**2).sum()/max(z.sum()-1,1))),.25),z.sum()))
    return O
def roemer(t,P,Tp,e,w):                    # z/(a sin i) of a body whose own argument of periastron is w (deg): positive = farther
    M=2*np.pi*(np.asarray(t)-Tp)/P;E=M.copy()
    for _ in range(60): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*np.cos(E))*np.sin(nu+math.radians(w))
def lin(O,extra=None):
    t=np.array([o[2] for o in O]);y=np.array([o[3] for o in O]);s=np.array([o[4] for o in O]);K=sorted(set(o[0] for o in O));A=np.c_[[(np.array([o[0] for o in O])==k)*1. for k in K]].T;A=np.c_[A,(t-3000)/1000]
    if extra is not None: A=np.c_[A,extra]
    V=np.linalg.inv((A/s[:,None]).T@(A/s[:,None]));p=V@((A/s[:,None]).T@(y/s));return (((y-A@p)/s)**2).sum(),p,V,y-A@p
if __name__=='__main__':
    J=936.875;G={'R1449':dict(P=2328.772,sP=186.18,Tp=J+972.951,e=.2580,w=179.24,i=74.015,a0=4.0952,sa=.49,plx=4.4539),'R599':dict(P=2090.59,sP=384.1,Tp=J+59.859,e=.3395,w=155.85,i=88.95,a0=.69337,sa=.0837,plx=2.72538)}
    for r,g in G.items():
        O=means(r);c0=lin(O)[0];print(r,'epochs',' '.join('%s %s %.0f %+.1f+-%.1f'%tuple(o[:5]) for o in O));print('  straight clock chi2 %.1f, %d points'%(c0,len(O)))
        k=g['a0']/g['plx']*math.sin(math.radians(g['i']))*499.005/60
        for P in(g['P']-g['sP'],g['P'],g['P']+g['sP']):
            for w in(g['w'],g['w']+180):
                f=k*roemer([o[2] for o in O],P,g['Tp'],g['e'],w);c,p,V,q=lin(O,f);print('  Gaia orbit P %.0f w %.0f: chi2 %.1f, amplitude %.2f +- %.2f of the photocentre\'s %.1f min; worst %.1f min'%(P,w%360,c,p[-1],V[-1,-1]**.5,k,np.abs(q).max()))
    O=means('R1188');print('R1188 epochs',' '.join('%s %s %.0f %+.1f+-%.1f'%tuple(o[:5]) for o in O));t=[o[2] for o in O]
    s=np.array([max(o[4],.4) for o in O]);O=[(*o[:4],a,o[5]) for o,a in zip(O,s)];print('  straight clock chi2 %.0f for %d points'%(lin(O)[0],len(O)))
    from multiprocessing import Pool
    def one(P):
        best=(1e9,)
        for e in(.1,.3,.5,.65,.8,.9):
            for Tp in np.arange(2100,2100+P,P/60) if P<3000 else np.r_[np.arange(2100,2800,40),np.arange(2800,2100+P,P/12)]:
                a,b=roemer(t,P,Tp,e,0),roemer(t,P,Tp,e,90);c=lin(O,np.c_[a,b])[0]                 # linear in both parts of the size, so omega needs no grid
                if c<best[0]: best=(c,e,Tp)
        q=least_squares(lambda x:lin(O,np.c_[roemer(t,P,x[0],x[1],0),roemer(t,P,x[0],x[1],90)])[3]/s,[best[2],best[1]],x_scale=[20,.05],bounds=([-1e5,0],[1e5,.95]),max_nfev=40);Tp,e=q.x;c,p,V,res=lin(O,np.c_[roemer(t,P,Tp,e,0),roemer(t,P,Tp,e,90)]);K=math.hypot(p[-1],p[-2]);w=math.degrees(math.atan2(p[-1],p[-2]))%360;a=K*60/499.005;f=a**3/(P/365.25)**2;m=.3
        for _ in range(200): m=(f*(2.+m)**2)**(1/3)
        return '  P %6d d: chi2 %7.1f  e %.2f w %.0f periastron %.0f  size %.1f min = %.2f au, least third mass %.2f Msun for a pair of 2.0'%(P,c,e,w,Tp,K,a,m)
    with Pool(4) as p: [print(x) for x in p.imap(one,(1500,2000,2500,2800,3000,3200,3400,3800,4200,5000,6000,8000,12000,20000))]
