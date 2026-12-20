import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
import csv
from sl import SL
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
tic='419196489';Pg=float(O[tic]['period'])
o=O[tic];q=np.array([Pg,float(o['eccentricity']),np.deg2rad(float(o['arg_periastron'])),float(o['t_periastron'])+936.875])
print('Tperi BTJD',q[3],'conjA',SL.conj(q,'A'),'conjB',SL.conj(q,'B'))
t,f,s,g=load('11',tic);seg=s*100+g
y=f/runmed(t,f,seg,1.5)-1
for sec in np.unique(s):
    i=s==sec;tt=t[i];yy=y[i]-y[i].mean()
    Tp=q[3]+round((tt.mean()-q[3])/Pg)*Pg
    ph=(tt-Tp)/Pg
    cols=[np.ones(len(tt))]
    for k in range(1,12): cols+=[np.cos(2*np.pi*k*ph),np.sin(2*np.pi*k*ph)]
    A=np.vstack(cols).T;cf,*_=np.linalg.lstsq(A,yy,rcond=None)
    x=np.linspace(-0.5,0.5,51)
    rec=np.zeros_like(x);n9=np.zeros_like(x)
    for k in range(1,12):
        term=cf[2*k-1]*np.cos(2*np.pi*k*x)+cf[2*k]*np.sin(2*np.pi*k*x)
        if k==9: n9+=term
        elif k<=7: rec+=term
    print(f's{sec} heartbeat part (harmonics 1-7), phase from Gaia periastron (periastron epoch uncertain by {float(o["t_periastron_error"])/Pg:.3f} cycles + {abs(round((tt.mean()-q[3])/Pg))*float(o["period_error"])/Pg:.3f} from P):')
    print('   ',' '.join(f'{a:+.2f}:{b*1e3:.1f}' for a,b in zip(x,rec)))
    print('   p2p',np.ptp(rec)*1e3,'min at',x[np.argmin(rec)],'max at',x[np.argmax(rec)])
    r=yy-A@cf;print('   resid scatter',mad(r)*1e3)
