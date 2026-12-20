import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
from pgram import dft
import csv
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
tic='419196489';Pg=float(O[tic]['period']);forb=1/Pg
t,f,s,g=load('11',tic);seg=s*100+g
secinfo(t,s,seg)
y=f/runmed(t,f,seg,1.5)-1
for sec in np.unique(s):
    i=s==sec;tt=t[i];yy=y[i]-y[i].mean()
    # fine frequency of the main peak
    fr=np.arange(4.55,4.75,0.0005);a=dft(tt-tt.mean(),yy,fr);j=np.argmax(a)
    # error estimate: sigma_f = sqrt(6)/pi * sig/(A*T*sqrt(N))
    sigf=np.sqrt(6)/np.pi*mad(yy)/(a[j]*np.ptp(tt)*np.sqrt(len(tt)))
    print(f's{sec}: peak {fr[j]:.4f}+-{sigf:.4f} c/d amp {a[j]*1e3:.2f} ppt; 9*forb={9*forb:.4f}; ratio {fr[j]/forb:.3f}')
    for lo,hi in ((1.9,2.25),(1.4,1.7),(2.45,2.75),(0.9,1.2),(3.0,3.2),(3.5,3.7),(4.0,4.3),(5.0,5.3)):
        fr=np.arange(lo,hi,0.0005);a=dft(tt-tt.mean(),yy,fr);j=np.argmax(a)
        print(f'     {fr[j]:.4f} c/d = {fr[j]/forb:.3f} forb amp {a[j]*1e3:.2f}')
    # harmonic fit at Gaia orbit
    ph=(tt-3490.10241)/Pg
    cols=[np.ones(len(tt))]
    for k in range(1,15): cols+=[np.cos(2*np.pi*k*ph),np.sin(2*np.pi*k*ph)]
    A=np.vstack(cols).T;cf,*_=np.linalg.lstsq(A,yy,rcond=None)
    amp=[np.hypot(cf[2*k-1],cf[2*k])*1e3 for k in range(1,15)];pha=[np.degrees(np.arctan2(cf[2*k],cf[2*k-1])) for k in range(1,15)]
    print('   harmonic amps ppt:',' '.join(f'{k}:{a_:.2f}' for k,a_ in enumerate(amp,1)))
    print('   harmonic phase deg:',' '.join(f'{k}:{p:.0f}' for k,p in enumerate(pha,1)))
# phase coherence of N=9 between the sectors as function of trial P
for Ptry in (Pg-0.000163*2,Pg-0.000163,Pg,Pg+0.000163,Pg+2*0.000163):
    res=[]
    for sec in np.unique(s):
        i=s==sec;tt=t[i];yy=y[i]-y[i].mean();ph=(tt-3490.10241)/Ptry*9
        A=np.vstack([np.cos(2*np.pi*ph),np.sin(2*np.pi*ph)]).T;cf,*_=np.linalg.lstsq(A,yy,rcond=None)
        res.append((np.hypot(*cf)*1e3,np.degrees(np.arctan2(cf[1],cf[0]))))
    print(f'P={Ptry:.6f}:',res)
