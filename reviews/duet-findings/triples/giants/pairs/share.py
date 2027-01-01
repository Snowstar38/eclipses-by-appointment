"""How many giants have a repeating dip of their own, by the least weight of the partner (giant of 1.5 Msun, edge-on).   python3 share.py > share-output.txt"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';T={'gaia_dr4':str}
q=pd.read_csv(H+'asked.csv.gz',dtype=T).set_index('gaia_dr4');q=q[(q.g<12.5)&(q.grp!='more')];g=pd.read_csv(H+'placed.csv',dtype=T).set_index('gaia_dr4');t=pd.read_csv(H+'giants-with-pairs.csv',dtype=T).set_index('gaia_dr4');g=g[g.index.isin(q.index)];g['m']=q.least_partner;b=[0,.5,.8,1.1,1.4,1.8,2.2,9]
base=(g.psn>15)&(g.P<6)&(g.chi>400)&(g.spread<.004);cut=lambda x:pd.cut(x,b).value_counts().sort_index();N=cut(q.least_partner)
on,ring=cut(g.m[base&(g.off<.2)]),cut(g.m[base&g.off.between(.35,.7)]);c=cut(q.least_partner[q.index.isin(t.index)])
print('giants brighter than G 12.5; dips under 6 d, strong, one period in all sectors');print(pd.DataFrame({'giants':N,'within 0.2 px':on,'per cent':(100*on/N).round(2),'error':(100*np.sqrt(on)/N).round(2),'0.35-0.7 px away':ring,'clock follows Gaia':c}).to_string())
