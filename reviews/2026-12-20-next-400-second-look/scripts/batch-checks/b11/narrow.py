import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
import csv
Q={r['tic']:r for r in csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig'))}
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
def bls(t,y,sig,periods,durs):
    best=(-1,);tot=y.sum();n=len(y)
    for P in periods:
        nb=int(np.clip(round(P/(durs[0]/3)),60,6000))
        idx=((t/P)%1*nb).astype(int)%nb
        s=np.bincount(idx,y,nb);c=np.bincount(idx,minlength=nb).astype(float)
        cs=np.concatenate([[0],np.cumsum(np.tile(s,2))]);cc=np.concatenate([[0],np.cumsum(np.tile(c,2))])
        for d in durs:
            w=max(1,int(round(d/P*nb)))
            S=cs[w:w+nb]-cs[:nb];C=cc[w:w+nb]-cc[:nb]
            ok=(C>=5)&(n-C>=5)
            with np.errstate(all='ignore'):
                dep=(tot-S)/(n-C)-S/C;snr=dep/(sig*np.sqrt(1/C+1/(n-C)))
            snr[~ok]=-1;j=int(np.argmax(snr))
            if snr[j]>best[0]: best=(float(snr[j]),float(P),float(((j+w/2)/nb)%1*P),d,float(dep[j]))
    return best
for tic in sys.argv[1:]:
    q=Q[tic];o=O[tic];Pg=float(o['period']);eP=float(o['period_error'])
    t,f,s,g=load(q['batch'],tic);seg=s*100+g
    wd=float(np.clip(0.2*Pg,0.25,0.6))
    y=f/runmed(t,f,seg,wd)-1;sig=mad(y)
    durs=[d/24 for d in (0.75,1.25,2,3,4.5) if d/24<wd*0.6]
    base=np.ptp(t);dP=durs[0]*Pg/(3*base);half=min(max(0.003*Pg,6*eP),0.01*Pg)
    per=Pg+np.arange(-half,half+dP,dP)
    b=bls(t,y,sig,per,durs)
    ctrl=[bls(t,y,sig,np.array([Pg*fac]),durs)[0] for fac in (0.7391,0.8173,0.9127,1.0931,1.1873,1.3147)]
    bh=bls(t,y,sig,Pg/2+np.arange(-half,half+dP,dP)/2,durs)
    print(f'TIC {tic} Pg={Pg} runmed {wd:.2f}d sig={sig*1e3:.2f}ppt: narrow box S/N {b[0]:.1f} P={b[1]:.6f} dur={b[3]*24:.2f}h depth={b[4]*1e3:.2f}ppt | ctrl med {np.median(ctrl):.1f} max {max(ctrl):.1f} | half-P S/N {bh[0]:.1f} depth {bh[4]*1e3:.2f}')
    P=b[1];T0=b[2]+np.floor((np.median(t)-b[2])/P)*P
    c,m,n=fold(t,y,P,T0,nb=100)
    print('  fold100 from -0.5:',' '.join(f'{v*1e3:.1f}' for v in m))
