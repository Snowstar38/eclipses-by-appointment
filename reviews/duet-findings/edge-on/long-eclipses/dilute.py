"""Neighbours' share of each aperture from Gaia DR3, the fits put right for it, and the two stars weighed.  -> weighed.csv, long-nb.csv   (after gpair.py; the neighbours come from ../../circumbinary/t408342294/neighbours.py, one CSV a star in ~/.cache/duet-longlight/nb; MINE=~/.cache/duet-giantlight/)"""
import os,numpy as np,pandas as pd,gpair as W
sg=.9;g=np.linspace(-1.6,1.6,65);X,Y=np.meshgrid(g,g);In=np.hypot(X,Y)<=1.6
def inside(d): return np.exp(-((X-d/21.)**2+Y**2)/2/sg**2)[In].sum()
c0=inside(0)
def l3(r):
    f=os.path.expanduser('~/.cache/duet-longlight/nb/%s.csv')%r
    if not os.path.exists(f): return np.nan,0,np.nan,np.nan,np.nan
    n=pd.read_csv(f);n=n[n.phot_g_mean_mag.notna()];m=n.iloc[0];o=n[1:];s=sum(10**(-.4*(x.phot_g_mean_mag-m.phot_g_mean_mag))*inside(x.sep_arcsec)/c0 for x in o.itertuples());return s/(1+s),len(o),m.phot_g_mean_mag,m.bp_rp,m.parallax
if __name__=='__main__':
    d=pd.read_csv('gpair.csv');w=pd.read_csv('gpair_wide.csv');w=w[~w.row.isin(['G2163979281668278272'])];d=pd.concat([d[~d.row.isin(w.row)],w]);O=[];rng=np.random.default_rng(2)
    for x in d.itertuples():
        a,n,gm,br,plx=l3(x.row);f=1/(1-np.nan_to_num(a));k=x.k*np.sqrt(f);e=x.k_e*np.sqrt(f)+.15*x.k*(np.sqrt(f)-1)
        D=np.array([W.weigh(x.P,x.ecosw,x.esinw+rng.normal()*x.esinw_e,x.rsum+rng.normal()*x.rsum_e,max(k+rng.normal()*e,.01),np.cos(np.radians(x.inc)),x.K1+rng.normal()*x.K1_e) for _ in range(500)]);m=np.median(D,0);s=1.4826*np.median(np.abs(D-m),0)
        O.append(dict(row=x.row,g=x.g,bp_rp=br,P=x.P,Pe=x.Pe,e=np.hypot(x.ecosw,x.esinw),gaia_e=x.gaia_e,ecosw=x.ecosw,esinw=x.esinw,third_light=a,l2=x.l2*f,k=k,rsum=x.rsum,inc=x.inc,b=x.b,J=x.l2*f/(1-x.l2*f)/k**2,chi2n=x.chi2n,n_ecl=x.nev,K1=x.K1,K1_e=x.K1_e,logg2=m[0],logg2_e=s[0],M2=m[1],M2_e=s[1],M1=m[2],M1_e=s[2],R1=m[3],R1_e=s[3],R2=m[4],R2_e=s[4],logg1=np.log10(27400*m[2]/m[3]**2)))
    d=pd.DataFrame(O).sort_values('g');d['use']=((d.logg2>4.15)&(d.chi2n<3)&((d.e-d.gaia_e).abs()<.1)).map({True:'weighed',False:''});d.loc[d.logg2<4.1,'use']='companion past the main sequence: M and R not to be used';d.to_csv('weighed.csv',index=False);pd.set_option('display.width',300);pd.set_option('display.max_columns',60);print(d.drop(columns=['Pe','ecosw','esinw','inc']).round(3).to_string(index=False))
    e=pd.read_csv('ev2.csv');L=pd.DataFrame([(r,)+l3(r) for r in sorted(set(e.row))],columns=['row','l3','nn','G','bp_rp','plx']);L.to_csv('long-nb.csv',index=False);print(L.sort_values('G').round(3).to_string(index=False))
