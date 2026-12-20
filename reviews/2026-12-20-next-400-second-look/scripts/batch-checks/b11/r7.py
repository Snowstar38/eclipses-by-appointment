import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from raw import show
tic='409697215'
t,f,s,g=load('12',tic);seg=s*100+g
for k in np.unique(seg): print(k,round(t[seg==k].min(),2),round(t[seg==k].max(),2),(seg==k).sum())
show(tic,4112.25,0.75,w=0.5/24,note='s101 event fine')
# predicted times for a range of periods from the s101 event; list those with data coverage
tc=4112.15
for P in (13.4854,13.5005,13.5113):
    print('P',P)
    for n in range(-160,8):
        tn=tc+n*P;m=np.abs(t-tn)<0.3
        if m.sum()>20:
            k=np.bincount(seg[m]).argmax();edge=min(tn-t[seg==k].min(),t[seg==k].max()-tn)
            mm=np.abs(t-tn)<1.0;base=np.median(f[mm&~m]) if (mm&~m).sum()>10 else np.nan
            print(f'   n={n} t={tn:.2f} s{s[m][0]} npts {m.sum()} dist to segment edge {edge:.2f} d; mean in +-0.3d minus local +-1d: {(f[m].mean()-base)*1e3:+.1f} ppt')
