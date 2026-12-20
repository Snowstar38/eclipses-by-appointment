import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
tic='90640204'
t,f,s,g=load(tic); yc=np.load('/home/user/work/agent_out/b07/906_yc.npy')
P=17.354737; T0=4067.60076
# primaries with new P
late=s>=99
tx,ty=template(t[late],yc[late],P,T0,0.6,nb=72); ty=ty-np.median(ty[np.abs(tx)>0.45])
ns=[];tc=[];et=[]
for n in (-99,-57,-1,1,2,3,4):
    r=time_event(t,yc,T0+n*P,tx,ty,0.9,0.05)
    ns.append(n);tc.append(T0+n*P+r['dt']);et.append(max(r['et'],0.5/1440))
    print('prim n=%d dt=%+.2f +-%.2f min amp %.3f'%(n,r['dt']*1440,r['et']*1440,r['amp']))
ns=np.array(ns,float);tc=np.array(tc);et=np.array(et);w=1/et**2
A=np.vstack([np.ones_like(ns),ns]).T; cov=np.linalg.inv(A.T@(A*w[:,None])); c=cov@(A.T@(w*tc)); res=(tc-A@c)*1440
print('line: T0=%.5f P=%.7f +- %.7f chi2=%.1f dof=%d rms=%.2f min'%(c[0],c[1],math.sqrt(cov[1,1]),(w*(res/1440)**2).sum(),len(ns)-2,np.sqrt(np.mean(res**2))),'res',np.round(res,2))
T0,P=c
# secondary template from s100,s101 full events
sm=(s==100)|(s==101)|(s==38)
sx,sy=template(t[s==101],yc[s==101],P,T0+0.4575*P,0.6,nb=48); sy=sy-np.median(sy[np.abs(sx)>0.48])
print('sec template h:ppt',' '.join('%.1f:%.1f'%(a*24,b*1e3) for a,b in zip(sx[::2],sy[::2])))
for n in (-100,-99,-57,0,2):
    r=time_event(t,yc,T0+(n+0.4575)*P,sx,sy,0.9,0.08)
    print('sec n=%d s? dt=%+.2f +-%.2f min amp %.3f -> phase %.5f'%(n,r['dt']*1440,r['et']*1440,r['amp'],0.4575+r['dt']/P))
