"""R3580's three eclipses as a limb-darkened disc crossed by a dark one (u 0.5), to see which change fits all three together: nothing, the impact
parameter (a tilt), or the speed (distance at eclipse, a turning periastron). Data of r3580_events.py (window 0.45 d, linear baseline).
Units of star 1's radius and hours; free: radius ratio k (0.2-1.2), speed, impact parameter, centres; 10% of cross-epoch dilution as a check.
Run from the repository root:  python3 reviews/duet-findings/long-orbits/r3580_shape.py > reviews/duet-findings/long-orbits/r3580-shape-output.txt"""
import numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
import r3580_events as V
x_=(np.arange(60)+.5)/60;mu=np.sqrt(1-x_**2);W=x_*(1-.5*(1-mu));W/=W.sum()
def loss(z,k):                                          # light of star 1 covered at separation z
    z=np.abs(z)[:,None];r=x_[None,:];c=(r*r+z*z-k*k)/np.maximum(2*r*z,1e-9);f=np.where(z+r<=k,1.,np.where((z>=r+k)|(r>=z+k),0.,np.arccos(np.clip(c,-1,1))/np.pi));return (f*W).sum(1)
def model(t,t0,b,v,k): return sum(loss(np.hypot(b,v*(t-t0+d)*24),k) for d in(-.0046,0,.0046))/3
def main():
    with Pool(3) as p: L={s:(t,f) for s,t,f in p.map(V.get,V.EV)}
    D=[];ss=list(V.EV)
    for s in ss:
        x,y=V.seg(*L[s],V.EV[s],.45);o=np.abs(x-V.EV[s])>.14;q=np.polyfit(x[o]-V.EV[s],y[o],1);D.append((x-V.EV[s],y/np.polyval(q,x-V.EV[s]),np.std(y[o]-np.polyval(q,x[o]-V.EV[s]))*1.03))
    n=sum(len(d[0]) for d in D)
    def res(p,mode):
        k,v,b=p[0],p[1],p[2];B=[b,b,b];S=[v,v,v];M=[1,1,1]
        if mode in('tilt','tilt+dilution'): B=[b+p[6]*(-.03),b,b+p[6]*1.]          # linear in time: sector 46 is 98 d before 50, 91 is 1107 d after
        if mode in('tilt','tilt+dilution'): B[0]=b-p[6]*98/1107
        if mode=='speed': S=[v*(1-p[6]*98/1107),v,v*(1+p[6])]
        if mode in('dilution','tilt+dilution'): M=[1+p[7],1,1+p[8]]
        if mode=='tilt, each free': B=[b+p[7],b,b+p[6]]
        r=[(y-1+M[i]*model(x,p[3+i],B[i],S[i],k)-c)/sg for i,((x,y,sg),c) in enumerate(zip(D,(p[9],p[10],p[11])))]
        r=np.concatenate(r);return np.r_[r,p[7]/.05 if 'dilution' in mode else p[7]*1e-3,p[8]/.05 if 'dilution' in mode else p[8]*1e-3,p[6]*1e-3]
    for mode in('constant','dilution','speed','tilt','tilt+dilution','tilt, each free'):
        best=None
        for k in(.25,.4,.6,.9):
            for v in(.25,.35,.5):
                z=least_squares(res,[k,v,1+k*.55,0,0,0,0,0,0,0,0,0],args=(mode,),x_scale=[.05,.02,.05,.005,.005,.005,.05,.03,.03,.001,.001,.001],bounds=([.15,.05,0]+[-.1]*3+[-1.5,-.8,-.8]+[-.01]*3,[1.2,2.5,2.2]+[.1]*3+[1.5,.8,.8]+[.01]*3),max_nfev=60)
                if best is None or z.cost<best.cost: best=z
        p=best.x;print(f'{mode:16s} chi2 {2*best.cost:.1f} for {n}: k {p[0]:.2f} speed {p[1]:.3f} R1/h b {p[2]:.3f} change by sector 91 {p[6]:+.3f}, others {np.round(p[7:9],3)}, centres {np.round(p[3:6]*1440,1)} min; depths {[round(1e3*float(loss(np.array([bb]),p[0])[0]),1) for bb in ((p[2],p[2]+p[6]) if "tilt" in mode else (p[2],))]}',flush=True)
if __name__=='__main__': main()
