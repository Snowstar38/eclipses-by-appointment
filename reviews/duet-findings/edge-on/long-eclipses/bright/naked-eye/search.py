"""The giants brighter than G 7 with a Gaia DR4 velocity orbit, looked at on the days when Gaia puts the two stars in line.  Such stars spill along their columns in TESS, so each is summed over its whole spill.
GIANTS=the house's export giants_dr4_bright (csv, or a pickle of it)   python3 search.py plan    which star, sector and pixel (5 s once the cube headers are cached)
  python3 search.py get     pixels of the star-sectors with such a day, in 1-h steps, to ~/.cache/duet-naked-eye (network, 9 min, 1 GB)
  python3 search.py sheet   sheets of 40 light curves for the eye (red: the other star behind, orange: in front)     python3 search.py table   on-dates.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,math,glob,time,collections,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../../';C=os.path.expanduser('~/.cache/duet-naked-eye/');os.makedirs(C+'lc',exist_ok=True)
sys.path[:0]=[R+'ffi-pixels',R+'novelty'];import ffi_wcs as FW,tess_cube as TC
from concurrent.futures import ThreadPoolExecutor
def giants():
    p=os.environ['GIANTS'];b=pd.read_pickle(p) if p.endswith('pkl') else pd.read_csv(p);b['id']=b.source_id.astype(str);return b.drop_duplicates('id').set_index('id')
def lc(fn):
    z=np.load(fn);f=z['f'];t=z['t'];N=f.shape[0];yy,xx=np.mgrid[:N,:N];bg=np.percentile(f.reshape(N*N,-1),15,axis=0);c=f-bg;m=np.median(c,2);r=np.hypot(xx-z['x'],yy-z['y']);pk=np.median(m[r<2]);hot=(m>max(.02*pk,3*np.median(m)))
    # connected to the star, then grown by one
    k=r<2.5
    for _ in range(N):
        g=k.copy();g[1:]|=k[:-1];g[:-1]|=k[1:];g[:,1:]|=k[:,:-1];g[:,:-1]|=k[:,1:];g&=hot|(r<2.5)
        if (g==k).all(): break
        k=g
    g=k.copy();g[1:]|=k[:-1];g[:-1]|=k[1:];g[:,1:]|=k[:,:-1];g[:,:-1]|=k[:,1:];y=c[g].sum(0);return t,y/np.median(y),g
a_=sys.argv[1] if __name__=="__main__" and len(sys.argv)>1 else "";b=giants() if a_ else None
if a_=='plan':
    b=b[(b.g<7)&b.k1.notna()&b.arg_periastron.notna()]
    u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
    K=[(s,c,k) for s in range(1,112) for c in range(1,5) for k in range(1,5)]
    def w(x):
        try:return x,FW.cube_meta(*x)['wcs']
        except Exception as e:return x,None
    with ThreadPoolExecutor(48) as p: V=[v for v in p.map(w,K) if v[1]]
    print(len(V),flush=True);X=np.array([u(w['CRVAL1'],w['CRVAL2']) for _,w in V]);J=[]
    for r in b.itertuples():
        g={}
        for i in np.flatnonzero(X@u(r.ra,r.dec)>np.cos(np.radians(9.5))):
            (s,c,k),W=V[i];o=FW.sky2pix(W,r.ra,r.dec)
            if o is None or not(50<=o[0]<=2085 and 8<=o[1]<=2040): continue
            g[s]=(r.Index,s,c,k,float(o[0]),float(o[1]))
        J+=g.values()
    json.dump(J,open(C+'plan.json','w'));print(len(b),len(J),collections.Counter(j[1] for j in J).most_common(3))
if a_=='get':
    J=json.load(open(C+'plan.json'));url=lambda s,c,k:f'{TC.B}tess-s{s:04d}-{c}-{k}-cube.fits'
    def tt(s):
        j=next(x for x in J if x[1]==s);L=TC.layout(url(*j[1:4]));T=TC.times(url(*j[1:4]),L);return s,T['TSTART'][0],T['TSTOP'][-1]
    with ThreadPoolExecutor(32) as p: SD={s:(a,z) for s,a,z in p.map(tt,sorted({j[1] for j in J}))}
    def conj(r):
        e=r.eccentricity;w=np.radians(r.arg_periastron);o=[]
        for nu in(-np.pi/2-w,np.pi/2-w): E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));o.append(r.t_periastron+936.875+r.period*(E-e*np.sin(E))/2/np.pi)
        return o
    G=collections.defaultdict(list);n=0
    for j in J:
        r=b.loc[j[0]];a,z=SD[j[1]];D=[]
        for kind,t0 in zip('BF',conj(r)):
            for m in range(math.ceil((a-2-t0)/r.period),math.floor((z+2-t0)/r.period)+1): D.append((kind,t0+m*r.period))
        if D: G[tuple(j[1:4])].append((j[0],j[4],j[5],D));n+=1
    print(len(SD),'star-sectors on date',n,'stars',len({x[0] for v in G.values() for x in v}),'cubes',len(G),flush=True)
    json.dump([(k,v) for k,v in G.items()],open(C+'on.json','w'))
    os.makedirs(C+'lc',exist_ok=True)
    def job(a):
        (s,c,k),(g,x,y,D)=a;fn=C+f'lc/{g}-{s}.npz'
        if os.path.exists(fn): return 1
        N=45 if b.loc[g].g<5.6 else 31
        try:
            u=url(s,c,k);L=TC.layout(u);T=TC.times(u,L);x0=int(np.clip(round(x)-N//2,44,2092-N));y0=int(np.clip(round(y)-N//2,0,2048-N));f,_=TC.cutout(u,L,y0,x0,N)
        except Exception as e: return repr(e)[:80]
        f=np.nan_to_num(f);t=(T['TSTART']+T['TSTOP'])/2;q=T.get('DQUALITY',T.get('QUALITY'));B=max(1,round(1/24/np.median(np.diff(t))));M=len(t)//B*B;ok=(q[:M]==0).reshape(-1,B);nn=ok.sum(1);gd=nn>=.5*B;f=(f[:,:,:M].reshape(N,N,-1,B)*ok).sum(3)/np.maximum(nn,1);tb=(t[:M].reshape(-1,B)*ok).sum(1)/np.maximum(nn,1)
        np.savez(fn,t=tb[gd],f=f[:,:,gd].astype('f4'),x=x-x0,y=y-y0);return 1
    A=[(k,v) for k,l in G.items() for v in l];t=time.time();d=0
    with ThreadPoolExecutor(10) as p:
        for i,r in enumerate(p.map(job,A)):
            d+=r==1
            if r!=1 and i<50: print(r)
            if i%50==0: print(i,d,round(time.time()-t),flush=True)
    print('done',d,len(A))
if a_=='sheet':
    from PIL import Image,ImageDraw
    O=dict()
    for (s,c,k),L in json.load(open(C+'on.json')):
        for g,x,y,D in L: O[g,s]=D
    F=sorted(glob.glob(C+'lc/*.npz'));F=[f for f in F if 'tmp' not in f];F=sorted(F,key=lambda f:(b.loc[os.path.basename(f).split('-')[0]].g));n=40
    for p in range(0,len(F),n):
        im=Image.new('RGB',(1600,1300),'white');d=ImageDraw.Draw(im)
        for i,fn in enumerate(F[p:p+n]):
            X0,Y0=(i%5)*320,(i//5)*162
            try:t,y,g=lc(fn)
            except Exception as e: continue
            gid,s=os.path.basename(fn)[:-4].split('-');a,z=t[0],t[-1];lo,hi=np.percentile(y,[.5,99.5]);lo-=2e-4;hi+=2e-4
            for kd,tc in O[gid,int(s)]:
                if a-.5<tc<z+.5: xx=X0+5+(tc-a)/(z-a)*305;d.line([xx,Y0+14,xx,Y0+158],fill='red' if kd=='B' else 'orange')
            for u,v in zip(t,y): xx=X0+5+(u-a)/(z-a)*305;yy=Y0+155-(np.clip(v,lo,hi)-lo)/(hi-lo)*135;d.point([xx,yy],fill='black');d.point([xx+1,yy],fill='black')
            d.text((X0+4,Y0+1),f'{p+i} {gid[:8]} s{s} G{b.loc[gid].g:.1f} P{b.loc[gid].period:.0f} {100*(hi-lo):.2f}%',fill='blue')
        im.save(C+f'sheet{p//n}.png')
    print(len(F));json.dump(F,open(C+'order.json','w'))
if a_=='table':
    o=open(H+'on-dates.csv','w');o.write('gaia_dr4,G,period,sector,day_btjd,other_star,in_the_light\n')
    for (s,c,k),L in json.load(open(C+'on.json')):
        for g,x,y,D in L:
            t=np.load(C+f'lc/{g}-{s}.npz')['t']
            for kd,tc in D: o.write(f"{g},{b.loc[g].g:.2f},{b.loc[g].period:.3f},{s},{tc:.2f},{'behind' if kd=='B' else 'in front'},{int(abs(t-tc).min()<.3)}\n")
