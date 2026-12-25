"""Step 5. Blends (one clock in several stars within 6 arcmin: the star that loses most light is kept) and the cuts.  Run: python3 step5_cuts.py  (writes good.csv and the target list for ../on_star.py)"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import pandas as pd,numpy as np
from scipy.spatial import cKDTree
p=pd.read_csv(K+'/per.csv');a=pd.read_csv(K+'/ana.csv').set_index('tic');m=pd.read_csv(K+'/sel-tic.csv').drop_duplicates('tic').set_index('tic')
for c in('Name','age','Tmag','BP-RP','RA_ICRS','DE_ICRS','Source','contratio','rad','Gmag'): p[c]=m[c].reindex(p.tic).values
p['row']=a.row.reindex(p.tic).values;p['nbump']=a.nbump.reindex(p.tic).values;p['nsec']=a.nsec.reindex(p.tic).values
p['dflux']=p.depth/1e3*10**(-.4*(p.Tmag-10));p['ok']=(p.hit>=.7)&(p.explained>=.6)&(p.nhit>=2);p['grp']=-1
# same clock within 5 arcmin: keep the star that loses most light
q=p[p.ok].copy();par=[]
for i,r in q.iterrows():
    d=np.hypot((q.RA_ICRS-r.RA_ICRS)*np.cos(np.radians(r.DE_ICRS)),q.DE_ICRS-r.DE_ICRS)*60
    def same(P):
        rat=np.maximum(P,r.P)/np.minimum(P,r.P);return abs(rat-np.round(rat))<.01*np.round(rat)
    k=q[(d<6)&(d>0)&same(q.P)&(q.dflux>r.dflux)];par.append(k.sort_values('dflux').tic.iloc[-1] if len(k) else 0)
q['blend_of']=par;q.to_csv(K+'/fin.csv',index=False);pd.set_option('display.width',260)
q['depth_diff']=np.abs(q.even-q.odd)/np.maximum(q.even,q.odd);q['P2']=np.where((q.depth_diff>.12)&(q.nhit>=6)&(q.dur_h/24/q.P>.02),2*q.P,q.P)
s=q[(q.blend_of==0)&(q.nhit>=4)&(q.hit>=.9)&(q.explained>=.8)&(q.nbump<=.1*q.nev+1)].copy();s.to_csv(K+'/good.csv',index=False);print(len(p),'stars with dips;',len(q),'periodic;',len(s),'kept')
