"""The 378 stars of eclipsers.csv with one eclipse, or one of each kind: does the known eclipse come again, with its own shape, inside the dates Gaia's period and its error allow?
Every such date to sector 98 is read in QLP's light with a trapezoid fitted to the known eclipse (length and slope held, depth and mid-time free, a line for the star).
A repeat keeps 0.8-1.25 of the depth, is found on both sides, and its period may leave no other date empty. Control: the same search on dates shifted by 0.31 and 0.69 of a period.
python3 reviews/duet-findings/edge-on/second_looks.py > reviews/duet-findings/edge-on/second-looks-output.txt   (writes second-looks.csv; 3 min)"""
import os,sys,json,warnings;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../long-orbits');warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,qlp
from scipy.optimize import least_squares
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as TP
Z={a:(b,c) for a,b,c in json.load(open(H+'unseen/sectors.json'))}
trap=lambda x,w,g: np.clip((w/2-np.abs(x))/np.maximum(g*w,1e-4),0,1)
def light(tic,secs):
    L=[]
    for s in secs:
        l=qlp.lc(tic,s)
        if l is not None and len(l[0])>100: t,f=l;f=f/np.median(f);sd=1.4826*np.median(np.abs(np.diff(f)))/2**.5;L.append((s,t,f,max(sd,1e-5)))
    return L
def dip(t,f,c,w,g):
    """depth, its error, rms over noise, points in the middle and on each side, at mid-time c"""
    m=np.abs(t-c)<1.25*w
    if m.sum()<8: return None
    x=t[m]-c;q=trap(x,w,g);i=np.abs(x)<.3*w;a,b=(x<-.55*w).sum(),(x>.55*w).sum()
    if i.sum()<3 or a<3 or b<3 or ((x>-.5*w)&(x<0)).sum()<3 or ((x<.5*w)&(x>0)).sum()<3: return None
    X=np.c_[np.ones(m.sum()),x/w,-q];co,*_=np.linalg.lstsq(X,f[m],rcond=None);r=f[m]-X@co;s=r.std();return co[2],s*np.sqrt(np.linalg.inv(X.T@X)[2,2]),s,m.sum()
def scan(L,a,b,w,g):
    """best dip in [a,b] and whether the light covers it"""
    o=[];st=w/12;n=0;k=0
    for s,t,f,sd in L:
        if t[-1]<a or t[0]>b: continue
        for c in np.arange(max(a,t[0]),min(b,t[-1])+st,st):
            r=dip(t,f,c,w,g);n+=1
            if r is None: continue
            k+=1;o.append((r[0]/r[1],c,r[0],r[1],r[2],s))
    return max(o) if o else None,k/max(n,1),(k*st)/(b-a)
