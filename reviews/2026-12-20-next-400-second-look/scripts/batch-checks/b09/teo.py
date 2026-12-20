import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic=sys.argv[1]; P=float(sys.argv[2]); T0=float(sys.argv[3]); excl=float(sys.argv[4]) if len(sys.argv)>4 else 0.12
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,2.5)-1
ph=wrap((t-T0)/P)
ok=(np.abs(ph)>excl)&(np.abs(y)<5*mad(y))
tt=t[ok]; yy=y[ok]-np.mean(y[ok]); ss=s[ok]
# periodogram (LS, simple) over 0.2..6 c/d
def amp(freq,tt,yy):
    a=np.cos(2*np.pi*freq*tt); b=np.sin(2*np.pi*freq*tt)
    M=np.vstack([a,b,np.ones_like(tt)]).T
    c,*_=np.linalg.lstsq(M,yy,rcond=None)
    return math.hypot(c[0],c[1]), math.atan2(c[1],c[0])
freqs=np.arange(0.2,6.0,0.0005)
# global periodogram is aliased across gaps; do per-sector and average power
pw=np.zeros(len(freqs))
for sec in np.unique(ss):
    m=ss==sec
    t1=tt[m]-tt[m].mean(); y1=yy[m]
    C=np.cos(2*np.pi*np.outer(freqs,t1)); S=np.sin(2*np.pi*np.outer(freqs,t1))
    pw+=((C@y1)**2+(S@y1)**2)/ (len(t1)/2)**2
pw=np.sqrt(pw/len(np.unique(ss)))*1e3
order=np.argsort(pw)[::-1]
print('orbital freq',1/P,'c/d')
shown=[]
for j in order:
    if all(abs(freqs[j]-x)>0.03 for x in shown):
        shown.append(freqs[j]); print(f'  peak f={freqs[j]:.4f} c/d  amp~{pw[j]:.2f} ppt  f*P={freqs[j]*P:.3f}')
    if len(shown)>=8: break
print('noise level (median amp)',np.median(pw))
# harmonic fit per sector: amplitude and phase at N/P, phase referenced to T0
for N in range(1,16):
    row=[]
    for sec in np.unique(ss):
        m=ss==sec
        a,p=amp(N/P,tt[m]-T0,yy[m])
        row.append(f'{a*1e3:4.2f}@{np.degrees(p):5.0f}')
    a,p=amp(N/P,tt-T0,yy)
    print(f'N={N:2d} per-sector amp(ppt)@phase(deg): '+'  '.join(row)+f'   | all: {a*1e3:4.2f}@{np.degrees(p):5.0f}')
# fine scan around strongest peak using all sectors coherently
f0=shown[0]
fine=np.arange(f0-0.01,f0+0.01,0.00002)
A=[amp(fr,tt-T0,yy)[0] for fr in fine]
j=int(np.argmax(A)); print('coherent all-sector best f near top peak:',fine[j],'amp ppt',A[j]*1e3,'f*P',fine[j]*P)
