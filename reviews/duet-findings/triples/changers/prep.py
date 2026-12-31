"""Folded eclipses by sector for fit3.py -> light-ROW.json in the cache; light.json.gz holds them all.   python3 prep.py ROW[:phase of the second eclipse][:length, h] ...   (needs history.py fetch)"""
import sys,os,json,numpy as np,history as ev,depth as D
from depth import H,C as CACHE
def one(a):
    p=a.split(':');row=p[0];ph2=float(p[1]) if len(p)>1 and p[1] else None;P,T0=D.q.Puse[row],D.q['T0'][row];T=float(p[2]) if len(p)>2 else D.q['T14'][row];T=T if T==T else 2.4*P**.33;h=T/48;L=ev.sect(row);F=np.median([np.median(f) for _,t,f,_ in L]);W=[]
    # refine P,T0 from the main eclipses' folded middles
    for it in range(3):
        W=[];X=[]
        for s,t,f,_ in L:
            f=f/F;dt=np.median(np.diff(t))
            for k,p0 in ((0,0.),(1,ph2)):
                if p0 is None: continue
                n=np.arange(np.floor((t[0]-T0)/P-p0),np.ceil((t[-1]-T0)/P-p0)+1);Z=[];C=[];H=min(2.6*h+.05,.3*P)
                for m in n:
                    tc=T0+(m+p0)*P;d=t-tc;i=abs(d)<H;o=i&(abs(d)>1.35*h)
                    if (o&(d<0)).sum()<3 or (o&(d>0)).sum()<3 or (abs(d)<1.2*h).sum()<1.6*h/dt: continue
                    c=np.polyfit(d[o],f[o],1);Z.append((d[i],1+(f[i]-np.polyval(c,d[i]))));C.append(m)
                if not Z: continue
                x=np.concatenate([z[0] for z in Z]);y=np.concatenate([z[1] for z in Z]);b=max(dt*1.001,H/14);g=np.floor(x/b).astype(int);u=np.unique(g);sg=1.48*np.median(abs(np.diff(y[np.abs(x)>1.35*h])))/2**.5
                bx=np.array([x[g==v].mean() for v in u]);by=np.array([np.median(y[g==v]) if (g==v).sum()>4 else y[g==v].mean() for v in u]);be=np.array([max(sg*1.15/np.sqrt((g==v).sum()),1.25*np.std(y[g==v])/np.sqrt((g==v).sum()) if (g==v).sum()>2 else sg,2e-4) for v in u]);mid=T0+(round(np.median(C))+p0)*P
                # middle: shift of a mirrored profile / matched trapezoid
                G=np.linspace(-.8*h,.8*h,41);best=(1e99,)
                for hh in h*np.array([.6,.8,1.,1.2]):
                    for sl in (.25,.6,1.):
                        for u0 in G:
                            m=-np.clip((hh-abs(bx-u0))/(hh*sl),0,1);A=np.c_[m,np.ones(len(bx))]/be[:,None];q,res,*_=np.linalg.lstsq(A,(by-1)/be,rcond=None);r=(by-1)/be-A@q;c=r@r
                            if c<best[0]: best=(c,u0,q[0],hh,1/np.sqrt(A[:,0]@A[:,0]),sl)
                c,u0,dep,hh,ed,sl=best;ed=ed*max(1,np.sqrt(c/len(bx)));et=ed/max(dep,1e-4)*hh*sl*.7
                et=np.hypot(et,.02*h)
                if dep<3*ed: et=1.
                cc=abs(bx-u0)<max(.3*h,.6*b);wc=1/be[cc]**2;dep=(wc*(1-by[cc])).sum()/wc.sum()-(q[1]*0)
                W.append(dict(s=int(s),k=k,t=(mid+bx).tolist(),y=by.tolist(),e=be.tolist(),tc=mid+u0,etc=float(min(max(et,.002),1.)),dep=float(max(dep,0)),edep=float(ed),n=len(Z)))
                if k==0 and dep>5*ed: X.append((round((mid-T0)/P),mid+u0,et))
        if it<2 and len(X)>1 and np.ptp([v[0] for v in X])>20: X=np.array(X);c=np.polyfit(X[:,0],X[:,1],1,w=1/np.hypot(X[:,2],.003));P,T0=c[0],c[1]
    Z_=dict(P=P,T0=T0,ph=ph2 if ph2 is not None else .5,ex=float(10/1440),win=W);json.dump(Z_,open(f'{CACHE}light-{row}.json','w'));print(row,f'P {P:.6f} T0 {T0:.4f}',len(W),'windows',sum(len(w["t"]) for w in W),'points')
    for w in W: print('   s%d k%d n%d %6.1f +- %.1f ppt  o-c %+6.1f +- %.1f min'%(w['s'],w['k'],w['n'],1e3*w['dep'],1e3*w['edep'],1440*((w['tc']-T0-(0 if w['k']==0 else ph2)*P+P/2)%P-P/2),1440*w['etc']))
for a in sys.argv[1:]: one(a)
