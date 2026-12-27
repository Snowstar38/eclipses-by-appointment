"""The far-ultraviolet share of each star's light, dust taken off, ranked (rank-output.txt).
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/rank.py   (after dust.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,numpy as np,pandas as pd; pass
z=pd.read_csv(O+'uv.csv').set_index('row_id'); t=pd.read_csv(O+'ticphot.csv').set_index('row_id'); z=z[z.fuv_mag.notna()].join(t[['ebv','Teff','rad','Jmag','Kmag','w1mag']]); 
z['E']=z.ebv.fillna(z.E_bv.clip(upper=.3)).clip(lower=0); AF,AN,AG=8.06*.9,7.95*.9,2.7   # Cardelli R=3.1: FUV 8.06, NUV 7.95 per E(B-V) of the SFD scale
z['bp0']=z.bp_rp-1.31*z.E; z['MG0']=z.MG-AG*z.E; z['MF0']=z.MF-AF*z.E; z['FN0']=z.FN-(AF-AN)*z.E
Lb=lambda G,b: G   # bolometric from G0 with BC(bp0)
BC=np.interp(z.bp0,[-.2,0,.3,.5,.7,.82,1,1.3,1.8,2.5,3],[-.6,-.15,.05,.06,.07,.08,.03,-.12,-.55,-1.2,-1.8]); mb=z.G-AG*z.E+BC
f=10**(-.4*(z.fuv_mag-AF*z.E+48.6))*2.998e18/1530**2*228*1.0; z['lR']=np.log10(f/(2.52e-5*10**(-.4*mb)))   # FUV band flux over bolometric
z['ltF']=np.log10(f)
q=z[(z.bp0>.55)&(z.fuv_magerr<.36)].copy(); print(len(z),len(q)); d=q.MG0>3.2-0; q['dw']=q.MG0>np.interp(q.bp0,[.5,.8,1.,1.3,2],[1.5,2.5,3.7,4.5,6])
for lab,s in(('dwarf',q[q.dw]),('giant',q[~q.dw])):
    print(lab,len(s)); print(s.groupby(pd.cut(s.bp0,[.55,.62,.7,.8,.9,1.05,1.3,1.8,3])).lR.agg(['size','median',lambda x:x.quantile(.9),'max']).round(2).to_string()); print(s.groupby(pd.cut(s.P,[0,1.5,3,5,8,15,30,1000])).lR.agg(['size','median',lambda x:x.quantile(.9),'max']).round(2).to_string())
q.to_csv(O+'rank.csv'); s=q[q.lR>-4.15].sort_values('lR',ascending=False); print(len(s)); print(s[['tic','P','e','K1','d1','d2','G','bp_rp','E','bp0','MG0','nuv_mag','fuv_mag','fuv_magerr','FN0','MF0','lR','dw','Teff']].round(2).head(60).to_string())
