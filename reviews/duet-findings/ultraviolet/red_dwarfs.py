"""The catalogue's red dwarfs with one kind of eclipse, and their ultraviolet light.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/red_dwarfs.py   (after excess.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,re,numpy as np,pandas as pd; pass; pass; D='reviews/duet-findings/'
s=pd.concat([pd.read_csv(D+'xrays/stars.csv'),pd.read_csv(D+'xrays/stars-east.csv')]).drop_duplicates('row_id').set_index('row_id'); c=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id'); h=pd.read_csv(D+'infrared/shape-depth.csv').drop_duplicates('row_id').set_index('row_id'); u=pd.read_csv(O+'uv.csv').set_index('row_id')
s['MG']=s.G+5*np.log10(s.plx/100); q=s[(s.MG>7.2)&(s.bp_rp>1.4)].copy(); num=lambda v:np.mean([float(x) for x in re.findall(r'[\d.]+',str(v).replace('–',' '))]) if str(v)!='nan' and re.findall(r'[\d.]+',str(v)) else np.nan
q['T']=[num(c.primary_duration_h[r]) if r in c.index else np.nan for r in q.index]; q['d1']=[num(c.primary_depth_ppt[r]) for r in q.index]; q['d2']=[num(c.secondary_depth_ppt[r]) for r in q.index]; q['fl']=h.f_p.reindex(q.index); q['Tf']=h.T_p.reindex(q.index); q['ds']=h.ds.reindex(q.index)*1e3; q['NG']=u.NG.reindex(q.index); q['FG']=u.FG.reindex(q.index); q['nuv']=u.nuv_mag.reindex(q.index)
print(len(q),'red-dwarf rows;',q.nuv.notna().sum(),'with NUV'); q['r']=q.d2.fillna(q.ds).fillna(0)/q.d1
R=np.interp(q.MG,[7,8,9,10,11,12,13],[.67,.57,.47,.36,.27,.2,.16]); M=np.interp(q.MG,[7,8,9,10,11,12,13],[.68,.59,.49,.37,.27,.19,.15]); a=((M*1.6)*(q.P/365.25)**2)**(1/3)*215; q['Tmax']=q.P*24*2*R*(1+np.sqrt(q.d1/1e3))/(2*np.pi*a)
print('single-kind eclipses (second under a quarter of the first or none):'); print(q[(q.r<.25)|q.r.isna()].sort_values('P')[['tic','P','G','bp_rp','MG','d1','d2','ds','T','Tf','fl','Tmax','NG','FG']].round(2).to_string())
print(q[q.nuv.notna()].sort_values('NG')[['P','bp_rp','MG','d1','d2','NG','FG']].round(2).head(14).to_string())
