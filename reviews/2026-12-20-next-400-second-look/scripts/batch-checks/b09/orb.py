import sys,csv; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from lib import *
def orow(tic):
    with open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['tic']==tic: return r
def conj(P,e,om,Tp,side):
    v=(np.pi/2 if side=='A' else 3*np.pi/2)-om
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2))
    return Tp+((E-e*np.sin(E))/(2*np.pi)%1)*P
if __name__=='__main__':
    tic=sys.argv[1]; r=orow(tic)
    print({k:v for k,v in r.items()})
    P=float(r['period']); e=float(r['eccentricity']); om=np.deg2rad(float(r['arg_periastron'])); Tp=float(r['t_periastron'])+936.875
    for tt in sys.argv[2:]:
        tt=float(tt)
        for sd in 'AB':
            c=conj(P,e,om,Tp,sd); n=round((tt-c)/P)
            print(f't={tt}: conj {sd} nearest at {c+n*P:.3f} (n={n}), t-conj = {(tt-c-n*P):.3f} d = {(tt-c-n*P)/P:.4f} cyc; period drift allowance {abs(n)*float(r["period_error"]):.3f} d')
