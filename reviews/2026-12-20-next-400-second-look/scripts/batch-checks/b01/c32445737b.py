import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b01')
from lib import *
tic='32445737'
t,f,s,g=load(tic)
P=11.8673132; T0=3146.00620
key=s*100+g
for k in np.unique(key):
    i=np.where(key==k)[0]
    tt=t[i]; ff=f[i]
    # 2-hour median bins across the whole segment
    nb=int(np.ceil((tt[-1]-tt[0])/(3/24)))
    idx=((tt-tt[0])/(3/24)).astype(int)
    med=np.median(ff)
    row=[]
    for b in range(nb):
        m=idx==b
        if m.any():
            tb=tt[0]+(b+0.5)*3/24
            ph=((tb-T0)/P)%1
            row.append(f"{tb:.2f}[{ph:.2f}]:{(np.median(ff[m])/med-1)*1e3:.0f}")
    print(f"s{k//100} g{k%100}:"," ".join(row)); print()
