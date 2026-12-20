import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from pgram import dft
t,f,s,g=load('11','215301435');seg=s*100+g
P=18.3957953;T0=3084.21805
ecl=(np.abs(wrap((t-T0)/P))*P<0.25)|(np.abs(wrap((t-T0)/P-0.4145))*P<0.25)
for sec in np.unique(s):
    i=(s==sec)&~ecl;tt=t[i];yy=f[i]-np.mean(f[i])
    fr=np.arange(0.08,4,0.002);a=dft(tt-tt.mean(),yy,fr)
    top=[];aa=a.copy()
    for k in range(4):
        j=int(np.argmax(aa));top.append((fr[j],aa[j]));aa[np.abs(fr-fr[j])<0.08]=0
    print(f's{sec} out-of-eclipse rms {np.std(yy)*1e3:.1f} ppt:',' '.join(f'P={1/a_:.2f}d:{b*1e3:.1f}ppt' for a_,b in top))
