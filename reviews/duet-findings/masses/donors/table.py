"""The lobe-filling companions as one table: roche.py's fits, the checks on them, and Gaia's eccentricities. Total light: blackbody radii and temperatures (T2 from the surface-brightness
ratio) against Gaia's M_G; the extinction it needs beside Gaia's own A_G. Mass error: M2 goes as M1^(2/3), so the 20% on M1 is 13%.
Core mass: the helium core whose giant has the companion's radius, R = 5500 Mc^4.5 / (1 + 4 Mc^4) + 0.5 (Rappaport et al. 1995).
Run from the repository root:  python3 reviews/duet-findings/masses/donors/table.py > reviews/duet-findings/masses/donors/table-output.txt   (writes donors.csv)"""
import os,json,glob,numpy as np,pandas as pd
from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__));g=pd.read_csv(os.path.join(H,'gaia-dr3.csv')).drop_duplicates().set_index('row_id');s=pd.read_csv(os.path.join(H,'..','companions','sample.csv')).set_index('row_id');k1=pd.read_csv(os.path.join(H,'..','..','triples','k1-test.csv')).set_index('row_id')
pl=lambda T:1/(np.exp(1.4388e4/(.7865*T))-1);MG=lambda R,T:4.67-5*np.log10(R)-10*np.log10(T/5772);O=[]
for f in sorted(glob.glob(os.path.join(H,'fits','*.json'))):
    o=json.load(open(f));r=o['row_id'];p=o['p'];sc={float(a):v[0]-o['chi2'] for a,v in o['fill_scan'].items() if v};worst=min([sc[a] for a in sc if a<=.76],default=np.nan)
    x=dict(row_id=r,P=o['P'],K1=o['K1'],T1=o['T1'],scale=o['scale'],rms=o['rms_ppt'],r1=p[0],fill=p[1],inc=p[2],q=p[3],sb=p[4],heat=p[5],dchi2_underfilled=worst)
    x['cls']='poor fit' if o['scale']>1.8 else 'lobe-filling' if p[1]>.92 and worst>9 else 'not decided' if p[1]>.92 or worst<=9 else 'detached'
    if 'phys' in o:
        M1,M2,R1,R2,a=o['phys'];T2=brentq(lambda T:pl(T)/pl(o['T1'])-p[4],1000,o['T1']+1);q=g.loc[r];x.update(M1=M1,M2=M2,R1=R1,R2=R2,T2=T2,logg2=4.438+np.log10(M2/R2**2),A_needed=q.phot_g_mean_mag+5*np.log10(q.parallax/100)+2.5*np.log10(10**(-.4*MG(R1,o['T1']))+10**(-.4*MG(R2,T2))),AG=q.ag_gspphot,Mc=brentq(lambda m:5500*m**4.5/(1+4*m**4)+.5-R2,.05,.45) if R2>.51 else np.nan)
        x.update(e=s.gaia_eccentricity.get(r,np.nan),e_err=s.e_err.get(r,np.nan),w=s.w.get(r,np.nan),k1_ratio=k1.ratio.get(r,np.nan))
    O.append(x)
d=pd.DataFrame(O);d.round(4).to_csv(os.path.join(H,'donors.csv'),index=False,lineterminator='\n');pd.set_option('display.width',260)
for c in('lobe-filling','not decided','poor fit','detached'):
    q=d[d.cls==c];print(f'\n{c}: {len(q)}');print(q.drop(columns=['cls','rms','heat']).sort_values('P').round(3).to_string(index=False))
z=d[(d.cls=='lobe-filling')&d.M2.notna()];print(f'\n{len(z)} lobe-filling with K1: M2 {z.M2.min():.2f}-{z.M2.max():.2f}, median {z.M2.median():.2f}; R2 {z.R2.min():.1f}-{z.R2.max():.1f}; T2 {z.T2.min():.0f}-{z.T2.max():.0f}; q {z.q.min():.2f}-{z.q.max():.2f}')
u=z[z.e_err.notna()];print('Gaia e of these: median %.3f, over 3 sigma from zero in %d of %d; median w of those %s'%(u.e.median(),(u.e>3*u.e_err).sum(),len(u),u[u.e>3*u.e_err].w.round(0).tolist()))
c=s[(s.Teff>=6500)&(s.eclipse_period_d<4)&~s.index.isin(d.row_id)&s.e_err.notna()];print('other hosts over 6,500 K under 4 d: median e %.3f, over 3 sigma in %d of %d'%(c.gaia_eccentricity.median(),(c.gaia_eccentricity>3*c.e_err).sum(),len(c)))
