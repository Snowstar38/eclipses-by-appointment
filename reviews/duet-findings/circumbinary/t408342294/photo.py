"""The smaller body's orbit from the light itself: three dips, and every other watched hour that its orbit says it crossed -> photo.csv, photo-output.txt.   python3 photo.py"""
import orbits as OB;from orbits import *
from pair import lm
D3=[]
for s,tc,f in((43,2474.74,1.19),(59,2914.96,1.44),(70,3231.0,1.)):
    t,y,c,bg,xy,_=light(s,10.);y=y/np.median(y);sg=1.48*np.median(abs(np.diff(y,2)))/6**.5*f;i=(abs(t-tc)<.45)&(abs(fo(t))>.13)&(abs(fo(t,PS))>.13);t,y=t[i],y[i];D3.append((t,y,np.linalg.qr(np.c_[np.ones(len(t)),t-tc,(t-tc)**2])[0],sg))
TD=np.concatenate([d[0] for d in D3])
fn=os.path.expanduser('~/.cache/duet-tipping/t408-flat.npy')
if not os.path.exists(fn):
    Q=[]
    for s in S:
        t,y,c,bg,xy,_=light(s,30.);ok,z=flat(t,y/np.median(y));ok&=bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.01*np.median(y);n=1.48*np.median(abs(np.diff(z[ok])))/2**.5
        ed=np.r_[t[0],t[1:][np.diff(t)>.3],t[:-1][np.diff(t)>.3],t[-1]];ok&=np.abs(t[:,None]-ed[None]).min(1)>.35;Q.append(np.c_[t,z-1,np.full(len(t),max(n,1.3e-4)*1.5)][ok])
    np.save(fn,np.concatenate(Q))
FL=np.load(fn);FL=FL[(abs(FL[:,0]-2474.74)>.4)&(abs(FL[:,0]-2914.96)>.4)&(abs(FL[:,0]-3231.0)>.4)&(abs(FL[:,0]-2928.25)>.4)]
def model(p,T):
    P_,ec,es,ci,Om,T_,k=p;e=np.hypot(ec,es);s_=state(mm,inn,[(P_,e,np.arctan2(es,ec),np.arccos(np.clip(ci,-1,1)),Om,T_)]);return s_,light_of(mm,s_,T,np.full(len(T),1/144.),np.r_[R,k*R[0]],L2,u)
def resid_(p,parts=False):
    if np.hypot(p[1],p[2])>.45 or not .02<p[6]<.09: return np.full(len(TD)+60,99.)
    s_=state(mm,inn,[(p[0],np.hypot(p[1],p[2]),np.arctan2(p[2],p[1]),np.arccos(np.clip(p[3],-1,1)),p[4],p[5])]);X=crossings(mm,s_,1815.,3664.);r=[]
    f=light_of(mm,s_,TD,np.full(len(TD),1/144.),np.r_[R,p[6]*R[0]],L2,u);a=0
    for t,y,B,sg in D3: q=y/f[a:a+len(t)];r.append((q-B@(B.T@q))/sg);a+=len(t)
    ex=np.zeros(60);n=0;info=[]
    for x in X:
        g=x[1]/R[0]
        if g>1+p[6] or min(abs(x[0]-t) for t in EV[:,0])<.25: continue
        w=.75*np.sqrt((1+p[6])**2-g*g)*R[0]/x[2]+.02;i=abs(FL[:,0]-x[0])<w
        if i.sum()<3: info.append((x[0],g,x[2],0,0));continue
        h=light_of(mm,s_,FL[i,0],np.full(i.sum(),1/48.),np.r_[R,p[6]*R[0]],L2,u)-1;o=abs(h)<.02;z=(((FL[i,1]-h)**2-FL[i,1]**2)/FL[i,2]**2)[o].sum();info.append((x[0],g,x[2],i.sum(),z))
        if n<60: ex[n]=np.sqrt(max(z,0));n+=1
    r=np.concatenate(r+[ex]);return (r,info,X) if parts else r
ST=[2e-3,1e-3,1e-3,1e-4,1e-3,3e-3,3e-4]
def go(p):
    best=None
    for _ in range(2): 
        try: q,c,C=lm(resid_,p,ST,[(1,0,.15),(2,0,.15)],25)
        except Exception as e: break
        if best is None or c<best[0]: best=(c,q,C);p=q
    return best
def score2(p):
    z=score(np.r_[p]);return z
def seed(a):
    lo,hi,sd=a;return de((lo,hi,sd))
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a,flush=True))
    J=[(a,a+.8,s) for a in list(np.arange(28.8,34.4,.8))+list(np.arange(62.4,67.2,.8)) for s in(1,2)]
    with ProcessPoolExecutor(4) as p:
        Z=sorted(p.map(seed,J));print(*('%.0f/%.2f'%(z[0],z[1]) for z in Z));Y=[y for y in p.map(go,[np.r_[z[1:],.046] for z in Z if z[0]<150]) if y]
    Y.sort(key=lambda y:y[0]);base=sum((((d[1]-d[2]@(d[2].T@d[1]))/d[3])**2).sum() for d in D3);say('three dips, no body: chi2 %.0f for %d points'%(base,len(TD)))
    import csv;w=csv.writer(open(H+'photo.csv','w'),lineterminator='\n');w.writerow('chi2 P ecosw esinw cosi node T_front k'.split())
    for c,q,C in Y: w.writerow([round(c,2)]+[round(float(x),6) for x in q])
    done=[]
    for c,q,C in Y:
        if any(abs(q[0]-d)<.15 for d in done): continue
        done.append(q[0]);r,info,X=resid_(q,True);a=0;v=[]
        for d in D3: v.append((r[a:a+len(d[0])]**2).sum());a+=len(d[0])
        say('chi2 %.1f (dips %s; empty hours %.1f)  P %.3f+-%.3f e %.3f w %.0f lean cosi %+.4f node %+.4f k %.4f = %.2f RJ'%(c,'/'.join('%.0f'%x for x in v),(r[-60:]**2).sum(),q[0],np.sqrt(C[0,0]),np.hypot(q[1],q[2]),np.degrees(np.arctan2(q[2],q[1])),q[3],q[4],q[6],q[6]*R[0]/RJ))
        say('    crossings elsewhere (BTJD:height:half-hours watched:chi2):',' '.join('%.2f:%.2f:%d:%.0f'%(x[0],x[1],x[3],x[4]) for x in info))
    open(H+'photo-output.txt','w').write('\n'.join(L)+'\n')
