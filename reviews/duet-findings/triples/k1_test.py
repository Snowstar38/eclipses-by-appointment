"""Hidden bright third stars from Gaia's own velocities: a companion big enough for the eclipse must swing star 1 by a known least amount, and a third
star's steady lines blended into Gaia's one-template velocities shrink the measured swing. For every catalogue row with an SB1-family orbit at the
eclipse period (1%): star 1's radius and mass from Gaia DR3 as in long-orbits/edge.py (parallax, G, GSP-Phot, else the RVS template temperature);
the companion's least radius R2 = R1 sqrt(depth / 1.2) (central, undiluted, limb-darkened; light from elsewhere or an uncentral crossing only raises it);
M2 from K1, P, e at i = 90 deg. Dwarf companions have M2/R2 near 1 in solar units, so the ratio M2/R2 should not fall much below 0.8.
Rows whose second eclipse is over 0.35 of the first, or R2 over 0.75 Rsun, are left out: there the companion's own lines can blend.
Reads k1-gaia-dr3.csv (written by k1_gaia.py) and long-orbits/gaia-dr3-rows.csv; writes k1-test.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/k1_test.py > reviews/duet-findings/triples/k1-test-output.txt"""
import os,numpy as np,pandas as pd
from scipy.optimize import brentq
H=os.path.dirname(os.path.abspath(__file__));RT=os.path.join(H,'..','..','..')
t=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv'),low_memory=False)
g=pd.concat([pd.read_csv(os.path.join(H,'k1-gaia-dr3.csv')),pd.read_csv(os.path.join(H,'..','long-orbits','gaia-dr3-rows.csv'))]).drop_duplicates('source_id').set_index('source_id')
for q in('gaia_K1_kms','primary_depth_ppt','secondary_depth_ppt','gaia_orbit_period_d','eclipse_period_d','gaia_eccentricity','gaia_g_mag'): t[q]=pd.to_numeric(t[q],errors='coerce')
t=t[t.gaia_K1_kms.notna()&t.primary_depth_ppt.notna()&t.gaia_orbit_type.astype(str).str.contains('SB1')&(abs(t.gaia_orbit_period_d/t.eclipse_period_d-1)<.01)].copy();n0=len(t)
t=t.join(g[['parallax','parallax_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','ag_gspphot','ebpminrp_gspphot','rv_template_teff']],on='gaia_dr3_source_id')
t=t[t.parallax/t.parallax_error>10].copy();n1=len(t)
t['MG']=t.phot_g_mean_mag+5*np.log10(t.parallax/100)-t.ag_gspphot.fillna(0);c=t.phot_bp_mean_mag-t.phot_rp_mean_mag-t.ebpminrp_gspphot.fillna(0)
T=t.teff_gspphot.fillna(t.rv_template_teff).fillna(5040/(.4929+.5092*c-.0353*c*c));t['Teff']=T;x=T-5772;bc=.06+6.731e-5*x-6.647e-8*x**2+2.859e-11*x**3-7.197e-15*x**4
t['R1']=np.sqrt(10**(-.4*(t.MG+bc-4.74)))*(5772/T)**2;t['M1']=np.where(t.MG<3,1.4,np.clip(10**(-.1*(t.MG-4.7)),.6,1.4))
d1=t[['primary_depth_ppt','secondary_depth_ppt']].max(axis=1)/1e3;d2=t[['primary_depth_ppt','secondary_depth_ppt']].min(axis=1).where(t.secondary_depth_ppt.notna())/1e3;t['d1']=d1;t['d2']=d2
t['R2']=t.R1*np.sqrt(d1/1.2);f=1.0361e-7*t.gaia_K1_kms**3*t.gaia_orbit_period_d*(1-t.gaia_eccentricity**2)**1.5
t['M2']=[brentq(lambda m:m**3/(M+m)**2-F,1e-4,90) for F,M in zip(f,t.M1)];t['ratio']=t.M2/t.R2
Kn=212.9*t.R2/(t.M1+t.R2)**(2/3)/t.gaia_orbit_period_d**(1/3)/np.sqrt(1-t.gaia_eccentricity**2);t['K_over']=t.gaia_K1_kms/Kn
s=t[(t.R1<3)&(t.R2<.75)&(t.R2>.12)&~(d2/d1>.35)].copy()
print(f'{n0} rows with an SB1 orbit at the eclipse period, {n1} with a 10-sigma parallax, {len(s)} with a dwarf companion by depth')
print('M2/R2: percentiles 1, 5, 16, 50, 84:',np.round(np.percentile(s.ratio,[1,5,16,50,84]),2))
for lo,hi in((.12,.25),(.25,.4),(.4,.55),(.55,.75)):
    k=s[(s.R2>=lo)&(s.R2<hi)];print(f'  R2 {lo}-{hi}: n {len(k)}, median {k.ratio.median():.2f}, under 0.7: {(k.ratio<.7).sum()}, under 0.5: {(k.ratio<.5).sum()}')
