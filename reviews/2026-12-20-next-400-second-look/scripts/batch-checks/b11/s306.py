import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
t,f,s,g=load('12','30684040');seg=s*100+g
secinfo(t,s,g)
y=f/runmed(t,f,seg,0.6)-1
sig=mad(y);print('sig',sig*1e3)
# list all dips: runs below -3 sig for >=4 points
low=y<-3*sig
i=0;N=len(t);dips=[]
while i<N:
    if low[i]:
        j=i
        while j+1<N and (low[j+1] or (j+2<N and low[j+2])) and t[j+1]-t[j]<0.05: j+=1
        if j-i+1>=4:
            k=i+np.argmin(y[i:j+1]);dips.append((t[i:j+1].mean(),y[i:j+1].min()*1e3,(t[j]-t[i])*24+1/6,s[i]))
        i=j+1
    else: i+=1
for d in dips: print(f'{d[0]:.3f} {d[1]:.1f}ppt {d[2]:.1f}h s{d[3]}')
