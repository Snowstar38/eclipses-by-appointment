import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='156878282'
t,f,s,g=load(tic); seg=s*100+g
for sec in np.unique(s):
    m=s==sec
    print(sec,[ (int(gg), round(t[m&(g==gg)].min(),3), round(t[m&(g==gg)].max(),3)) for gg in np.unique(g[m])])
y=f/runmed(t,f,seg,1.5)-1
sig=mad(y); print('sig',sig*1e3)
T0=3522.0939
# deep points
low=y<-6*sig
print('low points:',[(round(a,3),round(b*1e3,1),int(c)) for a,b,c in zip(t[low],y[low],s[low])][:80])
hi=y>6*sig
print('high points:',[(round(a,3),round(b*1e3,1),int(c)) for a,b,c in zip(t[hi],y[hi],s[hi])][:80])
Pg=17.281536; eP=0.003911
for n in range(-50,25):
    tc=T0+n*Pg
    m=np.abs(t-tc)<0.5
    if m.sum()>0:
        print('gaia-P predicted primary n',n,round(tc,3),'+-',round(abs(n)*eP,3),'points within 0.5d',m.sum(),'min flux ppt',round(y[m].min()*1e3,1), 'sector',np.unique(s[m]))
# secondary events
m=mine(tic); print(m['secondary'], m['sec_phase_by_sector'], m['P'], m['T0'])
# show LC around T0 and around the "secondary"
for tc,lab in ((T0,'primary'),(T0+0.2815*17.245678,'sec?'),(T0+0.2815*17.245678-17.245678,'sec? -1')):
    tb,yb,nb=binned(t,y,tc-0.6,tc+0.6,1/24)
    print(lab,round(tc,3)); print('  '+' '.join(f'{(a-tc)*24:5.0f}' for a in tb)); print('  '+' '.join(f'{b*1e3:5.1f}' for b in yb))
