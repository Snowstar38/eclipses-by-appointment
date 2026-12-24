"""Two tests of eclipse_fit.py. (1) Published binaries: k and R1/a of the EBLM systems of Fitzpatrick et al. (2025, arXiv 2502.09267) on circular orbits
(published-shapes.csv; J0941-31 with Swayne et al.'s omega) from the same QLP light curves. (2) Injections: every clean row with a December ephemeris has its own
eclipses cut out and one of the same k and a/R1 but a random impact parameter (0-0.8) put in 0.23 P later, and is fitted again.
Run from the repository root:  python3 reviews/duet-findings/masses/companions/validate.py > reviews/duet-findings/masses/companions/validate-output.txt   (network, about 1 min)"""
import os,math,warnings,numpy as np,pandas as pd,eclipse_fit as fit
from multiprocessing import Pool
warnings.filterwarnings('ignore');H=fit.H;S0=fit.S;E0=dict(fit.E);L0=fit.load;OFF=.23;TE=[3800,4500,5000,6000,7000,8000];mad=lambda x:1.4826*np.median(np.abs(x-np.median(x)))
def pub():
    v=pd.read_csv(os.path.join(H,'published-shapes.csv')).set_index('name');v=v[(v.e==0)|(v.index=='J0941-31')]
    fit.S=pd.DataFrame(dict(tic=v.tic,eclipse_period_d=v.P,dur=np.nan,d1=v.k**2,d2=np.nan,Teff=v.Teff,gaia_eccentricity=v.e,w=[5.02 if i=='J0941-31' else 0. for i in v.index],gaia_K1_kms=20.,secs=' '.join(map(str,range(27,96)))),index=v.index)
    J=[(int(t),s) for t in v.tic for s in range(27,96)]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(40) as p: list(p.map(lambda a:fit.qlp.get(*a),J))
    with Pool(4) as p: d=pd.DataFrame(p.map(fit.job,list(v.index),chunksize=1)).set_index('row_id')
    d=d.join(v[['k','r1']].add_suffix('_pub'));d['r1']=1/d.aR;d['dlg']=-2*np.log10(d.k*d.r1/d.k_pub/d.r1_pub);print('published circular EBLMs: k and R1/a here and published, and the difference they make to log g2');print(d[['n_ecl','b','k','k_pub','r1','r1_pub','lg_e','dlg']].round(4).to_string());print(f'mean dlog g2 {d.dlg.mean():+.4f}, scatter {d.dlg.std():.4f} ({len(d)} systems)')
C=pd.read_csv(os.path.join(H,'companions.csv')).set_index('row_id');C=C[C.good&C.tic.isin(list(E0))].join(S0[['Teff','d1']]);C['bt']=np.random.default_rng(7).uniform(0,.8,len(C))
def inj(r):
    x=C.loc[r];t0,P,_=E0[int(x.tic)];ld=[float(np.interp(x.Teff,TE,q)) for q in([.40,.46,.40,.28,.20,.16],[.20,.16,.20,.28,.32,.33])];v=2*math.pi*x.aR/(P*24);out=[]
    for s,t,f in L0(int(x.tic)):
        own=np.abs((t-t0+P/2)%P-P/2)<x.T14_h/24*.8+.05;y=((t-t0-OFF*P+P/2)%P-P/2)*24;out.append((s,t[~own],(f*(1-fit.tr(y,x.k,x.bt,v,*ld,np.median(np.diff(t))*24)))[~own]))
    fit.load=lambda q:out;fit.E={int(x.tic):(t0+OFF*P,P,x.T14_h)}
    fit.S=pd.DataFrame(dict(tic=int(x.tic),eclipse_period_d=P,dur=x.T14_h,d1=x.d1,d2=np.nan,Teff=x.Teff,gaia_eccentricity=0.,w=0.,gaia_K1_kms=20.,secs=''),index=[r]);o=fit.job(r);o.update(kt=x.k,aRt=x.aR,bt=x.bt);return o
if __name__=='__main__':
    pub();fit.S=S0
    with Pool(4) as p: d=pd.DataFrame(p.map(inj,list(C.index),chunksize=2))
    d=d[(d.note=='ok')&(d.lg_e<.06)];d['dl']=np.log10(d.k*d.aRt/d.aR/d.kt);pl=2*d.dl/np.hypot(d.lg_e,.003);print(f'injections: {len(d)} recovered with a formal error under 0.06 in log g2; log(R2/a) recovered minus injected: median {d.dl.median():+.4f}, scatter {mad(d.dl):.4f}, {(abs(d.dl)>.03).sum()} off by over 0.03; in units of the formal error: median {pl.median():+.2f}, scatter {mad(pl):.2f}')
