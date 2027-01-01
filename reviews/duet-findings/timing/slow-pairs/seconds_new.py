"""Second eclipses that no table here holds -> seconds-new.csv: seen in two laps or more at one phase, of one depth and length.   python3 seconds_new.py"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';C=pd.read_csv(H+'../../../../catalogue/systems-table.csv',low_memory=False).set_index('row_id');s=pd.read_csv(H+'second.csv').set_index('row');q=pd.read_csv(os.path.expanduser('~/.cache/slow/rows.csv'),low_memory=False).drop_duplicates('row_id').set_index('row_id')
old=set(pd.read_csv(H+'../../host-table/second-eclipses/second-eclipses.csv').iloc[:,0]);d=pd.read_csv(H+'eclipses.csv');O=[]
for r,g in d[d.kind==1].groupby('row'):
    if r not in C.index or C.secondary_depth_ppt[r]==C.secondary_depth_ppt[r] or r in old or bool(s.on_file[r]): continue
    al=g;g=g[(g.depth_ppt>7*g.depth_err)&(g.chi2<5)&(g.mid_err<.06)&(g.mid_err>0)&(g.sky_ppt.abs()<20*g.depth_ppt)]
    if len(set(g.lap))<2: continue
    m,w=g.depth_ppt.median(),g.width_h.median();k=g[(g.depth_ppt.between(.6*m,1.6*m))&(g.width_h.between(.65*w,1.5*w))]
    if len(set(k.lap))<2 or len(k)<.6*len(al): continue
    P=q.Puse[r];x=k.mid.values-k.lap.values*P;sp=np.ptp(x-np.polyval(np.polyfit(k.lap,x,1),k.lap))*24 if len(k)>2 else np.ptp(x)*24
    ph=np.median((k.mid-q['T0'][r])/P%1);O.append((r,q.tic[r],q.gaia_g_mag[r],round(P,4),round(ph,4),len(k),len(al),round(m,1),round(w,1),round(k.depth_ppt.std()/m,2),round(sp,1),round(g.depth_ppt.div(g.depth_err).median(),0),C.primary_depth_ppt[r],round(k.mid.iloc[-1],3)))
o=pd.DataFrame(O,columns='row tic g period phase seen watched depth_ppt width_h scatter spread_h snr main_ppt mid_btjd'.split()).sort_values('g');o=o[(o.spread_h<2)&o.phase.between(.05,.95)&~o.row.isin(['R735','A35','R2783','R746','R4777'])]      # one wandering, one a slow wave, two on record, one the edge of the main eclipse
o.to_csv(H+'seconds-new.csv',index=False);pd.set_option('display.width',200);pd.set_option('display.max_rows',500);print(len(o));print(o.to_string(index=False))