for a,b,l in((0,1.4,'RUWE under 1.4'),(1.4,1e9,'RUWE over 1.4')): k=s[(s.ruwe>=a)&(s.ruwe<b)];print(f'  {l}: n {len(k)}, under 0.7: {(k.ratio<.7).sum()} ({(k.ratio<.7).mean():.3f})')
C=['row_id','confidence','tic','eclipse_period_d','gaia_eccentricity','gaia_K1_kms','d1','d2','gaia_g_mag','MG','Teff','R1','M1','R2','M2','ratio','K_over','ruwe','gaia_orbit_type']
print(s.sort_values('ratio')[C].head(30).round(3).to_string(index=False));t[C].round(5).to_csv(os.path.join(H,'k1-test.csv'),index=False,lineterminator='\n')
# do other, independent marks of a third body gather at low M2/R2? eclipse timing (Dec 19 and 20 sweeps: line p < 1e-3, not one sector alone) and
# Gaia's DR3-to-DR4 proper-motion change (gaia-geometry/pm-walk-corrected.csv, chi2 over 23 for 2, pm_walk_candidates.py's cut)
from scipy.stats import fisher_exact
D=os.path.join(H,'..');e=pd.concat([pd.read_csv(os.path.join(D,'timing',f)) for f in('additions-etv-sweep.csv','additions-dec20-etv-sweep.csv')]);e['dep']=(e.p_line<1e-3)&(e.lone.astype(str)!='True');s['timing']=s.row_id.map(e.drop_duplicates('review_id').set_index('review_id').dep)
w=pd.read_csv(os.path.join(D,'gaia-geometry','pm-walk-corrected.csv'));v=s.gaia_dr3_source_id.map(w.drop_duplicates('gaia_dr3_source_id').set_index('gaia_dr3_source_id').chi2_corrected);s['walk']=(v>=23).where(v.notna())
s['high_ruwe']=s.ruwe>1.4;s['e_short']=(s.gaia_eccentricity>.1).where(s.eclipse_period_d<5);s=s.drop(columns=[c for c in s if c=='rand'])
for m,l in(('timing','eclipse times depart from a line'),('walk','proper motion changed'),('high_ruwe','RUWE over 1.4'),('e_short','Gaia e over 0.1 at P under 5 d')):
    k=s[s[m].notna()];o=[]
    for a,b in((0,.7),(.7,.85),(.85,1.1),(1.1,99)): q=k[(k.ratio>=a)&(k.ratio<b)];o.append(f'{a}-{b}: {int(q[m].astype(bool).sum())}/{len(q)}')
    lo=k.ratio<.7;y=k[m].astype(bool);O,p=fisher_exact([[(lo&y).sum(),(lo&~y).sum()],[(~lo&y).sum(),(~lo&~y).sum()]]);print(f'{l}: by M2/R2 '+', '.join(o)+f'; under 0.7 against the rest: odds {O:.1f}, p {p:.1e}')
print(s[s.ratio<.7].sort_values('ratio')[['row_id','ratio','timing','walk','ruwe','eclipse_period_d','gaia_eccentricity']].round(2).to_string(index=False))
