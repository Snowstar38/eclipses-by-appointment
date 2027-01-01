"""How far from Gaia's date the eclipses of ../../edge-on/eclipsers.csv fall, in turns, against the orbit's significance: the spread that flash.py allows a lens.   python3 dates.py > dates-output.txt"""
import os,numpy as np,pandas as pd
E=os.path.dirname(os.path.abspath(__file__))+'/../../edge-on/';e=pd.read_csv(E+'eclipsers.csv',low_memory=False);k=pd.read_csv(E+'unseen/orbits.csv.gz').sort_values('significance').drop_duplicates('source_id',keep='last').set_index('source_id');R=[]
for r in e.itertuples():
    if r.gaia_dr4 not in k.index or r.kind!='repeats' or str(r.place).startswith('off') or not r.P>20: continue
    o=k.loc[r.gaia_dr4]
    if abs(r.P/o.period-1)<.02: R.append((r.P,o.significance,min((((r.epoch_btjd-c)/r.P+.5)%1-.5 for c in(o.conj_a_btjd,o.conj_b_btjd)),key=abs)))
d=pd.DataFrame(R,columns='P sig dx'.split());d=d[d.dx.abs()<.1];d['z']=d.dx/np.hypot(.004,.17/d.sig);r=lambda x:1.4826*np.median(abs(x));print(len(d),'eclipsers of 20 d and longer with a clock of their own')
for n,g in d.groupby(pd.cut(d.sig,[0,10,20,40,70,1000])): print(f'significance {str(n):12s} {len(g):4d}  spread {r(g.dx):.4f} of a turn; over hypot(0.004, 0.17/significance): {r(g.z):.2f}, nine in ten inside {np.quantile(abs(g.z),.9):.2f}')
