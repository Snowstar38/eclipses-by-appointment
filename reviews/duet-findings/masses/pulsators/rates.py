"""Who pulsates: pulsators.csv by orbital period and companion, hosts of 6,900-9,000 K; and whether each pulsation is the target's own: its amplitude in QLP's
small and large apertures (a neighbour's grows with the aperture; under 0.6 is not counted), and its place on the pixels (pixels.py; over half a pixel off is not counted). A108 is a known lobe-filling pair (its own entry). A logistic model takes out temperature, Gaia M_G, TESS magnitude and
the number of sectors, and a second one, on the detached pairs alone, asks for a slope with log P. Writes apertures.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/pulsators/rates.py > reviews/duet-findings/masses/pulsators/rates-output.txt"""
import sys,numpy as np,pandas as pd,search as S,os
from astropy.io import fits
from scipy.stats import fisher_exact,beta
from scipy.optimize import minimize
z=pd.read_csv(os.path.join(S.H,'pulsators.csv'));z['donor']=z.donor.fillna('')
z['pul']=z.n_good>0
O=[]
for r in z[z.pul].itertuples():
    tic=int(S.T.tic[r.row_id]);p=S.qlp.get(tic,int(r.sector));d=fits.open(p)[1].data;names=d.columns.names;ref=S.load(r.row_id,int(r.sector));t0=ref[0];o=dict(row_id=r.row_id,sector=r.sector,freq=float(r.freqs.split()[0]))
    for c in [c for c in names if c in('SAP_FLUX','KSPSAP_FLUX_SML','KSPSAP_FLUX','KSPSAP_FLUX_LAG','DET_FLUX_SML','DET_FLUX','DET_FLUX_LAG','SYS_RM_FLUX')]:
        t=d['TIME'];y_=d[c].astype(float);k=np.isfinite(t)&np.isfinite(y_)&np.isin(np.round(t,5),np.round(t0,5));t,y_=t[k],y_[k]
        if k.sum()<300: continue
        n=int(.4/np.median(np.diff(t)))|1;y_=y_/S.median_filter(y_,n,mode='nearest')-1;X=np.column_stack([np.sin(2*np.pi*o['freq']*t),np.cos(2*np.pi*o['freq']*t),np.ones(len(t))]);g=np.abs(y_)<5*1.4826*np.median(np.abs(y_));co=np.linalg.lstsq(X[g],y_[g],rcond=None)[0];o[c]=1e3*np.hypot(*co[:2])
    O.append(o)
