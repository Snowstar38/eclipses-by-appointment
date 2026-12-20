import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
# usage: dips.py tic thresh_ppt [win_d] : list dips below -thresh after running-median (win_d) detrend, in 1-h bins
tic=sys.argv[1]; thr=float(sys.argv[2]); win=float(sys.argv[3]) if len(sys.argv)>3 else 2.0
t,f,s,g=load(tic); m=mine(tic); P=m['P']; T0=m['T0']
key=s*100+g
if '-q' not in sys.argv: segs(t,s,g)
out=[]
for k in np.unique(key):
    i=np.where(key==k)[0]; tt=t[i]; ff=f[i]
    # hourly bins
    nb=int(np.ceil((tt[-1]-tt[0])*24))+1
    idx=((tt-tt[0])*24).astype(int)
    tb=[];fb=[]
    for b in range(nb):
        mm=idx==b
        if mm.sum()>=2: tb.append(tt[mm].mean()); fb.append(np.median(ff[mm]))
    tb=np.array(tb); fb=np.array(fb)
    tr=np.array([np.median(fb[np.abs(tb-x)<win/2]) for x in tb])
    r=(fb/tr-1)*1e3
    j=0
    while j<len(r):
        if r[j]<-thr:
            e=j
            while e+1<len(r) and r[e+1]<-thr*0.5 and tb[e+1]-tb[e]<0.2: e+=1
            b0=j
            while b0>0 and r[b0-1]<-thr*0.5 and tb[b0]-tb[b0-1]<0.2: b0-=1
            jm=b0+int(np.argmin(r[b0:e+1]))
            tc=np.sum(tb[b0:e+1]*r[b0:e+1])/np.sum(r[b0:e+1])
            out.append((tc,r[jm],(tb[e]-tb[b0])*24+1,k//100,min(tc-tt[0],tt[-1]-tc)))
            j=e+1
        else: j+=1
for tc,d,w,sec,edge in out:
    print(f"  t={tc:.3f} s{sec} depth={-d:.1f}ppt width~{w:.0f}h phase={((tc-T0)/P)%1:.4f} edge={edge:.2f}d")
