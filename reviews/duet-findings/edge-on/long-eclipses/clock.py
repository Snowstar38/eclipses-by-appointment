"""One clock a star: the best-seen eclipse is looked for on every lap as far as Gaia's period error lets it stray, and the period that explains seen and empty laps is kept.
clock.py ev.csv place.csv out.csv"""
import sys,json,numpy as np,pandas as pd,eclfit as E,longfit as L,solve as S
from multiprocessing import Pool
S.FILES={}
for s in('plan.json','plan1.json'):
    for j in json.load(open(L.C+s)): S.FILES.setdefault(j[0],[]).append('%d-%d-%d'%tuple(j[3:6]))
def one(a):
    r,g=a;D=S.light(r);o=E.q.loc[r];P0=o.period;sP=o.period_error if o.period_error==o.period_error else 2e-3*P0;sP=max(sP,1e-5*P0);m=g.sort_values(['ok','sn'],ascending=False).iloc[0];wd,ing,dep=m.w_h/24,min(max(m.ing,.05),.49),m.ppt;G=[]
    for f,T,y,A in D:
        n0=int(np.floor((T[0]-m.t)/(P0+4*sP)-1));n1=int(np.ceil((T[-1]-m.t)/(P0-4*sP)+1));H=[]
        for n in range(min(n0,n1),max(n0,n1)+1):
            if n==0: continue
            c=m.t+n*P0;R=4.5*sP*abs(n)+.15
            if R>.45*P0: R=.45*P0
            a_,b_=max(c-R,T[0]+.1*wd),min(c+R,T[-1]-.1*wd)
            if b_>a_:
                for tc in np.arange(a_,b_+1e-6,max(.08*wd,.02)):
                    v=S.look([(f,T,y,A)],tc,wd,ing)
                    if v: H.append((n,tc,v[0],v[1]))
        if not H: continue
        H=np.array(H);z=H[:,2]/np.hypot(H[:,3],.02*dep);k=(H[:,2]>.55*dep)&(H[:,2]<1.5*dep)&(z>6)
        while k.any():
            i=np.where(k,z,-1).argmax();x=None
            try: x=E.one((r,f,H[i,1]-E.L_delay(H[i,1],r,E.frame(f)[4]),wd*24))
            except Exception: pass
            if x and .7<x['w_h']/m.w_h<1.4 and .6<x['ppt']/dep<1.6 and min(x['left'],x['right'])>4: G.append((H[i,0],x['t'],max(x['te'],.002),x['ppt'],x['w_h'],f))
            k&=np.abs(H[:,1]-H[i,1])>1.2*wd
    # trial periods from every repeat
    tr={};res=[]
    for n,t,te,d,w,f in G:
        for dn in range(-40,41):
            N=n+dn
            if N==0 or (t-m.t)/N<=0: continue
            P=(t-m.t)/N
            if abs(P-P0)<4.5*sP+.02*wd/abs(N)*0: tr[round(P,6)]=1
    for P in tr:
        z=[];hit=0
        for n,t,te,d,w,f in G:
            x=(t-m.t)/P;dx=(x-round(x))*P
            if abs(dx)<max(.03*wd,.03)+3*te: hit+=1;z.append(dx)
        emp=0;cov=0;lo=min(x[1][0] for x in D);hi=max(x[1][-1] for x in D)
        for n in range(int(np.ceil((lo-m.t)/P)),int(np.floor((hi-m.t)/P))+1):
            b=S.look(D,m.t+n*P,wd,ing)
            if b and b[1]<.17*dep:
                cov+=1
                if b[0]<.45*dep: emp+=1
        res.append((hit-2*emp-.05*np.abs((P-P0)/sP),P,hit,emp,cov,(P-P0)/sP))
    res.sort(reverse=True);out=dict(row=r,t=m.t,te=m.te,w_h=m.w_h,ing=m.ing,ppt=dep,side=m.side,found=len(G),n_used=1)
    if res and res[0][0]>0:
        # refine on the times
        P=res[0][1];T=[m.t];N=[0];W=[1/max(m.te,.003)**2]
        for n,t,te,d,w,f in G:
            x=(t-m.t)/P
            if abs(x-round(x))*P<max(.03*wd,.03)+3*te: T.append(t);N.append(round(x));W.append(1/max(te,.003)**2)
        T,N,W=map(np.array,(T,N,W));M=np.c_[np.ones(len(T)),N];C=np.linalg.inv((M.T*W)@M);c=C@((M.T*W)@T);rs=T-M@c;q=max(1,np.sqrt((W*rs**2).sum()/max(len(T)-2,1)) if len(T)>2 else 1);out.update(P=c[1],Pe=np.sqrt(C[1,1])*q*1.5,T0=c[0],rms_min=np.sqrt(np.mean(rs**2))*1440,n_used=len(T),empty=res[0][3],cov=res[0][4],z=res[0][5]);alt=[x for x in res if abs(x[1]-P)>.05*wd/max(1,np.abs(N).max())*3 and x[0]>res[0][0]-.9];out['rivals']=' '.join('%.3f'%x[1] for x in alt[:6]);out['times']=' '.join('%.3f'%x for x in sorted(T))
    return out
if __name__=='__main__':
    e=pd.read_csv(sys.argv[1]);p=pd.read_csv(sys.argv[2]);e=e.merge(p,on=['row','f'],how='left');e['ok']=(e.left>6)&(e.right>6);e=e.drop(columns=[c for c in('sn',) if c in e and False])
    if 'sn' not in e: e['sn']=e.ppt/e.rms
    with Pool(4) as q: R=q.map(one,list(e.groupby('row')),chunksize=1)
    d=pd.DataFrame(R);d.to_csv(sys.argv[3],index=False);print(len(d),d.P.notna().sum(),(d.rivals.fillna('')!='').sum())
