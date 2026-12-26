"""The switch search carried into 2025-26 for rows it had not reached there: those with a Gaia DR4 outer orbit, a DR4 acceleration or a loud proper-motion walk that are not in switch-ffi-2026.csv, T < 13.5, 6 ppt or deeper.
Each is measured in the full-frame cubes of its last QLP sector with the eclipse and of every sector 99-111 that holds it (cube_light.py's photometry), the primary as in switch_sweep_all.py.
Run from the repository root:  python3 -W ignore reviews/duet-findings/triples/switch_2026_additions.py k n   (slice k of n), then `... summary`"""
import os,sys,glob,io,contextlib;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);D=os.path.join(H,'..');C=os.path.expanduser('~/.cache/duet-switch26/');os.makedirs(C,exist_ok=True)
def rows():
    c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).set_index('row_id');w=pd.read_csv(D+'/gaia-geometry/pm-walk-corrected.csv').drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id');s=c.gaia_dr3_source_id
    third=set(pd.read_csv(H+'/last-eclipses.csv').row_id)|set(pd.read_csv(H+'/dr4-additions-outer-orbits.csv').row_id)|set(c.index[(s.map(w.chi2_corrected)>=23)|(s.map(w.has_dr4_acceleration_solution).fillna(0)>0)])
    done=set(pd.read_csv(H+'/switch-ffi-2026.csv').row_id);dep=pd.to_numeric(c.primary_depth_ppt,errors='coerce');return [r for r in c.index if r in third and r not in done and dep[r]>=6 and not c.tess_mag[r]>13.5],c
def main(k,n):
    import cube_light as CL,switch_sweep_all as W
    from tess_stars2px import tess_stars2px_function_entry as X
    R,c=rows();q=pd.read_csv(H+'/switch-sweep-all.csv.gz');q=q[(q.kind=='P')&(q.cover>.6)];J=[]
    for r in R:
        S=sorted({int(v) for v in X(0,float(c.ra_deg[r]),float(c.dec_deg[r]))[3]});new=[s for s in S if 99<=s<=111]
        if not new: continue
        g=q[(q.row_id==r)&(q.depth_ppt>5*q.err_ppt)];ref=[int(g.sort_values('sector').sector.iloc[-1])] if len(g) else []
        J.append((r,ref+new))
    if k==0: print(len(R),'rows with a third body and no 2025-26 measurement;',len(J),'seen in sectors 99-111;',sum(len(s) for _,s in J),'star-sectors',flush=True)
    def f(j):
        r,S=j;o=C+r+'.csv'
        if os.path.exists(o): return
        L=[]
        for s in S:
            try: z=CL.one((r,int(c.tic[r]),float(c.ra_deg[r]),float(c.dec_deg[r]),s))
            except Exception as e: print('ERR',r,s,repr(e)[:80],flush=True);continue
            if z: L.append(z)
        if int(c.tic[r]) in W.E and L: pd.DataFrame(W.one((int(c.tic[r]),L)),columns='tic sector kind btjd events cover depth_ppt shift_min null_ppt err_ppt'.split()).assign(row_id=r).to_csv(o,index=False)
    with ThreadPoolExecutor(6) as p: list(p.map(f,J[k::n]))
if __name__=='__main__':
    if sys.argv[1]!='summary': main(int(sys.argv[1]),int(sys.argv[2]));sys.exit()
    d=pd.concat([pd.read_csv(f) for f in glob.glob(C+'*.csv') if os.path.getsize(f)>120]);d['year']=2018+(d.btjd-1119.5)/365.25;d.round(3).sort_values(['row_id','kind','sector']).to_csv(H+'/switch-2026-additions.csv',index=False);n=0
    for r,g in d[(d.kind=='P')&(d.cover>.6)].groupby('row_id'):
        g=g.sort_values('sector');a=g[g.sector<99];b=g[g.sector>=99]
        if not len(a) or not len(b): continue
        n+=1;a=a.iloc[-1];z=(b.depth_ppt-a.depth_ppt)/np.sqrt(b.err_ppt**2+a.err_ppt**2+(.08*a.depth_ppt)**2);q=b.depth_ppt/a.depth_ppt
        if ((np.abs(z)>4)&((q<.7)|(q>1.4))).any(): print(r,f'reference s{int(a.sector)} ({a.year:.1f}) {a.depth_ppt:.1f} +- {a.err_ppt:.1f};',' '.join(f's{int(s)} ({y:.1f}) {x:.1f}+-{e:.1f} (z {v:+.1f}, {m:+.0f} min, {int(k)} ecl.)' for s,y,x,e,v,m,k in zip(b.sector,b.year,b.depth_ppt,b.err_ppt,z,b.shift_min,b.events)))
    print(n,'rows compared')
