"""What became in DR4 of the giants' DR3 velocity orbits, by period: kept at the same period (5%), moved, or gone.  python3 reviews/duet-findings/orientations/year_gap.py"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';b=H+'../../2026-12-10-fable51-run107-giants/';n=pd.read_csv(b+'giants_dr4.csv',low_memory=False).sort_values('significance').drop_duplicates('source_id',keep='last');d=pd.read_csv(b+'giants_dr3.csv',low_memory=False)
m=d.merge(n[['source_id','solution_type','period']],on='source_id',how='left',suffixes=('','_dr4'));h=m.period_dr4.notna();same=h&(abs(m.period_dr4/m.period-1)<.05);print('DR3 period  orbits  kept  moved  gone   of those over 20 widths: kept')
for lo,hi in((200,240),(240,280),(280,310),(310,330),(330,345),(345,355),(355,362),(362,369),(369,376),(376,390),(390,410),(410,450),(450,500)):
    k=m.period.between(lo,hi);s=k&(m.significance>20);print(f'{lo}-{hi} d {k.sum():5d}   {same[k].mean():.2f}  {(h&~same)[k].mean():.2f}  {(~h)[k].mean():.2f}   {same[s].mean():.2f} of {s.sum()}')
g=m[m.period.between(330,410)&~h][['source_id','ra','dec','g','period','eccentricity','k1','significance']].round(4).sort_values('significance',ascending=False);g.to_csv(H+'year-orbits-gone.csv',index=False);print(len(g),'orbits of 330-410 d gone, in year-orbits-gone.csv')
