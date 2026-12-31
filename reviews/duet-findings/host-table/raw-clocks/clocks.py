"""Every candidate clock of mend.py timed eclipse by eclipse (up to 14, spread over the sectors) with a free trapezoid; the straight line through the times, its scatter, and rival periods that keep time as well.
python3 clocks.py (4 min) -> clocks.csv in the cache; then table.py"""
import mend as M,sys,numpy as np,pandas as pd,pickle;from mend import *
from events import tt
M.FULL=True
L=pickle.load(open(C+'mend.pkl','rb'));q0=pd.read_csv(C+'mend.csv').set_index('row')
def events(r,P,c,D,cap=14):
    E=[]
    for s,t,y,ok in L[r]:
        n=np.arange(int((t[0]-c)/P)-1,int((t[-1]-c)/P)+2)
        for k in n:
            x=c+k*P
            if t[0]+D<x<t[-1]-D and (ok&(abs(t-x)<.6*D+.02)).sum()>=.7*(1.2*D+.04)*48 and (ok&(t<x-.7*D)&(t>x-1.6*D-.25)).sum()>4 and (ok&(t>x+.7*D)&(t<x+1.6*D+.25)).sum()>4: E.append((k,s,x))
    if len(E)>cap:   # spread over sectors
        g={};[g.setdefault(e[1],[]).append(e) for e in E];o=[];m=0
        while len(o)<cap: o+=[v[m] for v in g.values() if len(v)>m];m+=1
        E=sorted(o[:cap])
    O=[]
    for k,s,x in E:
        t,y,ok=next(z[1:] for z in L[r] if z[0]==s)
        try: z=tt(t,y,ok,x,D,srch=min(.12,.7*D+.02))
        except Exception: z=None
        if z: O.append((k,s,z[0],max(z[1],.0015),z[2]))
    return O
def line(E):
    k=np.array([e[0] for e in E]);t=np.array([e[2] for e in E]);w=1/np.array([e[3] for e in E]);A=np.c_[np.ones(len(k)),k]
    for _ in range(3): x,*_=np.linalg.lstsq(A*w[:,None],t*w,rcond=None);res=t-A@x;w2=1/np.maximum(1,abs(res*w)/3);w=1/np.array([e[3] for e in E])*np.sqrt(w2)
    cv=np.linalg.pinv((A*w[:,None]).T@(A*w[:,None]));return x[0],x[1],np.sqrt(cv[1,1]),1.48*np.median(abs(res))*1440,abs(res).max()*1440,res
def go(r):
    z=solve((r,L[r]))
    if z is None: return None
    r,P0,ref,D,base,O=z;S=[]
    for x in O:
        if x[3]<.85*x[4] or x[4]<3: continue
        E=events(r,x[1],x[2],D)
        E=[e for e in E if e[4]>.3*ref]
        if len(E)<3: continue
        T,P,eP,rms,mx,res=line(E);S.append((rms,P,eP,T,mx,f'{x[3]}/{x[4]}',round(x[0]),E))
    if not S: return r,P0,f'{base[1]}/{base[2]}',None
    S.sort(key=lambda v:-v[6]*(1 if v[0]<15 else .3));return r,P0,f'{base[1]}/{base[2]}',S
if __name__=='__main__':
    f=lambda h:tuple(map(int,h.split('/')))
    x=q0.reset_index();h=lambda c:x[c].map(lambda v:(lambda a,b:a/max(b,1))(*f(v)));n=x.hit1.map(lambda v:f(v)[1]);rows=list(x.row[(h('hit1')>=.85)&(n>=3)&((h('hit0')<=.9)|((x.gain>.1*x.s1)&(x.gain>60)))]);print(len(rows))
    with Pool(4) as p: R=[x for x in p.imap_unordered(go,rows,chunksize=1) if x]
    pickle.dump(R,open(C+'clocks.pkl','wb'))
    tab=pd.read_csv(M.K+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');O=[]
    for r,P0,h0,S in R:
        if not S: continue
        v=S[0];riv=[x for x in S[1:] if x[0]<3*v[0]+4 and x[6]>.5*v[6] and abs(x[1]/v[1]-round(x[1]/v[1]))>1e-4];E=v[7];o=[e[4] for e in E if e[0]%2];a=[e[4] for e in E if not e[0]%2]
        O.append((r,tab.confidence[r],tab.eclipse_period_d[r],P0,h0,v[1],v[2],v[3],v[0],v[4],v[5],len(E),len({e[1] for e in E}),len(riv),' '.join('%.4f'%x[1] for x in riv[:3]),np.median(o) if o else np.nan,np.median(a) if a else np.nan,tab.primary_depth_ppt[r],tab.secondary_depth_ppt[r],round(max(abs(e[2]-v[3]-e[0]*v[1]) for e in E)*1440)))
    d=pd.DataFrame(O,columns='row conf table P0 hit0 P eP T rms max hit nt ns rivals rival odd even dep dep2 mx'.split());d['ratio']=d.P/d.table;d.to_csv(C+'clocks.csv',index=False);print(len(R),len(d))
