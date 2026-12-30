"""The orbits of vibrating stars in slow eclipsing pairs, from their beats alone: swings, checks, weights and eclipses.  python3 run.py -> output.txt, orbits.json; python3 figure.py after it (3 min)"""
import os,sys,json;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd,fit as F
from concurrent.futures import ProcessPoolExecutor
Z=None;S=pd.read_csv(H+'stars.csv').set_index('tic');C_KMS=299792.458;MK=1.0361e-7
def light(t):
    z=np.load(H+'light.npz');k=[q for q in z.files if q.startswith(f'{t}_') and q.endswith('_t')];return {int(q.split('_')[1]):(z[q],z[q[:-1]+'y']/1e6,float(z[q[:-1]+'d'])) for q in k},(z[f'{t}_eclipses'] if f'{t}_eclipses' in z.files else None)
def clock(t,start=0.):
    r=S.loc[t];D,E=light(t);c=F.Clock(D);z=F.far(c.t,r.P,r['T'],r.ecosw,r.esinw);c.a=start;c.grow(z,int(r.waves));return r,D,E,c,z
def star(t):
    r,D,E,c,z=clock(t);sh=lambda x:F.far(x,r.P,r['T'],r.ecosw,r.esinw);L=[];say=L.append;J=c.leave_out(sh);n=len(J);jk=np.sqrt((n-1)/n*((np.array(J)-np.mean(J))**2).sum());o=dict(tic=t,a=c.a,err=c.err,jk=jk)
    say(f'TIC {t} {r.row if isinstance(r.row,str) else ""} P {r.P} d: {len(c.F)} waves, {len(D)} sectors, {len(c.t)} points');say(f'  swing {c.a:.1f} +- {c.err:.1f} s (+: farthest at the eclipse of BTJD {r["T"]:.2f}); no swing worse by {c.worse(z,0):.0f}, the other star\'s side by {c.worse(z,-c.a):.0f}');say('  without one sector at a time: '+' '.join(f'{v:.0f}' for v in J)+f' (scatter {jk:.0f})')
    b=c.twin();b.a=200. if c.a<0 else -100.;b.solve(z,8);say(f'  started from the wrong side ({200 if c.a<0 else -100}): {b.a:.1f}')
    x=[]
    for q in(.25,.75): b=c.twin();b.a=0.;b.solve(F.far(c.t,r.P,r['T']+q*r.P,r.ecosw,r.esinw),5);x.append(f'{b.a:.0f} (worse by {(b.chi-c.chi)/c.unit**2:.0f})')
    say('  dates moved by a quarter and three quarters of a turn: '+', '.join(x));o['waves']=[[float(f),1e3*float(np.hypot(c.p[i],c.p[i+len(c.F)]))] for i,f in enumerate(c.F)]
    if t==339670265:
        for fr in(('a','ec','es'),('a','ec','es','T'),('a','ec','es','T','P')): q,e,b=F.orbit(c,r.P,r['T'],r.ecosw,r.esinw,fr);say('  free '+' '.join(fr)+f': a {q[0]:.1f}+-{e[0]:.1f} s, e cos w {q[1]:.3f}+-{e[1]:.3f}, e sin w {q[2]:.3f}+-{e[2]:.3f}, e {np.hypot(q[1],q[2]):.3f}, date {q[3]:.2f}+-{e[3]:.2f}, period {q[4]:.3f}+-{e[4]:.3f}')
        o.update(orbit=q.tolist(),orbit_err=e.tolist())
    if E is not None:
        C=b if t==339670265 else c;ec,es=(q[1],q[2]) if t==339670265 else (r.ecosw,r.esinw);pp=(q[4],q[3]) if t==339670265 else (r.P,r['T']);ev=[];p=C.p;n=len(C.F)
        for k in np.unique(E[:,4]): x,f,dt=E[E[:,4]==k][:,:3].T;u=x-C.t0-F.far(x,*pp,ec,es)*C.a/86400;q_=2*np.pi*u[:,None]*C.F;s_=np.sinc(C.F*dt[0]);ev.append((x,f,(np.cos(q_)*s_)@p[:n]+(np.sin(q_)*s_)@p[n:],t!=339670265))
        G=dict([(29510249,([.078,.024,.059,.257,0,0,0],[0,1,2,3,4,6],[])),(378925584,([.049,.0186,.018,.337,.167,-.158,0],[0,1,2,3,4,5,6],[])),(12347181,([.0526,.0152,.0493,.19,-.004,0,0],[0,1,2,3,4,6],[])),(339670265,([.0145,.0075,.008,.15,-.03,.48,0],[0,1,2,3,6],[]))])[t];T=min([r['T']+k*r.P for k in range(-40,40)],key=lambda v:abs(v-np.median(E[:,0])))
        for uA,uB in((.5,.35),(.35,.25),(.65,.45)): p_,e_,sd,O,cost=F.eclipses(ev,r.P,T,G[0],G[1],uA,uB,prior=G[2]);say(f'  eclipses, limb {uA} {uB}: front star {p_[0]:.4f}+-{e_[0]:.4f} a, hidden star {p_[1]:.4f}+-{e_[1]:.4f} a, tilt {np.degrees(np.arccos(abs(p_[2]))):.2f} deg, light of the hidden star {p_[3]:.4f}+-{e_[3]:.4f}, e cos w {p_[4]:.4f}, e sin w {p_[5]:.4f}, scatter {1e3*sd:.2f} ppt')if uA==.5 or t!=0 else None;o.setdefault('ecl',[]).append(p_.tolist())

    return L,o
