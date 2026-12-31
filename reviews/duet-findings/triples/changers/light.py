"""Two apertures (1.6 and 2.6 px) of full-frame-cube light for up to four sectors, spread over the mission, of every catalogue star with an eclipse of 4 ppt or more.
python3 light.py plan                 which star, which sector, which cube (reads every cube's pointing once: some 90 s)
python3 light.py run a|b              a: rows no earlier search for changing eclipses read (19 min); b: the others (16 min).  14 processes, 10 GB of memory, network; cubes already done are skipped"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np,pandas as pd,collections
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-changers/');os.makedirs(C,exist_ok=True)
sys.path[:0]=[H+'../../ffi-pixels',H+'../../novelty',H+'../tipping']
import ffi_wcs as FW,tess_cube as TC,cut as lk
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
O=C+'lc/';os.makedirs(O,exist_ok=True);NS=4
u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
def init():
    global V,X,SP
    V=[];SP={}
    for s in range(1,112):
        try: SP[s]=FW.span(s,1,1)
        except Exception: continue
        for c in range(1,5):
            for k in range(1,5):
                m=FW.cube_meta(s,c,k)
                if m and 'CRVAL1' in m['wcs']: V.append((s,c,k,m['wcs']))
    X=np.array([u(w['CRVAL1'],w['CRVAL2']) for *_,w in V])
def due(r):
    row,tic,ra,de,P,T0,T14=r;g=[]
    for i in np.flatnonzero(X@u(ra,de)>np.cos(np.radians(9.5))):
        s,c,k,w=V[i];o=FW.sky2pix(w,ra,de)
        if o is None or not(50<=o[0]<=2085 and 6<=o[1]<=2041): continue
        a,b=SP[s];tc=T0+np.arange(np.ceil((a+.4-T0)/P),(b-.4-T0)/P)*P;tc=tc[abs(tc-(a+b)/2)>1.1]
        if len(tc) or P<9: g.append((s,c,k,float(o[0]),float(o[1])))
    g.sort();g=[x for i,x in enumerate(g) if i==0 or x[0]!=g[i-1][0]]
    if len(g)<2 or g[-1][0]-g[0][0]<10: return []
    return [(row,int(tic),ra,de)+g[k] for k in np.unique(np.linspace(0,len(g)-1,min(NS,len(g))).round().astype(int))]
def bins(t,f,q,m):      # to 10 min (30 as they come)
    ex=np.median(np.diff(t))*1440;B=int(round(10/ex)) if ex<9 else 1;ok=(q==0)&np.isfinite(f).all(0)
    if B>1: k=len(t)//B*B;ok=ok[:k].reshape(-1,B);n=ok.sum(1);w=np.where(ok,1.,0);g=n>=.55*B;f=(np.where(ok,f[:,:k].reshape(len(f),-1,B),0)).sum(2)/np.maximum(n,1);t=(t[:k].reshape(-1,B)*w).sum(1)/np.maximum(n,1);return t[g],f[:,g]
    return t[ok],f[:,ok]
def one(a):
    j,url,L,T,cr=a;row,tic,ra,de,s,c,k,x,y=j
    x0=int(np.clip(round(x)-4,44,2092-9));y0=int(np.clip(round(y)-4,0,2048-9));f,_=TC.cutout(url,L,y0,x0,9);f=f.astype(float);x-=x0;y-=y0
    yy,xx=np.mgrid[:9,:9];R=np.hypot(xx-x,yy-y);m=np.nanmedian(f,2);far=(R>3.2)&(m<=np.nanpercentile(m[R>3.2],40));bg=np.nanmedian(f[far],0);q=T.get('DQUALITY',T.get('QUALITY'));t=(T['TSTART']+T['TSTOP'])/2
    z=np.array([(f-bg)[R<=r].sum(0) for r in(1.6,2.6)]+[bg]);n=[(R<=1.6).sum(),(R<=2.6).sum()];t,z=bins(t,z,q,0);t=t+lk.delay(t,ra,de)-lk.delay(t,*cr);return row,s,t,z.astype('f4')
def cube(a):
    (s,c,k),J=a;fn=f'{O}{s}-{c}-{k}-{W}.npz'
    if os.path.exists(fn): return 0,0,None
    url=f'{TC.B}tess-s{s:04d}-{c}-{k}-cube.fits';w=FW.cube_meta(s,c,k)['wcs'];L=TC.layout(url);T=TC.times(url,L);D={};bad=0
    def g(j):
        try: return one((j,url,L,T,(w['CRVAL1'],w['CRVAL2'])))
        except Exception as e: return repr(e)[:80]
    with ThreadPoolExecutor(12) as p:
        for r in p.map(g,J):
            if isinstance(r,str): bad+=1;err=r;continue
            D[f'{r[0]}|t']=r[2];D[f'{r[0]}|z']=r[3]
    np.savez(fn[:-4]+'.tmp.npz',**D);os.replace(fn[:-4]+'.tmp.npz',fn);return len(D)//2,bad,err if bad else None
W='a'
if __name__=='__main__':
    if sys.argv[1]=='plan':
        init();q=pd.read_csv(C+'rows.csv');q=q[q.T0.notna()&q.Puse.notna()&(q.dep.fillna(20)>=4)];q['T14']=q['T14'].fillna(3)
        J=[]
        A=list(q[['row_id','tic','ra_deg','dec_deg','Puse','T0','T14']].itertuples(index=False,name=None))
        with ProcessPoolExecutor(4,initializer=init) as p:
            for x in p.map(due,A,chunksize=100): J+=x
        sw=set(q.row_id[q.swept]);w={'a':[j for j in J if j[0] not in sw],'b':[j for j in J if j[0] in sw]}
        json.dump(w,open(C+'plan.json','w'));print(len(q),{k:(len(v),len({j[0] for j in v})) for k,v in w.items()});sys.exit()
    W=sys.argv[2];P=json.load(open(C+'plan.json'))[W];G=collections.defaultdict(list)
    for j in P: G[tuple(j[4:7])].append(j)
    G=sorted(G.items(),key=lambda x:-len(x[1])*(3 if x[0][0]>55 else 1));t=time.time();n=b=0
    if len(sys.argv)>3: G=G[::max(1,len(G)//int(sys.argv[3]))]
    with ProcessPoolExecutor(14) as p:
        for i,(k,x,e) in enumerate(p.map(cube,G)):
            n+=k;b+=x
            if i%25==0 or e: print(i,len(G),n,b,e,round(time.time()-t),flush=True)
    print('done',n,b,time.time()-t)
