"""Light by the minute inside a visit, from GALEX's photon lists, each photon weighed by the detector's response there; the star and up to 25 neighbours.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/photons.py pick.txt   (after pick.py; 8 s a visit and 4 GB; writes ph/<row>-<visit>.csv in ~/.cache/duet-uv)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,numpy as np,pandas as pd,fsspec,pyarrow.parquet as pq,time
from concurrent.futures import ProcessPoolExecutor
pass; B=60.
def visit(a):
    row,e,ra0,de0,cx=a; f=O+f'ph/{row}-{e}.csv'
    if os.path.exists(f): return f
    for t in range(3):
        try:
            fs=fsspec.filesystem('s3',anon=True); p=pq.ParquetFile('stpubdata/galex/gap/galex_photon_list/e%05d/e%05d-nd.parquet'%(e,e),filesystem=fs,pre_buffer=True)
            r=[]; 
            for b in p.iter_batches(batch_size=4_000_000,columns=['t','ra','dec','mask','response','detrad'],use_threads=False):
                x={c:b.column(c).to_numpy(zero_copy_only=False) for c in b.schema.names}; tt=x['t']
                dx=((x['ra']-ra0+180)%360-180)*np.cos(np.radians(de0))*3600; dy=(x['dec']-de0)*3600; k=(np.abs(dx)<800)&(np.abs(dy)<800); r.append((tt[k],dx[k],dy[k],x['mask'][k],x['response'][k],x['detrad'][k]))
            break
        except Exception as er: err=er; time.sleep(1)
    else: return repr(err)
    t,dx,dy,m,w,dr=[np.concatenate(q) for q in zip(*r)]; t0=t.min(); b=((t-t0)//B).astype(int); n=b.max()+1; ex=np.array([len(np.unique(t[b==i]//1)) for i in range(n)])
    S=[(0.,0.)]+[(x,y) for x,y in cx if np.hypot(x,y)<740]; out=[]
    for j,(x,y) in enumerate(S):
        d=np.hypot(dx-x,dy-y); src=d<15; bg=(d>30)&(d<55); W=1/np.clip(w,.2,None)
        s=np.bincount(b[src],W[src],n); g=np.bincount(b[bg],W[bg],n)*15**2/(55**2-30**2); c=np.bincount(b[src],minlength=n)
        out.append(pd.DataFrame(dict(star=j,bin=np.arange(n),t=t0+(np.arange(n)+.5)*B,ex=ex,cts=c,flux=s-g,bg=g,masked=np.bincount(b[src],m[src],n),detrad=np.median(dr[src]) if src.any() else np.nan)))
    os.makedirs(O+'ph',exist_ok=True); pd.concat(out).to_csv(f,index=False); return f
if __name__=='__main__':
    L=[]; c=pd.read_parquet(O+'comps.parquet'); v=pd.read_parquet(O+'red.parquet')
    for a in open(sys.argv[1]).read().split():
        r,e=a.split(':'); e=int(e); s=v[(v.row==r)&(v.eclipse==e)].sort_values('sep').iloc[0]; k=c[(c.row==r)&(c.eclipse==e)].drop_duplicates(['ra','dec']); x=((k.ra-s.ra+180)%360-180)*np.cos(np.radians(s.dec))*3600; y=(k.dec-s.dec)*3600; q=np.hypot(x,y)>40; L.append((r,e,s.ra,s.dec,list(zip(x[q],y[q]))[:25]))
    t=time.time()
    with ProcessPoolExecutor(1) as ex:
        for f in ex.map(visit,L): print(f.split('/')[-1],round(time.time()-t),flush=True)
