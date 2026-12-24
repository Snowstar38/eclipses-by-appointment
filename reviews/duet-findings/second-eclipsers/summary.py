"""One table of the second signals: shape, place and source.  Left out, after looking at every fold and light curve: spots or the row's own light coming back at a beat (R953, R619, A102, R3301), a bad background (R921) and signals with no steady place (R2838, R3138, R3376, R772, R2999).
Shape, by eye from the folds: eclipsing, or smooth all the way round (a contact binary or a pulsating star). Depths are in the row's own light; the five pairs of quadruples.py carry its values.  Writes second-signals.csv.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/summary.py > reviews/duet-findings/second-eclipsers/summary-output.txt"""
import os,numpy as np,pandas as pd
pd.set_option('display.width',250,'display.max_rows',100);H=os.path.dirname(os.path.abspath(__file__));q=pd.read_csv(os.path.join(H,'refined.csv'));n=q.cand.sum();q=q[q.cand&~q.row_id.isin('R953 R619 A102 R3301 R921 R2838 R3138 R3376 R772 R2999'.split())];i=pd.read_csv(os.path.join(H,'identified.csv')).set_index('row_id');big=dict(R1997=(26.16,10.82,.4955),R2872=(4.68,4.32,.4994),R1013=(8.57,6.41,.4998),R1914=(15.17,7.28,.5001),R2354=(30.90,9.67,.4998));fine=dict(R1997=11.782056,R2872=.557339,R1013=1.364945,R1914=1.944924,R2354=1.430909,R526=2.749253)
o=[]
for r in q.itertuples():
    x=i.loc[r.row_id] if r.row_id in i.index else None
    k='smooth' if r.row_id in 'R2284 R1935 A158 R1273 A144 R1322 R315 R1747 R2593 C31 R2697'.split() else 'eclipsing'
    if x is None or x.source!=x.source: w='not placed'
    elif x.is_target: w='target'
    elif abs(x.plx_z)<3 and x.dpm<1 and x.src_sep<30: w='bound companion'
    else: w='neighbour'
    o.append(dict(row_id=r.row_id,tic=r.tic,P_row=r.P,P2=fine.get(r.row_id,r.P2),depth_ppt=big[r.row_id][0] if r.row_id in big else r.depth,second_ppt=big[r.row_id][1] if r.row_id in big else r.sec_depth,second_phase=big[r.row_id][2] if r.row_id in big else r.sec_phase,shape=k,where=w,source_id=int(x.source) if w!='not placed' else 0,sep_arcsec=x.src_sep if w!='not placed' else np.nan,miss_arcsec=x.dist if w!='not placed' else np.nan,G=x.G if w!='not placed' else np.nan,G_row=x.G_target if w!='not placed' else np.nan,own_variable_flag=x['var'] if w!='not placed' else ''))
d=pd.DataFrame(o).sort_values(['where','sep_arcsec']).round(dict(P_row=4,P2=6,depth_ppt=2,second_ppt=2,second_phase=4,sep_arcsec=4,miss_arcsec=4,G=4,G_row=4));d.to_csv(os.path.join(H,'second-signals.csv'),index=False)
print(f'{n} coherent second signals, {len(d)} kept');print(pd.crosstab(d['shape'],d['where']));w=d[d['where']=='neighbour'];print(f'neighbours: {w.sep_arcsec.min():.0f}-{w.sep_arcsec.max():.0f} arcsec from the row (median {w.sep_arcsec.median():.0f}), the measured place misses the named source by a median {w.miss_arcsec.median():.1f} arcsec; flagged variable in Gaia DR3 {(w.own_variable_flag=="VARIABLE").sum()} of {len(w)}');print(d.drop(columns=['tic']).to_string(index=False))