def job(a):
    r,secs,shift=a;L=light(r['tic'],secs);w0=r['hours']/24;T0=r['epoch_btjd'];d0=r['depth'];K=[l for l in L if l[1][0]-.1<T0<l[1][-1]+.1]
    if not K: return dict(tic=r['tic'],shift=shift,note='no light')
    s,t,f,sd=min(K,key=lambda l:np.abs(l[1]-T0).min());m=np.abs(t-T0)<1.6*w0+.1;x,y=t[m]-T0,f[m]
    if m.sum()<8: return dict(tic=r['tic'],shift=shift,note='no light')
    z=min((least_squares(lambda p:(p[3]+p[4]*x-p[2]*trap(x-p[0],p[1],p[5])-y)/sd,[c,q*w0,d0,1,0,g],bounds=([-.6*w0,.4*w0,0,.5,-1,.02],[.6*w0,2*w0,1.2,1.5,1,.5]),x_scale=[.01,.05,.05*d0+1e-3,.01,.01,.1],loss='soft_l1',f_scale=3) for c in(-.2*w0,0,.2*w0) for q in(.8,1.1) for g in(.15,.4)),key=lambda q:q.cost).x
    c0,w,d,g=T0+z[0],z[1],z[2],z[5];P,sP=r['gaia_period'],max(r['gaia_period_error'],2e-5*r['gaia_period']);W=[]
    if not .5*d0<d<2*d0: return dict(tic=r['tic'],shift=shift,note='shape')
    t0,t1=min(l[1][0] for l in L),max(l[1][-1] for l in L)
    for n in range(int((t0-c0)/P)-1,int((t1-c0)/P)+2):
        if n==0: continue
        h=min(4*sP*abs(n)+.4*w,.2*P);e=c0+(n+shift)*P;b,cv,share=scan(L,e-h,e+h,w,g)
        if b is None: continue
        W.append((n,b[1],b[2]/d,b[0],b[4],share,b[5]))
    G=[x for x in W if .8<x[2]<1.25 and x[3]>8 and x[4]<.2*d];o=dict(tic=r['tic'],shift=shift,note='ok',t0=c0,w=w*24,ing=g,depth=d,dates=len(W));best=None
    for n,c,k,sn,rm,sh,se in sorted(G,key=lambda x:-x[3]):
        Pn=(c-shift*P-c0)/n if shift else (c-c0)/n;hit=[(n,c,k)];miss=0
        for l in L:
            for j in range(int((l[1][0]-c0)/Pn)-1,int((l[1][-1]-c0)/Pn)+2):
                if j in(0,n): continue
                e=c0+j*Pn+shift*P*(1 if shift else 0);u=[v for v in (dip(l[1],l[2],e+q*w,w,g) for q in(-.25,-.12,0,.12,.25)) if v]
                if not u: continue
                v=max(u,key=lambda v:v[0]);
                if v[0]>.6*d: hit.append((j,e,v[0]/d))
                elif v[0]+4*v[1]<.5*d and v[2]<.2*d: miss+=1
        if best is None or (miss,-len(hit),-sn)<best[0]: best=((miss,-len(hit),-sn),n,c,k,sn,Pn,miss,len(hit),se)
    if best: o.update(n=best[1],t2=best[2],ratio=best[3],sn=best[4],P=best[5],miss=best[6],hits=best[7],sector=best[8],dsig=(best[5]-P)/sP)
    return o
if __name__=='__main__':
    x=pd.read_csv(H+'eclipsers.csv');x=x[(x.kind!='repeats')&(x.place!='off the star')].reset_index(drop=True);n,_,_,sec,*_=TP(np.arange(len(x)),x.ra.values,x.dec.values);S={}
    for a,b in zip(n,sec):
        if b<=98: S.setdefault(int(a),set()).add(int(b))
    # only the sectors that hold a date
    J=[]
    for i,r in enumerate(x.to_dict('records')):
        k=set()
        for s in sorted(S.get(i,())):
            for sh in(0,.31,.69):
                P,sP=r['gaia_period'],r['gaia_period_error']
                for q in range(int((Z[s][0]-r['epoch_btjd'])/P)-2,int((Z[s][1]-r['epoch_btjd'])/P)+3):
                    e=r['epoch_btjd']+(q+sh)*P;h=4*sP*abs(q)+1
                    if e+h>Z[s][0] and e-h<Z[s][1]: k.add(s)
        J.append((r,sorted(k)))
    with ThreadPoolExecutor(48) as p: list(p.map(lambda a:qlp.get(*a),[(r['tic'],s) for r,k in J for s in k]))
    with ProcessPoolExecutor(4) as p: R=list(p.map(job,[(r,k,sh) for r,k in J for sh in(0,.31,.69)],chunksize=6))
    d=pd.DataFrame(R).merge(x[['tic','gaia_dr4','g','ra','dec','kind','gaia_period','gaia_period_error','named_before']],on='tic');d.to_csv(H+'second-looks.csv',index=False,lineterminator='\n',float_format='%.9g')
    for sh in(0,.31,.69): u=d[d['shift']==sh];g=u[(u.miss==0)];print(f'shift {sh}: {len(u)} stars, {(u.dates>0).sum()} with a date in the light, {u.P.notna().sum()} with a dip of the right depth, {len(g)} that leave no date empty')
    pd.set_option('display.width',250);g=d[(d['shift']==0)&(d.miss==0)].sort_values('sn',ascending=False);print(g[['tic','g','kind','gaia_period','P','dsig','n','hits','t0','t2','depth','ratio','sn','w','sector','named_before']].round(4).to_string())