O=pd.DataFrame(O).round(3);O.to_csv(os.path.join(S.H,'apertures.csv'),index=False,lineterminator='\n');O['ratio']=(O.get('DET_FLUX_SML')/O.get('DET_FLUX_LAG')).fillna(O.KSPSAP_FLUX_SML/O.KSPSAP_FLUX_LAG);O.to_csv(os.path.join(S.H,'apertures.csv'),index=False,lineterminator='\n');ap=set(O[O.ratio<.6].row_id);px_=pd.read_csv(os.path.join(S.H,'pixels.csv')).set_index('row_id').off_px;off=ap|set(px_[px_>.5].index)
z.loc[z.row_id=='A108','donor']='lobe-filling';z['pul']&=~z.row_id.isin(off);print(f'{len(off)} of {len(O)} pulsations are not counted as the target\'s: {len(ap)} fade by 40% or more from the large aperture to the small one, {(px_>.5).sum()} come from more than half a pixel off (pixels.csv): '+', '.join(sorted(off)))
q=z[z.Teff.between(6900,9000)&(z.donor.isin(['','lobe-filling','detached']))].copy();q['lobe']=q.donor=='lobe-filling'
ga=pd.concat([pd.read_csv(os.path.join(S.H,'gaia-hosts.csv')),pd.read_csv(os.path.join(S.H,'..','..','triples','k1-gaia-dr3.csv'))]).drop_duplicates('source_id').set_index('source_id');sid=pd.to_numeric(q.row_id.map(S.T.gaia_dr3_source_id)).astype('int64');gm=sid.map(ga.phot_g_mean_mag);px=sid.map(ga.parallax);q['MG']=np.where(px>0,gm+5*np.log10(px.clip(1e-3)/100)-sid.map(ga.ag_gspphot).fillna(.2),np.nan);q['Tm']=q.Tmag.fillna(gm)
def rate(k,n): return f'{k} of {n} ({100*k/n:.0f}%, 68% range {100*beta.ppf(.16,k+.5,n-k+.5):.0f}-{100*beta.ppf(.84,k+.5,n-k+.5):.0f})'
G=[('beside a lobe-filling companion',q[q.lobe]),('detached, under 6 d',q[~q.lobe&(q.P<6)]),('detached, 6-12 d',q[~q.lobe&q.P.between(6,12)]),('detached, 12-40 d',q[~q.lobe&(q.P>12)])]
for n,x in G: print(f'{n}: {rate(x.pul.sum(),len(x))}; median Teff {x.Teff.median():.0f}, M_G {x.MG.median():.2f}, T {x.Tmag.median():.1f}, noise {x.noise.median():.3f} ppt, sectors {x.n_sec.median():.0f}')
f=lambda a,b:fisher_exact([[a.pul.sum(),(~a.pul).sum()],[b.pul.sum(),(~b.pul).sum()]])[1]
print(f'Fisher p: lobe-filling against detached under 6 d {f(G[0][1],G[1][1]):.4f}; detached under 6 d against 6-40 d {f(G[1][1],q[~q.lobe&(q.P>6)]):.4f}; lobe-filling against detached 6-40 d {f(G[0][1],q[~q.lobe&(q.P>6)]):.2f}')
q=q[q.MG.notna()&q.Tm.notna()];u=lambda v:(v-v.mean())/v.std();A=np.column_stack([np.ones(len(q)),q.lobe,(~q.lobe)&(q.P<6),u(q.Teff),u(q.Teff)**2,u(q.MG),u(q.Tm),u(q.n_sec)]).astype(float);y=q.pul.values.astype(float)
L=lambda c,k=range(8):-(y*(A[:,list(k)]@c)-np.logaddexp(0,A[:,list(k)]@c)).sum()+.02*(c[1:]**2).sum();full=minimize(L,np.zeros(8));
for n,k in(('lobe-filling companion',1),('detached under 6 d',2)): kk=[i for i in range(8) if i!=k];r=minimize(L,np.zeros(7),args=(kk,));print(f'logistic, against detached 6-40 d: {n}: log odds {full.x[k]:+.2f}, 2 dlnL {2*(r.fun-full.fun):.1f}')
d_=q[~q.lobe];y=d_.pul.values.astype(float);A=np.column_stack([np.ones(len(d_)),np.log10(d_.P/8),u(d_.Teff),u(d_.Teff)**2,u(d_.MG),u(d_.Tm),u(d_.n_sec)]).astype(float);full=minimize(L,np.zeros(7),args=(range(7),));kk=[0,2,3,4,5,6];r=minimize(L,np.zeros(6),args=(kk,))
print(f'detached pairs alone, {len(d_)}: log odds per tenfold period {full.x[1]:+.2f}, 2 dlnL {2*(r.fun-full.fun):.1f}; per sigma of M_G {full.x[4]:+.2f}; faint half (M_G over {d_.MG.median():.1f}) and bright half, under and over 6 d: '+', '.join(f'{x.pul.sum()} of {len(x)}' for h in(d_[d_.MG>d_.MG.median()],d_[d_.MG<=d_.MG.median()]) for x in(h[h.P<6],h[h.P>=6])))
print('amplitude (ppt) of the strongest peak by aperture');print(O[['row_id','sector','freq','SAP_FLUX','ratio']].round(3).to_string(index=False))
N=pd.read_csv(os.path.join(S.H,'..','donors','donors.csv')).set_index('row_id');print('pulsation constant Q = P sqrt(M/R^3) (d; the fundamental radial mode is near 0.033) of the strongest peak if it is the hot star\'s, and if it is the lobe-filling companion\'s')
for r in z[z.pul&z.donor.isin(['lobe-filling','not decided'])&(z.row_id!='A108')].itertuples():
    n=N.loc[r.row_id]
    if n.M1==n.M1: P=1/float(r.freqs.split()[0]);print(f'  {r.row_id}: P {24*P:.2f} h, {P/n.P:.4f} of the orbit; hot star Q {P*(n.M1/n.R1**3)**.5:.4f}; companion Q {P*(n.M2/n.R2**3)**.5:.4f}')
vb=pd.concat([pd.read_csv(os.path.join(S.H,f))[['source_id','vbroad']] for f in('gaia-hosts.csv','../companions/gaia-dr3.csv','../donors/gaia-dr3.csv')]).dropna().drop_duplicates('source_id').set_index('source_id').vbroad;q['vb']=pd.to_numeric(q.row_id.map(S.T.gaia_dr3_source_id)).astype('int64').map(vb);k=q[q.vb.notna()&~q.lobe]
from scipy.stats import mannwhitneyu
print(f'Gaia DR3 line broadening of the detached hosts: pulsating {k[k.pul].vb.median():.0f} km/s ({k.pul.sum()}), quiet {k[~k.pul].vb.median():.0f} ({(~k.pul).sum()}), Mann-Whitney p {mannwhitneyu(k[k.pul].vb,k[~k.pul].vb)[1]:.2f}; pulsating share by vbroad: '+', '.join(f'{a}-{b} km/s {k[k.vb.between(a,b)].pul.sum()} of {k.vb.between(a,b).sum()}' for a,b in((0,15),(15,30),(30,60),(60,400))))
