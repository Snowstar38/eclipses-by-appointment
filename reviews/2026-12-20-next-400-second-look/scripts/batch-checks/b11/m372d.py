import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='372102262'
t,f,s,g=load('12',tic);seg=s*100+g
P=18.338348;T0=3011.75576
def trap(x,tc,T14=0.98,tau=0.105):
    a=np.abs(x-tc);return np.clip((T14/2-a)/tau,0,1)
n0=int(np.floor((t.min()-T0)/P))-1;n1=int(np.ceil((t.max()-T0)/P))+1
rows=[]
for php,lab in ((0.394,'sec'),(0.0,'prim')):
  for npoly in (2,3):
    print(lab,'npoly',npoly)
    for n in range(n0,n1+1):
        tc0=T0+(n+php)*P;m=np.abs(t-tc0)<2.0
        if m.sum()<60: continue
        sg=np.bincount(seg[m]).argmax();m&=seg==sg
        if lab=='sec': m&=np.abs(wrap((t-T0)/P))*P>0.62
        x=t[m];yv=f[m]-1
        if ((np.abs(x-tc0)<0.45).sum()<30) or ((x<tc0-0.6).sum()<15) or ((x>tc0+0.6).sum()<15): continue
        grid=np.arange(-0.2,0.2001,0.004);chi=[];dep=[]
        for d in grid:
            B=np.vstack([(x-tc0)**k for k in range(npoly+1)]+[trap(x,tc0+d)]).T
            cf,*_=np.linalg.lstsq(B,yv,rcond=None);chi.append(((yv-B@cf)**2).sum());dep.append(-cf[-1])
        chi=np.array(chi);j=np.argmin(chi);s2=chi[j]/(len(x)-npoly-3)
        ok=chi<chi[j]+s2;err=(grid[ok].max()-grid[ok].min())/2
        # correlated-noise inflation: residual autocorrelation -> use binned residual scatter
        B=np.vstack([(x-tc0)**k for k in range(npoly+1)]+[trap(x,tc0+grid[j])]).T;cf,*_=np.linalg.lstsq(B,yv,rcond=None);r=yv-B@cf
        tb,rb=binned(x,r,0.125);infl=max(1,np.std(rb)/(np.std(r)/np.sqrt(len(r)/len(rb))))
        print(f'  n={n} s{s[m][0]} tc={tc0+grid[j]:.4f} dt={grid[j]*24:+.2f}+-{err*24:.2f} h (x{infl:.1f} red) depth {dep[j]*1e3:.2f} ppt  phase {((tc0+grid[j]-T0)/P)%1:.5f}+-{err/P:.5f}')
        rows.append((lab,npoly,n,s[m][0],grid[j]*24,err*24*infl))
for lab in ('sec',):
  for npoly in (2,3):
    r=np.array([(a[2],a[4],a[5]) for a in rows if a[0]==lab and a[1]==npoly])
    w=1/np.maximum(r[:,2],0.3)**2;A=np.vstack([np.ones(len(r)),r[:,0]]).T
    cov=np.linalg.inv(A.T@(A*w[:,None]));cf=cov@(A.T@(w*r[:,1]))
    print(lab,'npoly',npoly,f'trend of secondary centre: {cf[1]*100:+.2f}+-{np.sqrt(cov[1,1])*100:.2f} h per 100 cycles; mean offset {cf[0]:+.2f} h; chi2 const {(w*(r[:,1]-np.average(r[:,1],weights=w))**2).sum():.1f} chi2 line {(w*(r[:,1]-A@cf)**2).sum():.1f} n={len(r)}')
