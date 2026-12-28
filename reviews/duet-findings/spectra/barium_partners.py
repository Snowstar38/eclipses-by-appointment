"""The barium dwarfs' and giants' unseen partners weighed on Gaia DR4's orbits (barium-orbits-dr4.csv, the house's export), against ordinary binaries of the same kind on DR3's (control-orbits.csv.gz).
Weight: m2^3/(m1+m2)^2 = (a0/parallax)^3/P^2, a0 the size of the light's orbit, which is the star's own when the partner is dark; m1 from DR4's NssMasses.
python3 reviews/duet-findings/spectra/barium_partners.py > reviews/duet-findings/spectra/barium-partners-output.txt   (writes barium-partners.csv)"""
import os,warnings;warnings.filterwarnings('ignore');import numpy as np,pandas as pd
from scipy.stats import norm,spearmanr,ks_2samp,mannwhitneyu,fisher_exact
from scipy.optimize import minimize,brentq
H=os.path.dirname(os.path.abspath(__file__))+'/';rng=np.random.default_rng(1);R=lambda f:pd.read_csv(H+f,low_memory=False)
def m2(f,M):
    x=np.full(np.shape(f),.5)
    for _ in range(150): x=(f*(M+x)**2)**(1/3)
    return x
o=R('barium-orbits-dr4.csv');D=R('barium-dwarfs.csv');G=R('barium-giants.csv')
o=o.merge(pd.concat([D[['source_id','g','bp_rp','teff','feh','ba','sr']],G[['source_id','g','bp_rp','teff','feh','ba','sure']]]).rename(columns=dict(source_id='dr3_source_id')),on='dr3_source_id',how='left')
o['a1']=o.semi_amplitude_primary*o.period*86400*np.sqrt(1-o.eccentricity**2)/2/np.pi/np.sin(np.radians(o.inclination))/1.495979e8;o['dark']=o.semi_major_axis/o.parallax/o.a1
w=o[o.semi_major_axis.notna()].sort_values('significance',ascending=False).drop_duplicates('source_id').copy();E=[]
for r in w.itertuples():
    n=2000;a=r.semi_major_axis+r.semi_major_axis_error*rng.normal(size=n);p=r.parallax+r.parallax_error*rng.normal(size=n);P=r.period+r.period_error*rng.normal(size=n);k=(a>0)&(p>0)&(P>0);f=(a[k]/p[k])**3/(P[k]/365.25)**2;s=(r.m1_upper-r.m1_lower)/2
    E.append((m2((r.semi_major_axis/r.parallax)**3/(r.period/365.25)**2,r.m1),m2(f,np.full(k.sum(),r.m1)).std(),m2(f,np.clip(r.m1+s*rng.normal(size=k.sum()),.4,9)).std()))
w['m2'],w['m2_orbit_err'],w['m2_err']=np.array(E).T
d=w[w.list=='dwarf'];g=w[(w.list=='giant')&(w.sure==True)]
print(f'barium dwarfs {D.source_id.nunique()}; with a DR4 orbit on the sky {len(d)}, with one of velocities alone {o[(o.list=="dwarf")&(o.solution_type=="SB1")&~o.source_id.isin(d.source_id)].source_id.nunique()}')
q=d[(d.m2_orbit_err<.06)&(d.period<2800)];print(f'weighed to 0.06 by the orbit, P < 2,800 d: {len(q)}; quartiles {q.m2.quantile([.05,.25,.5,.75,.95]).round(3).tolist()}; 0.50-0.75: {q.m2.between(.5,.75).sum()}, under 0.45: {(q.m2<.45).sum()}, over 0.9: {(q.m2>.9).sum()}')
def fit(x,e):
    L=lambda t,x,e:-np.log((1-1/(1+np.exp(t[2])))*norm.pdf(x,t[0],np.sqrt(np.exp(2*t[1])+e**2))+norm.pdf(x,.6,.25)/(1+np.exp(t[2]))).sum()
    z=minimize(L,[.62,-3.5,2],(x,e),method='Nelder-Mead').x;B=[]
    for _ in range(200): i=rng.integers(0,len(x),len(x));B.append(minimize(L,z,(x[i],e[i]),method='Nelder-Mead').x)
    t=lambda z:np.array([z[0],np.exp(z[1]),1/(1+np.exp(z[2]))]);return t(z),np.std([t(b) for b in B],0)
