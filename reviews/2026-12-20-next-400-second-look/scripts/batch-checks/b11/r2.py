import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from raw import show
from pgram import dft
t,f,s,g=load('11','260895135');seg=s*100+g
secinfo(t,s,seg)
for sec in np.unique(s):
    i=s==sec;tb,fb=binned(t[i],f[i],0.25)
    print(f's{sec} 6h bins ppt:',' '.join(f'{(b-1)*1e3:.0f}' for b in fb))
    y=f[i]/runmed(t[i],f[i],seg[i],3.0)-1
    fr=np.arange(0.2,6,0.002);a=dft(t[i]-t[i].mean(),y-y.mean(),fr);j=np.argmax(a);print('   peak',fr[j],'c/d P=',1/fr[j],'amp ppt',a[j]*1e3)
