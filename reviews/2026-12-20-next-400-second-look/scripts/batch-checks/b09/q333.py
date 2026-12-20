import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='333886281'
t,f,s,g=load(tic); seg=s*100+g
P=14.9385093; T0=3075.66178
ph=wrap((t-T0)/P)*P
mask=np.abs(ph)<1.5
y=f/runmed(t,f,seg,3.0,mask)-1
sig=mad(y[~mask]); print('sig',sig*1e3)
n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
print('hours   '+' '.join(f'{h:6.0f}' for h in np.arange(-34,36,4)))
for n in range(n0,n1+1):
    tc=T0+n*P
    m=np.abs(t-tc)<1.5
    if m.sum()<30: continue
    tb,yb,nb=binned(t,y,tc-1.5,tc+1.5,1/6)
    row={round((a-tc)*24):b for a,b in zip(tb,yb)}
    print(f'n={n:4d} s{int(np.bincount(s[m]).argmax()):3d} '+' '.join((f'{row[h]*1e3:6.1f}' if h in row else '     .') for h in range(-34,36,4)))
    tb,yb,nb=binned(t,f-1,tc-1.5,tc+1.5,1/6)
    row={round((a-tc)*24):b for a,b in zip(tb,yb)}
    print(f'   raw       '+' '.join((f'{row[h]*1e3:6.1f}' if h in row else '     .') for h in range(-34,36,4)))
