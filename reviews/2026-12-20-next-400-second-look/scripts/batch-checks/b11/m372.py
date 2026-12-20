import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='372102262'
j=json.load(open('/home/user/work/out/json/%s.json'%tic));P=j['P'];T0=j['T0'];print(P,T0,j['secondary'])
t,f,s,g=load('12',tic);seg=s*100+g
secinfo(t,s,seg)
# raw look at each primary event: flux normalised by segment median, binned to 1 h
n0=int(np.floor((t.min()-T0)/P));n1=int(np.ceil((t.max()-T0)/P))
for n in range(n0,n1+1):
    tc=T0+n*P;m=np.abs(t-tc)<1.6
    if m.sum()<30: continue
    tb,fb=binned(t[m],f[m],1/12.)
    print(f'n={n} s{s[m][0]} tc={tc:.3f}:',' '.join(f'{(a-tc)*24:+.0f}:{(b-1)*1e3:.1f}' for a,b in zip(tb,fb)))
