"""Ages of the white dwarfs that travel with catalogue rows, from their Gaia colour and brightness.
Grid: the Montreal group's pure-hydrogen table of January 2021 (montreal-2021-DA.txt: Bergeron et al.; cooling ages of Bedard et al.
2020), which holds mass, G, BP, RP and age on Teff and log g. Progenitor mass from Cummings et al. (2018), lifetime from Hurley et al.
(2000) at solar metallicity. The errors come from draws over parallax, colour, magnitude and a reddening of 0-0.1 (0-0.2 beyond 250 pc).
Run from the repository root (after search.py):  python3 reviews/duet-findings/wide-companions/dwarfs.py"""
import os,sys,glob; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from rates import *
from scipy.interpolate import LinearNDInterpolator
L=open(os.path.join(HERE,'montreal-2021-DA.txt')).read().splitlines(); H=L[1].replace('M/Mo','M').split(); rows=[]
for l in L[2:]:
    v=l.split()
    if len(v)<len(H): break        # the hydrogen grid ends where the next header starts
    try: rows.append([float(x) for x in v[:len(H)]])
    except ValueError: break
g=pd.DataFrame(rows,columns=H); g['c']=g['G3_BP']-g['G3_RP']; g=g[(g.Teff>4000)&(g.Teff<60000)&(g.logg.between(7,9))]
X=np.c_[g.c*5,g.G3]; F={k:LinearNDInterpolator(X,v) for k,v in dict(M=g.M,T=np.log10(g.Teff),A=np.log10(g.Age)).items()}
def hurley(m):
    """main-sequence lifetime, Gyr, Z=0.02"""
    a=[1.593890e3,2.706708e3,1.466143e2,4.141960e-2,3.426349e-1]; t=(a[0]+a[1]*m**4+a[2]*m**5.5+m**7)/(a[3]*m**2+a[4]*m**7)/1e3
    return t*1.12          # to the end of core helium burning, about
def progenitor(w):
    return np.where(w<.717,(w-.489)/.080,np.where(w<.8557,(w-.184)/.187,(w-.471)/.107))
def age(G,ebr,c,plx,ep,n=6000,seed=1):
    r=np.random.default_rng(seed); p=r.normal(plx,ep,n); e=r.uniform(0,ebr,n); cc=r.normal(c,.0,n)+0; return p,e,cc
if __name__=='__main__':
    t,p,c=load(); q=p[(p.kind=='row')&p.wd&(p.s_au<3e4)&(p.parallax>1)&(p.crowd<=3)].copy(); C=pd.concat([pd.read_csv(f) for f in glob.glob(O+'pairs*.csv.gz')])
    r=np.random.default_rng(1); n=8000
    for _,x in q.iterrows():
        use=x.parallax if x.ruwe<2 else x.parallax2; eu=x.parallax_error if x.ruwe<2 else x.parallax_error2
        sc=.02+.10*10**(.6*(x.phot_g_mean_mag2-19.5)) if x.phot_g_mean_mag2>17 else .02   # BP-RP scatter of faint sources
        P=r.normal(use,eu,n); E=r.uniform(0,.1 if use>4 else .2,n); col=r.normal(x.bp_rp2,sc,n)-E; G=x.phot_g_mean_mag2+5*np.log10(P/100)-1.9*E
        z=np.c_[col*5,G]; M=F['M'](z); T=10**F['T'](z); A=10**(F['A'](z)-9); mi=progenitor(M); ok=np.isfinite(M); full=A+hurley(np.clip(mi,.7,8)); full[mi<.7]=np.nan
        s=lambda v: ' '.join(f'{u:.3g}' for u in np.nanpercentile(v[ok],[16,50,84]))
        print(f"{x.row} P {x.P:.3f} d  sep {x.sep:.1f}\" {x.sep*1000/use:.0f} au  parallax used {use:.3f}+-{eu:.3f}  M_G {x.phot_g_mean_mag2+5*np.log10(use/100):.2f} BP-RP {x.bp_rp2:.3f}+-{sc:.2f}  draws on grid {ok.mean():.2f}\n   mass {s(M)}  Teff {s(T)}  cooling {s(A)} Gyr  progenitor {s(mi)} Msun  total {s(full)} Gyr ({np.isfinite(full[ok]).mean():.0%} of draws)")
    # chance: how many white dwarfs pass for the controls, per star, at the same limits
    k=p[(p.kind=='control')&p.wd&(p.s_au<3e4)&(p.parallax>1)&(p.crowd<=3)].drop_duplicates('sid'); T=t[(t.skip==0)&(t.parallax>1)&(t.crowd<=3)]
    print('white-dwarf companions: rows',q.row.nunique(),'of',(T.kind=='row').sum(),'; field',len(k),'of',(T.kind=='control').sum())
