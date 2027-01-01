"""The bright eclipsing giants whose two stars both show in Gaia's spectra: weights straight from K1, K2 and the shape (tilt from the eclipses where both kinds are fitted, otherwise edge-on, which an eclipse makes right to a per cent or so), and sizes where both eclipses are fitted.
python3 double_lined.py FOLDER   (gpair.csv there)  -> double-lined.csv"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';q=pd.read_csv(os.path.expanduser('~/.cache/duet-brightgiant/rows.csv')).set_index('row_id');g=pd.read_csv(sys.argv[1]+'/gpair.csv').set_index('row');t=pd.read_csv(H+'eclipsing-bright-giants.csv',dtype={'gaia':str});rng=np.random.default_rng(1);O=[]
for x in t[(t.status!='neighbour')].itertuples():
    r='G'+x.gaia;a=q.loc[r]
    if not a.k2==a.k2: continue
    n=4000;N=lambda v,s:v+rng.normal(size=n)*s;f=g.loc[r] if r in g.index and g.chi2n[r]<20 and abs(np.hypot(g.ecosw[r],g.esinw[r])-a.eccentricity)<.1 else None
    e=np.clip(N(a.eccentricity,a.eccentricity_error) if f is None else np.hypot(N(f.ecosw,f.ecosw_e),N(f.esinw,f.esinw_e)),0,.95);si=1. if f is None else np.sin(np.radians(f.inc));k1,k2=N(a.k1,a.k1_error),N(a.k2,a.k2_error);P=x.period
    c=1.0361e-7*(1-e*e)**1.5*(k1+k2)**2*P/si**3;m1,m2=c*k2,c*k1;A=4.208*P**(2/3)*(m1+m2)**(1/3);s=lambda v:(np.median(v),1.4826*np.median(abs(v-np.median(v))))
    o=dict(gaia=x.gaia,g=x.g,ra=x.ra,dec=x.dec,period=P,e=np.median(e),k1=a.k1,k1_e=a.k1_error,k2=a.k2,k2_e=a.k2_error,tilt_from='eclipses' if f is not None else 'taken edge-on',M1=s(m1)[0],M1_e=s(m1)[1],M2=s(m2)[0],M2_e=s(m2)[1],colour_radius=x.giant_rsun,depth=x.depth_ppt,other=x.other_ppt,status=x.status,catalogue_row=x.catalogue_row)
    if f is not None: rs,k=N(f.rsum,f.rsum_e),np.clip(N(f.k,f.k_e),.01,9);o.update(R1=s(A*rs/(1+k))[0],R1_e=s(A*rs/(1+k))[1],R2=s(A*rs*k/(1+k))[0],R2_e=s(A*rs*k/(1+k))[1],light2=f.l2,chi2n=f.chi2n,tilt=f.inc)
    O.append(o)
d=pd.DataFrame(O).sort_values('g').round(4);d.to_csv(H+'double-lined.csv',index=False);pd.set_option('display.width',320);pd.set_option('display.max_columns',40);print(len(d));print(d[['gaia','g','period','e','M1','M1_e','M2','M2_e','R1','R1_e','R2','R2_e','light2','chi2n','colour_radius','status','catalogue_row']].round(3).to_string(index=False))
