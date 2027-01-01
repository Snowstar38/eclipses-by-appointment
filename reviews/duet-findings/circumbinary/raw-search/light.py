"""Light of every catalogue star in TESS's sectors 1-111, from the full-frame cubes, kept as 7x7 pixels in 30-min steps.
Run ../../triples/changers/rows.py first (the clocks).
python3 light.py plan new|old      which star, sector and cube: new = sectors 99-111 (lc, 8,384 star-sectors), old = 1-98 (lc1, 62,240)
python3 light.py run new|old       fetches them into ~/.cache/duet-newlight (network; 4 min and 25 min; 17 GB of disk; cubes already done are skipped)
$ROWS and $LIGHT name another list of stars (same columns) and another cache; see ../edge-on-stars/. $STEP is the step in minutes (30), $FROM the first sector of the old ones (1)."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np,pandas as pd,collections
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../'
C=os.path.expanduser(os.environ.get('LIGHT','~/.cache/duet-newlight/'));os.makedirs(C+'lc',exist_ok=True)
os.makedirs(C+'lc1',exist_ok=True);STEP=float(os.environ.get('STEP',30));FROM=int(os.environ.get('FROM',1))
sys.path[:0]=[R+'ffi-pixels',R+'novelty']
import ffi_wcs as FW,tess_cube as TC
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
def init():
    global V,X
    V=[(s,c,k,FW.cube_meta(s,c,k)['wcs']) for s in (range(99,112) if sys.argv[2]=='new' else range(FROM,99)) for c in range(1,5) for k in range(1,5)];X=np.array([u(w['CRVAL1'],w['CRVAL2']) for *_,w in V])
def place(r):
    row,ra,de=r;g={}
    for i in np.flatnonzero(X@u(ra,de)>np.cos(np.radians(9.5))):
        s,c,k,w=V[i];o=FW.sky2pix(w,ra,de)
        if o is None or not(47<=o[0]<=2088 and 3<=o[1]<=2044): continue
        g[s]=(row,ra,de,s,c,k,float(o[0]),float(o[1]))
    return list(g.values())
def cube(a):
    (s,c,k),J=a;fn=f"{C}{'lc' if s>98 else 'lc1'}/{s}-{c}-{k}.npz"
    if os.path.exists(fn): return 0,0,None
    url=f'{TC.B}tess-s{s:04d}-{c}-{k}-cube.fits';w=FW.cube_meta(s,c,k)['wcs'];L=TC.layout(url);T=TC.times(url,L);q=T.get('DQUALITY',T.get('QUALITY'));t=(T['TSTART']+T['TSTOP'])/2;ex=np.median(np.diff(t))*1440;B=max(1,int(round(STEP/ex)));N=len(t)//B*B
    ok=(q[:N]==0).reshape(-1,B);n=ok.sum(1);good=n>=.5*B;tb=((t[:N].reshape(-1,B)*ok).sum(1)/np.maximum(n,1))[good];D={};bad=0;err=None
    def g(j):
        row,ra,de,_,_,_,x,y=j;x0=int(np.clip(round(x)-3,44,2092-7));y0=int(np.clip(round(y)-3,0,2048-7))
        try: f,_=TC.cutout(url,L,y0,x0,7)
        except Exception as e: return repr(e)[:90]
        f=f[:,:,:N].reshape(7,7,-1,B);f=np.nan_to_num(f)
        return row,((f*ok).sum(3)/np.maximum(n,1))[:,:,good].astype('f4'),x-x0,y-y0
    with ThreadPoolExecutor(12) as p:
        for r in p.map(g,J):
            if isinstance(r,str): bad+=1;err=r;continue
            D[r[0]]=r[1];D[r[0]+'|xy']=np.array(r[2:])
    D['t']=tb;D['cr']=np.array([w['CRVAL1'],w['CRVAL2']]);np.savez(fn[:-4]+'.tmp.npz',**D);os.replace(fn[:-4]+'.tmp.npz',fn);return len(J)-bad,bad,err
if __name__=='__main__':
    PL='plan.json' if sys.argv[2]=='new' else 'plan1.json'
    if sys.argv[1]=='plan':
        q=pd.read_csv(os.path.expanduser(os.environ.get('ROWS','~/.cache/duet-changers/rows.csv')),low_memory=False);q=q[q.T0.notna()&q.Puse.notna()&(q.tess_mag.fillna(q.gaia_g_mag-.5)<14.6)]
        with ProcessPoolExecutor(4,initializer=init) as p: J=[x for v in p.map(place,q[['row_id','ra_deg','dec_deg']].itertuples(index=False,name=None),chunksize=100) for x in v]
        json.dump(J,open(C+PL,'w'));print(len(q),len(J),len({j[0] for j in J}));print(collections.Counter(j[3] for j in J));sys.exit()
    G=collections.defaultdict(list)
    for j in json.load(open(C+PL)): G[tuple(j[3:6])].append(j)
    G=sorted(G.items(),key=lambda x:-len(x[1]));t=time.time();a=b=0
    with ProcessPoolExecutor(14) as p:
        for i,(x,y,e) in enumerate(p.map(cube,G)):
            a+=x;b+=y
            if i%10==0 or e: print(i,len(G),a,b,e,round(time.time()-t),flush=True)
    print('done',a,b,time.time()-t)
