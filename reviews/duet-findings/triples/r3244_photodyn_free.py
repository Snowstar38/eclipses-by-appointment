"""R3244's third-star crossings with the primary's mass and the pair's radii free: r3244_photodyn.py's fit of sectors 69 and 95 with M1 (0.8-1.7 Msun, M2 from Gaia's mass function) and one scale on r1 and r2 as further parameters,
from the best solutions on either side of edge-on and two turned nodes.  The scale moves the four eclipse durations and the crossings' lengths together, so it shows whether they agree.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_photodyn_free.py > reviews/duet-findings/triples/r3244-photodyn-free-output.txt     Writes r3244-photodyn-free.json."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import r3244_photodyn as PD
RP,N,JL,RT=PD.RP,PD.N,PD.JL,PD.RT;D=JL.D;RHO0,R0=D.RHO,PD.R1A;NF=int(os.environ.get('NF',90))
def setp(q): RP.setm(q[13]);D.RHO=RHO0*q[14];PD.R1A=R0*q[14];RT.R1A=R0*q[14]
def G(q):
    setp(q);f=JL.F(list(q[:12]),-1)
    try: g=[PD.lightres(q,s) for s in (69,95)]
    except Exception: g=[np.full(len(PD.L[s][0]),30.) for s in (69,95)]
    return np.concatenate([f,*g])
LO=PD.LO+[.8,.8];HI=PD.HI+[1.7,1.25];XS=PD.XS+[.03,.01]
def job(x):
    q=least_squares(G,np.clip(x,np.array(LO)+1e-9,np.array(HI)-1e-9),bounds=(LO,HI),x_scale=XS,max_nfev=NF);return list(q.x),float((q.fun**2).sum()),q.jac
if __name__=='__main__':
    z=json.load(open(os.path.join(HERE,'r3244-photodyn.json')));a=z['69+95']['x']+[1.2,1.];b=z['69']['x']+[1.2,1.];J=[a,b]
    for x,dn in ((a,-1.5),(b,-1.5)): y=list(x);y[11]-=3.;J.append(y)
    with Pool(4) as p: R=sorted(p.map(job,J,chunksize=1),key=lambda r:r[1])
    out=[]
    for x,c,j in R:
        setp(x);f=JL.F(x[:12],-1);l=[float((PD.lightres(x,s)**2).sum()) for s in (69,95)];e=np.sqrt(np.diag(np.linalg.pinv(j.T@j))*max(1,c/(j.shape[0]-15)));A=(N.G*(N.M1+N.M2)*N.P0**2/(4*math.pi**2))**(1/3)*215.03;q=JL.pieces(x[:12]);P,_=RT.passages(list(x[:12])+[x[13]],t0=1330,t1=4660)
        print(f'chi2 {c:.1f}: times {np.sum(f[:22]**2):.1f}/22, durations {np.sum(f[22:26]**2):.1f}/4 (model {" ".join(f"{v:.2f}" for v in q["t14"])} h against {" ".join(f"{v:.2f}" for v in JL.T14OBS)}), offsets {np.sum(f[26:30]**2):.1f}/4, Gaia {np.sum(f[30:]**2):.1f}/6, light {l[0]:.0f}/{len(PD.L[69][0])} and {l[1]:.0f}/{len(PD.L[95][0])}')
        print(f'  M1 {x[13]:.2f} +- {e[13]:.2f}, M2 {N.M2:.3f}, m3 {10**x[9]:.3f} +- {10**x[9]*2.303*e[9]:.3f} Msun; R1 {PD.R1A*A:.2f}, R3 {x[12]*PD.R1A*A:.3f} Rsun, radius scale {x[14]:.3f} +- {e[14]:.3f}; P2 {x[5]:.2f}, e2 {x[6]**2+x[7]**2:.3f}, i1 {x[4]:.2f}, i2 {x[10]:.2f}, node {x[11]:+.2f} +- {e[11]:.2f}, mutual {RP.mutual(x[4],x[10],x[11]):.2f} deg')
        print('  in front:',', '.join(f'{t:.3f} ({s:.2f} R1)' for t,s,fr,v in P if fr and (abs(t-1348.9)<3 or abs(t-3187)<3 or abs(t-3894)<3 or t>4380)),flush=True);out.append(dict(x=x,chi2=c,err=list(e)))
    json.dump(out,open(os.path.join(HERE,'r3244-photodyn-free.json'),'w'),indent=1)
