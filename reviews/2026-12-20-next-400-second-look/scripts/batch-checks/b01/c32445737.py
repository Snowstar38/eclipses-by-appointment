import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
tic='32445737'
t,f,s,g=load(tic)
segs(t,s,g)
P=11.8673132; T0=3146.00620
a=astra(tic)
print('astra events:')
for e in a['events']: print('  ',e['n'],round(e['tc'],4),round(e['et']*1440,1),round(e['amp'],2),e['sector'],e['good'])
n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
for n in range(n0,n1+1):
    tn=T0+n*P
    if (np.abs(t-tn)<1.0).sum()>20:
        show(t,f,tn-0.6,1.6,binmin=120,label=f'n={n}',s=s)
