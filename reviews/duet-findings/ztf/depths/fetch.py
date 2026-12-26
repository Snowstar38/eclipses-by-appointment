"""ZTF DR23 light of every catalogue row north of -29 deg, G 12-18 and deeper than 15 ppt, from IRSA's HATS copy on AWS (parallel range reads).
Run in slices from the repository root:  python3 reviews/duet-findings/ztf/depths/fetch.py k n   (slice k of n; four slices take about 10 min)
Keeps ~/.cache/duet-ztf/<row>.npz: t (BTJD, TDB, mid-exposure to 15 s), band (0 g, 1 r, 2 i), mag, object id, distance (arcsec)."""
import os,sys,numpy as np,pandas as pd,pyarrow as pa,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..'),os.path.join(H,'..','..','long-orbits')]
import ztf_lc as Z, gaia_rows as R
C=os.path.expanduser('~/.cache/duet-ztf'); os.makedirs(C,exist_ok=True); LC=['hmjd','mag','catflags']
def hosts():
    """row, position, G (Gaia DR3, from wide-companions/search.py's cache)"""
    import glob
    t=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.expanduser('~/.cache/duet-wide/targets*')))]); return t[(t.kind=='row')&(t.dec>-29)&t.phot_g_mean_mag.between(11.5,18)].drop_duplicates('row').sort_values(['ra','dec'])
PART=ThreadPoolExecutor(24)
def one(k,pix,S):
    out={r:[] for r,_,_ in S}
    for url in Z.files(k,pix):
        f=R.F(url); x=max(0,f.n-2**21); f.c.append((x,f.n,f.get(x,f.n))); pf=pq.ParquetFile(f); md=pf.metadata; tail=f.c[:1]
        for g in range(md.num_row_groups):
            q=md.row_group(g); n=[q.column(j).path_in_schema for j in range(q.num_columns)]
            def col(c):
                m=q.column(n.index(c)); a=m.data_page_offset if not m.has_dictionary_page else min(m.data_page_offset,m.dictionary_page_offset); b=a+m.total_compressed_size; w=[*range(a,b,3000000),b]; return a,b,b''.join(PART.map(lambda v:f.get(*v),zip(w,w[1:])))
            f.c=tail+[col('objra'),col('objdec')]; p=pf.read_row_group(g,columns=['objra','objdec'],use_threads=False).to_pandas(); hit=[]
            for r,ra,de in S:
                cd=np.cos(np.radians(de)); d=3600*np.hypot((p.objra.to_numpy(float)-ra)*cd,p.objdec.to_numpy(float)-de); hit+=[(r,i,d[i]) for i in np.where(d<2.5)[0]]
            if not hit: continue
            N=[f'lightcurve.{c}.list.element' for c in LC]+['objectid','filterid']
            with ThreadPoolExecutor(5) as e: f.c=tail+list(e.map(col,N))
            t=pf.read_row_group(g,columns=['objectid','filterid']+[f'lightcurve.{c}' for c in LC],use_threads=False).combine_chunks(); L=t['lightcurve'].chunk(0)
            for r,i,d in hit:
                v=L[i].as_py(); T=np.array(v['hmjd'],float); m=np.array(v['mag'],float); k0=(np.array(v['catflags'])==0)&np.isfinite(m)
                if k0.sum(): out[r].append((T[k0]+2400000.5-2457000+69.2/86400,np.full(k0.sum(),t['filterid'][i].as_py()-1),m[k0],np.full(k0.sum(),t['objectid'][i].as_py()),np.full(k0.sum(),d)))
            del t,L; f.c=tail; pa.default_memory_pool().release_unused()
    for r,v in out.items(): np.savez(f'{C}/{r}.npz',**{c:np.concatenate([w[i] for w in v]) if v else np.array([]) for i,c in enumerate(['t','band','mag','obj','dist'])})
    return sum(len(v) for v in out.values())
if __name__=='__main__':
    k,n=int(sys.argv[1]),int(sys.argv[2]); h=hosts(); c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id'); h=h[(h.phot_g_mean_mag>12)&(pd.to_numeric(h.row.map(c.primary_depth_ppt),errors='coerce')>=15)]; G={}
    for r,ra,de in zip(h.row,h.ra,h.dec):
        if os.path.exists(f'{C}/{r}.npz'): continue
        try: G.setdefault(Z.partition(ra,de),[]).append((r,ra,de))
        except KeyError: pass
    J=sorted(G.items())[k::n]; print(len(h),'rows;',len(J),'partitions in this slice',flush=True); D=[0]
    def f(j):
        for _ in range(3):
            try: one(*j[0],j[1]);break
            except Exception as e: err=e
        else: print('ERR',j,repr(err)[:120],flush=True)
        D[0]+=1
        if D[0]%25==0: print(D[0],flush=True)
    with ThreadPoolExecutor(3) as p: list(p.map(f,J))