def main():
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(star,S.index))
    L=[l for a,_ in R for l in a];O={o['tic']:o for _,o in R};rng=np.random.default_rng(3);N=200000;f=lambda v:'%.2f (%.2f to %.2f)'%tuple(np.percentile(v,[50,16,84]));L.append('weights in suns, from the beats of one star and Gaia\'s velocities of the other; errors: the larger of the fit\'s and the sectors\' scatter')
    def two(t,K,eK,e,inc,rad=None):
        o=O[t];P=S.P[t];k1=rng.normal(K,eK,N);k2=rng.normal(o['a'],max(o['err'],o['jk']),N)*C_KMS*2*np.pi/P/86400/np.sqrt(1-e*e);s=np.sin(np.radians(inc));q=(1-e*e)**1.5/s**3;A=(k1+k2)*P*86400/2/np.pi*np.sqrt(1-e*e)/695700/s;L.append(f'  TIC {t}: vibrating star at {f(k2)} km/s; the giant {f(MK*(k1+k2)**2*k2*P*q)}, vibrating star {f(MK*(k1+k2)**2*k1*P*q)}; orbit {f(A)} suns wide'+(f'; radii {f(A*rad[0])} and {f(A*rad[1])}' if rad is not None else ''))
    e=np.array(O[29510249]['ecl']);two(29510249,39.249,.289,.003,float(np.degrees(np.arccos(e[0][2]))),e[0][:2]);two(4341778,42.915,.351,.017,86.)
    def one(t,M,a,ea,rad=None):
        yr=S.P[t]/365.25;fm=(rng.normal(abs(a),ea,N).clip(1)/499.005)**3/yr**2;x=np.ones(N)
        for _ in range(80): x=(fm*(M+x)**2)**(1/3)
        w=((M+x)*yr*yr)**(1/3)*215.03;L.append(f'  TIC {t}: mass function {f(fm)}; if the vibrating star weighs {M}, its companion {f(x)}'+(f'; radii {f(w*rad[0])} and {f(w*rad[1])}' if rad is not None else ''))
    o=O[339670265]
    for M in(1.5,1.7,1.9): one(339670265,M,o['orbit'][0],max(o['orbit_err'][0],o['jk']),o['ecl'][0][:2])
    for t,M in((252365657,1.6),(252365657,1.9),(378925584,1.6),(378925584,2.0),(12347181,1.6),(12347181,2.0)): one(t,M,O[t]['a'],max(O[t]['err'],O[t]['jk']))
    print('\n'.join(L));open(H+'output.txt','w').write('\n'.join(L)+'\n');json.dump({str(k):{q:w for q,w in v.items() if w is not None} for k,v in O.items()},open(H+'orbits.json','w'))
if __name__=='__main__': main()
