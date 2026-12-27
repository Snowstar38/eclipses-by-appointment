"""Stars whose far-ultraviolet light falls beside them or stands out, with Gaia DR3's sources there (places-output.txt).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/places.py   (after positions.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,numpy as np,pandas as pd; pass
import gaia_near as gn; from concurrent.futures import ThreadPoolExecutor
d=pd.read_csv(O+'fpos.csv'); z=pd.read_csv(O+'uv.csv').set_index('row_id'); r=pd.read_csv(O+'rank.csv').set_index('row_id')
d=d[(d.fuv_mag>0)&(d.fuv_magerr<.36)&(d.fov_radius<.58)&(d.sep<9)&(d.FUV_ALPHA_J2000>=0)&(d.fuv_mag>15.5)]; R=[]
for w,g in d.groupby('row'):
    cs=np.cos(np.radians(z.dec[w])); x=(g.FUV_ALPHA_J2000-z.ra[w])*cs*3600; y=(g.FUV_DELTA_J2000-z.dec[w])*3600; k=np.hypot(x,y)<9
    if not k.any(): continue
    x,y,e=x[k].values,y[k].values,np.hypot(g.fuv_poserr[k].values,.45); W=1/e**2; mx,my=(x*W).sum()/W.sum(),(y*W).sum()/W.sum(); R.append((w,len(x),mx,my,np.hypot(mx,my),1/np.sqrt(W.sum()),g.fuv_mag[k].min(),np.sqrt((((x-mx)**2+(y-my)**2)*W).sum()/max(1,2*len(x)-2)) if len(x)>1 else np.nan))
o=pd.DataFrame(R,columns=['row','n','x','y','off','e','fuv','chi']).set_index('row'); o['sg']=o.off/o.e; o['lR']=r.lR.reindex(o.index); o['bp0']=r.bp0.reindex(o.index); o['P']=z.P.reindex(o.index); print(len(o),'stars; off/e quantiles',o.sg.quantile([.5,.68,.9,.95]).round(2).tolist())
s=o[(o.sg>2.8)|(o.lR>-3.55)].index.tolist(); print(len(s))
def f(w):
    for i in range(2):
        try: return gn.one((w,z.ra[w],z.dec[w]),12)
        except Exception as e: pass
with ThreadPoolExecutor(10) as p: N=[q for q in p.map(f,s) if q is not None]
N=pd.concat(N); N['bprp']=N.phot_bp_mean_mag-N.phot_rp_mean_mag; N.to_csv(O+'gneigh.csv',index=False); o.to_csv(O+'offstar.csv')
for w in o.loc[s].sort_values('sg',ascending=False).index:
    q=N[N.row_id==w].sort_values('phot_g_mean_mag'); a=o.loc[w]; 
    if not len(q): print(w,'no gaia'); continue
    h=q.iloc[0]; print('%-6s P %7.2f n%d FUV %.2f at (%.1f,%.1f) off %.1f+-%.1f %.1fs lR %.2f bp0 %.2f | star (%.1f,%.1f) plx %.2f pm %.0f %.0f G %.1f'%(w,a.P,a.n,a.fuv,a.x,a.y,a.off,a.e,a.sg,a.lR,a.bp0,h.dx,h.dy,h.parallax,h.pmra,h.pmdec,h.phot_g_mean_mag),' || '.join('(%.1f,%.1f) G%.1f c%.2f plx%.2f+-%.2f pm%.0f,%.0f'%(b.dx,b.dy,b.phot_g_mean_mag,b.bprp,b.parallax,b.parallax_error,b.pmra,b.pmdec) for b in q.iloc[1:5].itertuples()))
