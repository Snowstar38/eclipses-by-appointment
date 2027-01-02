"""Do the giants with a heavy, dark partner move like ordinary giants of their weight and place?  Uses white-dwarfs/giants/fed_giants.py.   python3 heavy_motions.py   (10 s; prints partner's weight, giants, spread of W in km/s and that of ordinary giants like for like)"""
import os,sys,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../white-dwarfs/giants');from fed_giants import g,like,sp,er
q=g.merge(pd.read_csv(H+'heavy-dark.csv').rename(columns={'gaia_dr4':'source_id'})[['source_id','partner_msun']],on='source_id')
for a,b in((1.44,1.7),(1.7,2.1),(2.1,40)): z=q[q.partner_msun.between(a,b)];l=like(z);print(f'{a}-{b}: {len(z)} giants, {sp(z.W):.1f} +- {er(z.W.values):.1f} against {sp(l.W):.1f}')
