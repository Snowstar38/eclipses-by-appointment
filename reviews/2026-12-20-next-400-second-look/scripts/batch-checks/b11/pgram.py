import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from lib import *
import csv
Q={r['tic']:r for r in csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig'))}
O={r['tic']:r for r in csv.DictReader(open(ROOT+'/orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
def dft(t,y,freqs):
    out=np.empty(len(freqs))
    for i in range(0,len(freqs),256):
        fr=freqs[i:i+256];arg=2*np.pi*np.outer(fr,t)
        c=(np.cos(arg)*y).sum(1);s_=(np.sin(arg)*y).sum(1)
        out[i:i+256]=2*np.hypot(c,s_)/len(t)
    return out
for tic in sys.argv[1:]:
    t,f,s,g=load(Q[tic]['batch'],tic);seg=s*100+g;Pg=float(O[tic]['period'])
    y=f/runmed(t,f,seg,min(0.5,0.25*Pg))-1
    y=np.clip(y,-5*mad(y),5*mad(y))
    print('TIC',tic,'Pg',Pg,'resid sig',mad(y)*1e3)
    for sec in np.unique(s):
        i=s==sec;cad=np.median(np.diff(t[i]));fmax=min(0.5/cad,72)
        fr=np.arange(1.0,fmax,0.25/np.ptp(t[i]))
        a=dft(t[i]-t[i].mean(),y[i]-y[i].mean(),fr)
        top=[]
        aa=a.copy()
        for k in range(5):
            j=int(np.argmax(aa));top.append((fr[j],aa[j]));aa[np.abs(fr-fr[j])<0.3]=0
        print(f'  s{sec} cad {cad*1440:.0f}m noise {np.median(a)*1e3:.2f}ppt: '+' '.join(f'{fq:.3f}c/d(P={24/fq:.2f}h,{fq*Pg:.2f}forb):{am*1e3:.2f}ppt' for fq,am in top))
