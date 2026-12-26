"""R1314's primary, sector by sector, in each of QLP's light curves (three aperture sizes, raw and detrended): tilt.   Run from the repository root:  python3 reviews/duet-findings/masses/lopsided/r1314.py > reviews/duet-findings/masses/lopsided/r1314-output.txt"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from tilt import *
o=table().set_index('row_id');x=o.loc['R1314']
cols=['SAP_FLUX','KSPSAP_FLUX','SAP_FLUX_SML','SAP_FLUX_LAG','DET_FLUX','DET_FLUX_SML','DET_FLUX_LAG','SYS_RM_FLUX']
def ld(tic,col):
    L=[]
    for p in sorted(glob.glob(f'{CA}/{tic:016d}_*.fits')):
        s=int(os.path.basename(p).split('_')[1]);d=fits.open(p,memmap=False)[1].data
        if col not in d.names: continue
        q=d['QUALITY'];t=np.array(d['TIME'],float);f=np.array(d[col],float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0)
        if ok.sum()>300: t,f=t[ok],f[ok];L.append((s,t,f/np.median(f),np.median(np.diff(t))))
    return sorted(L,key=lambda a:a[0])
for c in cols:
    L=ld(int(x.tic),c);O=[]
    for s,g in group(events(L,x.P,x['T0'],0.,x.W*1.05)).items():
        z0=secfit(g,x.W,x.tau,x.c,0.)
        if z0: 
            z=tilt(g,x.W,x.tau,x.c,z0[0])
            if z: O.append((s,z[0],z[1],z[2]))
    if O: a=np.array(O);w=1/a[:,2]**2;print(c,'%.4f +- %.4f'%((a[:,1]*w).sum()/w.sum(),w.sum()**-.5),' '.join('%d:%+.3f(%.3f)'%(int(q[0]),q[1],q[3]) for q in O))
