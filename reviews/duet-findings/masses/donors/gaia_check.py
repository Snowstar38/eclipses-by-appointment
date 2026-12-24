"""Gaia DR3 rows (by source_id, long-orbits/gaia_rows.py) of the lobe-filling candidates; writes gaia-dr3.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/gaia_check.py   (network, about 1 min)"""
import os,sys,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import gaia_rows as G
G.COL=G.COL+['vbroad_error','rv_amplitude_robust','rv_nb_transits']
t=pd.read_csv(os.path.join(H,'..','..','..','..','catalogue','systems-table.csv'),low_memory=False).set_index('row_id')
I=sys.argv[1:] or [f[:-5] for f in sorted(os.listdir(os.path.join(H,'fits'))) if f.endswith('.json')]
g=G.fetch(list(t.gaia_dr3_source_id[I].astype('int64')),30);m={int(s):r for r,s in t.gaia_dr3_source_id[I].astype('int64').items()};g.insert(0,'row_id',[m[int(s)] for s in g.source_id]);g=g.drop_duplicates('row_id');g.sort_values('row_id').to_csv(os.path.join(H,'gaia-dr3.csv'),index=False,lineterminator='\n');print(len(I),len(g))
