"""The slow pairs: every row of 13 days and longer with a date for its eclipse -> ~/.cache/slow/rows.csv.   Run ../../triples/changers/rows.py first.   python3 rows.py"""
import pandas as pd,os
D=os.path.expanduser('~/.cache/');os.makedirs(D+'slow',exist_ok=True);q=pd.read_csv(D+'duet-changers/rows.csv',low_memory=False)
n=pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/../../../2026-12-31-loose-appointments/host-stars.csv').set_index('review_id');i=q.row_id.isin(n.index);k=q.row_id[i]
for a,b in(('Puse','period_days'),('T0','epoch_btjd'),('T14','duration_h'),('dep','depth_ppt')): q.loc[i,a]=n[b].reindex(k).values
q=q[(q.Puse>=13)&q.T0.notna()];q.to_csv(D+'slow/rows.csv',index=False);print(len(q),'rows')
