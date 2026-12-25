"""Field giants to compare with: whole partitions of the TIC on MAST's bucket (28 of 1,578 at random; T 7-12.3, over 3.2 Rsun, under 5,600 K, under 10% neighbour light), then the four nearest in magnitude, radius and temperature to each eclipsing giant brighter than T 11.5.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/controls.py   (writes controls.csv; about 2 min and 3 GB)"""
import os,sys,csv,io,urllib.request,numpy as np,pandas as pd,pyarrow.parquet as pq
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');K=os.path.expanduser('~/.cache/duet-osc');os.makedirs(K,exist_ok=True)
sys.path[:0]=[os.path.join(D,'long-orbits')];import gaia_rows as G
B='https://stpubdata.s3.amazonaws.com/tess/public/hats/tic/tic/'
P=[(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(B+'partition_info.csv').read().decode()))]
C=['ID','GAIA','ra','dec','gallat','Tmag','Teff','rad','plx','contratio','lumclass']
def part(ox):
    o,x=ox;O=[];f=G.F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=f.n-2**20;f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)]
    for g in range(m.num_row_groups):
        for c in C:
            q=m.row_group(g).column(N.index(c));a=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=C,use_threads=False).to_pandas();f.c=f.c[:1]
        for c in C[2:-1]: t[c]=pd.to_numeric(t[c],errors='coerce')
        O.append(t[(t.Tmag<12.3)&(t.Tmag>7)&(t.rad>3.2)&(t.rad<40)&(t.Teff<5600)&(t.plx>0)])
    return pd.concat(O)
if __name__=='__main__':
    with Pool(8) as p: c=pd.concat(p.imap_unordered(part,[P[i] for i in np.random.default_rng(5).permutation(len(P))[:28]]))
    c.columns=['tic','GAIA','ra','dec','gallat','tess_mag','T','R','plx','contratio','lumclass'];c=c.drop_duplicates('tic').sort_values('tic').reset_index(drop=True);g=pd.read_csv(os.path.join(H,'giants.csv'));g=g[g.tess_mag<11.5];n=len(c);c=c[c.contratio.fillna(0)<.1];S=[];used=set()
    for r in g.itertuples():
        d=((c.tess_mag-r.tess_mag)/.25)**2+((np.log(c.R/r.R))/.12)**2+((c['T']-r.T)/300)**2;o=[i for i in d.sort_values().index[:40] if i not in used][:4];used.update(o);S+=o
    S=c.loc[S].copy();S['numax']=3090*1.3*S.R**-2*(S['T']/5777)**-.5;S.round(5).to_csv(os.path.join(H,'controls.csv'),index=False);print(n,'field giants,',len(S),'kept for',len(g))
