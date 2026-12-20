import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='215301435'
t,f,s,g=load('11',tic);seg=s*100+g
secinfo(t,s,seg)
P=18.3957953;T0=3084.21805
def trapz(x,tc,T14,fin):
    return SL.trap(x-tc,T14,fin)
n0=int(np.floor((t.min()-T0)/P))-1;n1=int(np.ceil((t.max()-T0)/P))+1
for php,lab in ((0.0,'PRIM'),(0.4145,'SEC')):
    print(lab)
    for n in range(n0,n1+1):
        tc0=T0+(n+php)*P;m=np.abs(t-tc0)<0.55
        if m.sum()<25: continue
        x=t[m];yv=f[m]-1
        if (np.abs(x-tc0)<0.1).sum()<4: continue
        best=(np.inf,)
        for npoly in (1,2,3):
          for T14 in np.array([5.5,6.0,6.5,7.0,7.5])/24:
            for fin in (0.05,0.25,0.45):
                for d in np.arange(-0.03,0.0301,0.003):
                    B=np.vstack([(x-tc0)**k for k in range(npoly+1)]+[trapz(x,tc0+d,T14,fin)]).T
                    cf,res,rk,sv=np.linalg.lstsq(B,yv,rcond=None);chi=((yv-B@cf)**2).sum()
                    red=chi/(len(x)-npoly-2)
                    if npoly==2 and red<best[0]: best=(red,T14,fin,d,-cf[-1],npoly,np.sqrt(red*np.linalg.inv(B.T@B)[-1,-1]))
        # depth for each npoly at the best shape
        deps=[]
        for npoly in (1,2,3):
            B=np.vstack([(x-tc0)**k for k in range(npoly+1)]+[trapz(x,tc0+best[3],best[1],best[2])]).T
            cf,*_=np.linalg.lstsq(B,yv,rcond=None);deps.append(-cf[-1]*1e3)
        cov_in=(np.abs(x-tc0-best[3])<best[1]/2).sum();pre=(x<tc0-best[1]/2).sum();post=(x>tc0+best[1]/2).sum()
        print(f'  n={n} s{s[m][0]} seg{seg[m][0]} tc={tc0+best[3]:.4f} T14={best[1]*24:.1f}h fin={best[2]} depth(poly1/2/3)={deps[0]:.1f}/{deps[1]:.1f}/{deps[2]:.1f} +-{best[6]*1e3:.1f} ppt rms {np.sqrt(best[0])*1e3:.1f}; pts in/pre/post {cov_in}/{pre}/{post}; seg range {t[seg==seg[m][0]].min():.2f}-{t[seg==seg[m][0]].max():.2f}')