for n,e in(('the orbits\' errors alone',q.m2_orbit_err),('the star\'s weight too',q.m2_err)): z,s=fit(q.m2.values,e.values);print(f'   one peak and a broad rest, errors: {n}: centre {z[0]:.3f} +- {s[0]:.3f}, own width {z[1]:.3f} +- {s[1]:.3f}, rest {z[2]:.2f} +- {s[2]:.2f}')
c=q[q.m2.between(.5,.8)];print('trends among',len(c),': '+', '.join('%s-%s %.2f (p %.2g)'%(a,b,*spearmanr(c[a],c[b])) for a,b in(('m2','period'),('m2','ba'),('m2','feh'),('m2','eccentricity'),('ba','period'),('ba','feh'),('ba','eccentricity'))))
print('light orbit over star orbit (1 = dark partner), dwarfs with both velocities and places:');x=o[(o.list=='dwarf')&o.dark.notna()].sort_values('period');print(x[['source_id','period','eccentricity','semi_amplitude_primary','dark','significance','ba','feh']].round(3).to_string(index=False));print('   median of those over 50 d and significance over 50: %.3f'%x[(x.period>50)&(x.significance>50)].dark.median())
# ordinary binaries, DR3 against DR3
MG=lambda z:z.g+5*np.log10(z.parallax/100);X=lambda z:np.array([np.ones(len(z)),MG(z)-4.5,(MG(z)-4.5)**2,z.bp_rp-.8]).T;k=d.m1.notna().values
for _ in range(6): b=np.linalg.lstsq(X(d)[k],d.m1[k],rcond=None)[0];k=(abs(d.m1-X(d)@b)<.15).values
def a0(z): A,B,F,Q=(z[k+'_thiele_innes'] for k in 'abfg');u=(A*A+B*B+F*F+Q*Q)/2;v=A*Q-B*F;return np.sqrt(u+np.sqrt((u+v)*(u-v)))
print('   weight law',b.round(3));e3=R('barium-orbits-dr3.csv');e3=e3[e3.list=='dwarf'].merge(D[['source_id','g','bp_rp']].rename(columns=dict(source_id='dr3_source_id')),on='dr3_source_id');n=R('control-orbits.csv.gz');n['bp_rp']=n.phot_bp_mean_mag-n.phot_rp_mean_mag;n['g']=n.phot_g_mean_mag;n=n[n.teff_gspphot.between(5200,6700)&MG(n).between(2.5,6.2)&n.bp_rp.between(.55,1.15)]
for z in(e3,n): z['m2']=m2((a0(z)/z.parallax)**3/(z.period/365.25)**2,X(z)@b)
e3,n=(z[z.period.between(100,1500)] for z in(e3,n));B=lambda z:[round(float(z.between(lo,hi).mean()),2) for lo,hi in((0,.4),(.4,.55),(.55,.7),(.7,3))]
print(f'DR3 orbits of 100-1,500 d: {len(e3)} barium dwarfs, {len(n)} ordinary binaries of like colour and light; partner (as if dark) median {e3.m2.median():.2f} and {n.m2.median():.2f}, shares under 0.4, 0.4-0.55, 0.55-0.7, over: {B(e3.m2)} and {B(n.m2)}; KS p {ks_2samp(e3.m2,n.m2)[1]:.1g}')
print(f'eccentricity, median {e3.eccentricity.median():.2f} and {n.eccentricity.median():.2f} (rank p {mannwhitneyu(e3.eccentricity,n.eccentricity)[1]:.1g}); against ordinary ones with partners of 0.53-0.72 {n[n.m2.between(.53,.72)].eccentricity.median():.2f} (p {mannwhitneyu(e3.eccentricity,n[n.m2.between(.53,.72)].eccentricity)[1]:.1g})')
print('DR4 eccentricity of the weighed barium dwarfs by period: '+', '.join('%g-%g d %.2f (%d; %d over 0.3)'%(a,h,s.eccentricity.median(),len(s),(s.eccentricity>.3).sum()) for a,h in((100,300),(300,600),(600,1000),(1000,1500),(1500,2800)) for s in[q[q.period.between(a,h)]]))
p=np.sort(o[(o.list=='dwarf')&(o.significance>6)&(o.source_id!=3904922555433359488)].drop_duplicates('source_id').period.values);print('periods under 250 d:',p[p<250].round(1).tolist(),'; 100-1,000 d:',((p>100)&(p<1000)).sum())
y=g[(g.m2_orbit_err<.12)];print(f'barium giants (lanthanum agrees) with a DR4 orbit on the sky {len(g)}, weighed to 0.12 by the orbit {len(y)}: partner quartiles {y.m2.quantile([.25,.5,.75]).round(2).tolist()} at a median giant of {y.m1.median():.2f}; were every giant 1.5: {m2((y.semi_major_axis/y.parallax)**3/(y.period/365.25)**2,np.full(len(y),1.5)).quantile([.25,.5,.75]).round(2).tolist()}; periods {y.period.min():.0f}-{y.period.max():.0f} d, median e {y.eccentricity.median():.2f}')
w.sort_values(['list','period'])[['list','dr3_source_id','source_id','solution_type','g','teff','feh','ba','period','eccentricity','eccentricity_error','inclination','significance','gof','m1','m2','m2_orbit_err','m2_err','dark']].round(4).to_csv(H+'barium-partners.csv',index=False,lineterminator='\n')
