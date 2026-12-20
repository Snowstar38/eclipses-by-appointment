"""TIC 198181362. Signed flux deficits in every covered window, plus timing where possible."""
import csv, json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.optimize import least_squares
from eclib import load_star,trap

HERE=Path(__file__).resolve().parent
TIC='198181362'
R=json.loads((HERE/'stars'/f'{TIC}.json').read_text())
P=R['P']
T0=R['T0']
PH2=R['secondary_fit']['phase']
WINDOW=HERE/f'windows-{TIC}.npz'

def write(name,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with (HERE/f'{name}-{TIC}.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,keys,lineterminator='\n')
        w.writeheader();w.writerows(rows)

def extract():
    data=load_star(TIC)
    t,s,f,g=[data[k] for k in ('t','s','f','g')]
    phase=((t-T0)/P)%1
    keep=np.minimum(abs((phase+.5)%1-.5),abs(phase-PH2))*P*24<10
    np.savez_compressed(WINDOW,t=t[keep],s=s[keep],f=f[keep],g=g[keep])

def trend(x,y,order=1):
    side=abs(x)>4.
    keep=side.copy()
    for _ in range(3):
        co=np.polyfit(x[keep],y[keep],order)
        z=1e3*(1-y/np.polyval(co,x))
        sig=1.4826*np.median(abs(z[keep]-np.median(z[keep])))+.001
        keep=side&(abs(z)<4*sig)
    return z,sig

def report(x,z,sig,cad):
    # Fit a symmetric near-triangle, averaged over each exposure.
    gx=x[:,None]+cad[:,None]*np.linspace(-.45,.45,10)
    def residual(c):
        a,d,h,u,v=c
        m=np.mean(trap(gx-d,h,.95),axis=1)
        return (z-a*m-u-v*x)/sig
    cand=[]
    for d in (-.65,0.,.65):
        f=least_squares(residual,[10,d,3,0,0],bounds=([-50,-1.5,1,-20,-5],[200,1.5,7,20,5]))
        cand.append(f)
    f=min(cand,key=lambda j:j.cost)
    a,d,h,u,v=f.x
    err=np.sqrt(np.diag(np.linalg.pinv(f.jac.T@f.jac))*max(1.,2*f.cost/(len(x)-5)))
    if err[0]<=0 or a<5*err[0] or abs(d)>1.49 or not 1.01<h<6.99:return {}
    return dict(peak_ppt=a,peak_err_ppt=err[0],lag_min=60*d,lag_err_min=60*err[1],width_h=h,width_err_h=err[2])

def main():
    if '--extract' in sys.argv:extract()
    data=np.load(WINDOW)
    t,s,f,g=[data[k] for k in ('t','s','f','g')]
    rows=[]
    groups=defaultdict(list)
    for kind,ph in [('primary',0.),('secondary',PH2)]:
        cycle=np.rint((t-T0)/P-ph).astype(int)
        for n in np.unique(cycle):
            pred=T0+(n+ph)*P
            xall=(t-pred)*24
            ii=(abs(xall)<10)
            if ii.sum()<15:continue
            x,y=xall[ii],f[ii]
            sec=s[ii][0]
            dt=np.median(np.diff(x))
            if not 0<dt<.55:continue
            # Bilateral baseline and at least 80% coverage of ±2 h, no segment changes.
            if len(set(g[ii]))!=1 or len(set(s[ii]))!=1:continue
            if min(sum(x<-4),sum(x>4))*dt<2.5 or sum(abs(x)<2)*dt<3.2:continue
            z,sig=trend(x,y)
            z2,_=trend(x,y,2)
            core=abs(x)<1.5
            block=next(f'{a}-{b}' for a,b in [(14,25),(41,41),(48,52),(54,59),(75,80),(81,86)] if a<=sec<=b)
            # Core deficits are unconditional. Free-template parameters are reported only for clear eclipses.
            row=dict(kind=kind,block=block,sector=sec,n=n,predicted_btjd=pred,cadence_min=dt*60,points=len(x),
                    core_ppt=z[core].mean(),core_quadratic_ppt=z2[core].mean(),core_err_ppt=sig*np.sqrt(1/core.sum()+1/(abs(x)>4).sum()),
                    baseline_scatter_ppt=sig)
            stack=np.stack((x,z,np.full(len(x),sig),np.full(len(x),dt)))
            row.update(report(*stack))
            rows.append(row)
            groups[(kind,block)].append((row,stack))
    write('events',rows)
    summary=[]
    for (kind,block),entries in groups.items():
        n=len(entries)
        dep=np.array([r['core_ppt'] for r,_ in entries])
        ee=np.array([r['core_err_ppt'] for r,_ in entries])
        quad=np.array([r['core_quadratic_ppt'] for r,_ in entries])
        err=max(np.std(dep,ddof=1)/np.sqrt(n) if n>1 else 0.,np.linalg.norm(ee)/n)
        stack=np.concatenate([arr for _,arr in entries],axis=1)
        joint=report(*stack)
        summary.append(dict(kind=kind,sectors=block,windows=n,core_ppt=dep.mean(),core_err_ppt=err,quadratic_ppt=quad.mean(),**joint))
    write('growth',summary)
    for r in summary:
        print(r['kind'],r['sectors'],r['windows'],*(round(x,2) for x in list(r.values())[3:]))

if __name__=='__main__':main()
