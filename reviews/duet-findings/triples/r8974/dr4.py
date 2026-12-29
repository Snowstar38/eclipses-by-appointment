"""R8974's gravity fit against Gaia DR4's own sky orbit (P 229.95 +- 0.38 d, e 0.508 +- 0.060, tilt 88.87 +- 1.52, w 263.2 +- 6.0 or half a turn on, periastron BTJD 947.6 +- 3.5): first as they stand, never having seen it; then refitted with it.
python3 dr4.py > dr4-output.txt   (2 min, 4 processes) -> dr4.json"""
import json,numpy as np,three as T
from multiprocessing import Pool
from scipy.optimize import least_squares
def orbit(q): return dict(P=np.exp(q[5]),e=q[7],i=np.degrees(q[9]),w=np.degrees(q[8])%360,peri=q[6]-6*np.exp(q[5]))
def pulls(q,flip,half):
    o=orbit(q);i=180-88.87 if flip else 88.87;return np.array([(o['e']-.508)/.060,(o['i']-i)/1.52,((o['w']-263.2-180*half+180)%360-180)/6.0,(o['peri']-947.6)/3.5])
def job(a):
    q,f,h=a;s=lambda x:np.r_[T.res(x),pulls(x,f,h)];z=least_squares(s,q,x_scale=T.SC,bounds=(T.LO,T.HI),max_nfev=40);return 2*z.cost,z.x.tolist(),f,h
if __name__=='__main__':
    S=[r for r in json.load(open(T.H+'solutions.json'))]
    print('fits to the eclipses alone, never shown Gaia\'s orbit')
    for r in S:
        q=np.array(r[1]);o=orbit(q);b=min(((pulls(q,f,h)**2).sum(),f,h) for f in(0,1) for h in(0,1));print(f"  chi2 {r[0]:.0f}: "+' '.join(f'{k} {v:.2f}' for k,v in o.items())+f'  |  against DR4 chi2 {b[0]:.1f} for 4 (tilt mirrored {b[1]}, w half a turn on {b[2]})')
    with Pool(4) as p: R=sorted(p.map(job,[(np.array(r[1]),f,h) for r in S[:5] for f in(0,1) for h in(0,1)],chunksize=1))
    json.dump(R[:8],open(T.H+'dr4.json','w'));print('fitted with it')
    for c,q,f,h in R[:8]: o=orbit(q);n=np.degrees(np.arccos(np.cos(q[4])*np.cos(q[9])+np.sin(q[4])*np.sin(q[9])*np.cos(q[10])));print(f"  chi2 {c:.1f} (Gaia's part {(pulls(np.array(q),f,h)**2).sum():.1f}; tilt mirrored {f}, w half a turn on {h}): "+' '.join(f'{k} {v:.2f}' for k,v in o.items())+f'  pair {q[11]:.2f}, third {q[13]:.2f} Msun, lean {n:.1f}, next close pass BTJD {q[6]+9*np.exp(q[5]):.1f}')
