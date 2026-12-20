import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='372102262'
t,f,s,g=load('12',tic);seg=s*100+g
P=18.338348;T0=3011.75576
def trap(x,tc,T14=0.98,tau=0.105):
    a=np.abs(x-tc);return np.clip((T14/2-a)/tau,0,1)
# scan secondary phase: for each trial phase, joint fit of depth (common) with per-event cubic baselines within +-2.2 d
n0=int(np.floor((t.min()-T0)/P))-1;n1=int(np.ceil((t.max()-T0)/P))+1
def scan(phases,sel=None,npoly=2,half=2.0):
    out=[]
    for php in phases:
        num=0;den=0;pieces=[]
        for n in range(n0,n1+1):
            tc=T0+(n+php)*P;m=np.abs(t-tc)<half
            if m.sum()<60: continue
            sg=np.bincount(seg[m]).argmax();m&=seg==sg
            # exclude primary eclipse points
            m&=np.abs(wrap((t-T0)/P))*P>0.62
            if sel is not None and s[m][0] not in sel: continue
            x=t[m];yv=f[m]-1
            if ((np.abs(x-tc)<0.45).sum()<30) or ((x<tc-0.6).sum()<15) or ((x>tc+0.6).sum()<15): continue
            B=np.vstack([(x-tc)**k for k in range(npoly+1)]).T
            mm=trap(x,tc)
            # project out baseline
            Q,_=np.linalg.qr(B);mr=mm-Q@(Q.T@mm);yr=yv-Q@(Q.T@yv)
            num+=(mr*yr).sum();den+=(mr*mr).sum();pieces.append((n,s[m][0],-(mr*yr).sum()/(mr*mr).sum(),yr,mr))
        d=-num/den
        # noise from residual
        rr=np.concatenate([p[3]+d*p[4] for p in pieces]);sg_=mad(rr)
        out.append((php,d*1e3,sg_/np.sqrt(den)*1e3,len(pieces),pieces))
    return out
ph=np.arange(0.05,0.95,0.01)
o=scan(ph)
print('phase scan depth ppt (S/N):')
print(' '.join(f'{a:.2f}:{b:+.2f}({b/c:+.1f})' for a,b,c,d,e in o))
best=max(o,key=lambda r:r[1]/r[2]);print('best',best[:4])
fine=scan(np.arange(best[0]-0.03,best[0]+0.0301,0.002))
print(' '.join(f'{a:.3f}:{b:+.2f}({b/c:+.1f})' for a,b,c,d,e in fine))
bf=max(fine,key=lambda r:r[1]/r[2]);print('best fine',bf[:4])
for n,sec,d,yr,mr in bf[4]: print(f'   n={n} s{sec} depth {d*1e3:+.2f} +- {mad(yr)/np.sqrt((mr*mr).sum())*1e3:.2f}')
# per-epoch group phase
for grp in ((10,11),(36,37,38),(63,65),(90,)):
    fo=scan(np.arange(bf[0]-0.04,bf[0]+0.0401,0.002),sel=grp)
    if not fo or fo[0][3]==0: continue
    b2=max(fo,key=lambda r:r[1]/r[2])
    # 1-sigma range in phase: where S/N^2 drops by 1
    sn=np.array([r[1]/r[2] for r in fo]);pp=np.array([r[0] for r in fo]);ok=sn**2>sn.max()**2-1
    print(grp,'best phase',round(b2[0],4),'depth',round(b2[1],2),'S/N',round(b2[1]/b2[2],1),'n events',b2[3],'phase range 1sig',pp[ok].min().round(4),pp[ok].max().round(4))
