"""Best NUV and FUV magnitude of every catalogue star, with Gaia's colour and parallax (stars.csv).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/excess.py   (after galex.py; then dust.py, rank.py, positions.py, places.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,numpy as np,pandas as pd
pass; D=(F+'/')
a=pd.read_csv(O+'all.csv',low_memory=False); print(len(a),a.row.nunique(),a['type'].value_counts().to_dict(),a.band.value_counts().to_dict(),a.sep.describe().round(2).to_dict())
s=pd.concat([pd.read_csv(D+'xrays/stars.csv'),pd.read_csv(D+'xrays/stars-east.csv')]).drop_duplicates('row_id').set_index('row_id')
a=a[(a.fov_radius<.58)&(a.sep<6)]
n=a[a.nuv_mag>0].sort_values('nuv_magerr').drop_duplicates('row').set_index('row'); f=a[a.fuv_mag>0].sort_values('fuv_magerr').drop_duplicates('row').set_index('row')
z=s.join(n[['nuv_mag','nuv_magerr','E_bv','sep']]).join(f[['fuv_mag','fuv_magerr','fuv_artifact','sep']].rename(columns=dict(sep='fsep'))); z=z[z.nuv_mag.notna()|z.fuv_mag.notna()]
z['MG']=z.G+5*np.log10(z.plx/100); z['MF']=z.fuv_mag+5*np.log10(z.plx/100); z['MN']=z.nuv_mag+5*np.log10(z.plx/100); z['FN']=z.fuv_mag-z.nuv_mag; z['NG']=z.nuv_mag-z.G; z['FG']=z.fuv_mag-z.G
print(len(z),'rows with UV;',z.fuv_mag.notna().sum(),'FUV',(z.fuv_magerr<.2).sum(),'good FUV'); z.to_csv(O+'uv.csv')
q=z[z.fuv_magerr<.35].copy()
b=np.array([-.5,.2,.4,.55,.65,.75,.85,.95,1.1,1.3,1.6,2,3]); q['bin']=pd.cut(q.bp_rp,b); g=q.groupby('bin',observed=True); print(g[['NG','FG','FN','MF']].agg(['median','size']).round(2).to_string())
q['dFG']=q.FG-g.FG.transform('median'); q['dNG']=q.NG-g.NG.transform('median')
c=q[(q.bp_rp>.5)&((q.FN<4)|(q.dFG<-2.5))].sort_values('FN'); print(len(c)); print(c[['tic','P','e','K1','d1','d2','G','bp_rp','MG','nuv_mag','fuv_mag','fuv_magerr','FN','dFG','dNG','MF','fsep','E_bv']].round(2).head(70).to_string())
