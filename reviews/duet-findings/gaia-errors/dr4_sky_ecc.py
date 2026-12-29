"""How much of the eccentricity Gaia DR4 gives a sky-only orbit is noise: the stars of edge-on/eclipsers.csv that show both eclipses, whose spacing gives e cos w free of Gaia.
Writes dr4-sky-ecc.csv.  With $YARD (the house's yardstick parts, run 68) also the eccentricities of all sky orbits by significance.
python3 reviews/duet-findings/gaia-errors/dr4_sky_ecc.py > reviews/duet-findings/gaia-errors/dr4-sky-ecc-output.txt   (5 s)"""
import os,glob,pandas as pd,numpy as np
G=os.path.dirname(os.path.abspath(__file__))+'/';H=G+'../'
x=pd.read_csv(H+'edge-on/eclipsers.csv',dtype={'gaia_dr4':str});o=pd.read_csv(H+'edge-on/unseen/orbits.csv.gz',dtype={'source_id':str}).drop_duplicates('source_id').set_index('source_id')
x=x[(x.kind=='repeats')&(x.second_eclipses>=1)&x.second_phase.notna()&(x.place!='off the star')];q=o.loc[x.gaia_dr4]
f=lambda a:(a+.5)%1-.5
def spacing(e,w):      # phase from the eclipse with the partner in front to the one with it behind
    M=[(lambda E:E-e*np.sin(E))(2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan((s*np.pi/2-w)/2))) for s in(1,-1)];return ((M[1]-M[0])/2/np.pi)%1
x['w']=q.arg_periastron.values;ca,cb=q.conj_a_btjd.values,q.conj_b_btjd.values
x['gaia_spacing']=[spacing(e,np.radians(w)) for e,w in zip(x.eccentricity,x.w)];A=abs(f((x.epoch_btjd-ca)/x.P))<abs(f((x.epoch_btjd-cb)/x.P));x['seen_spacing']=np.where(A,x.second_phase,1-x.second_phase)
x['kind_']=np.where(x.solution_type=='OrbitalAlternative','sky only','sky and velocities')
x['m'],x['g_']=x.seen_spacing-.5,x.gaia_spacing-.5;x['es']=x.eccentricity*x.significance
x[['tic','gaia_dr4','solution_type','P','significance','eccentricity','w','gaia_spacing','seen_spacing']].round(5).to_csv(G+'dr4-sky-ecc.csv',index=False,lineterminator='\n')
print('shift of the second eclipse from half a turn, seen against Gaia\'s (least squares slope; 1 if Gaia is right)')
rng=np.random.default_rng(1);sl=lambda m,g:(m*g).sum()/(g*g).sum()
for n,u in x.groupby('kind_'):
    for a,b in((1,8),(8,12),(12,20),(20,999)):
        z=u[u.significance.between(a,b)]
        if n=='sky only': m,g=z.m.abs().values,z.g_.abs().values      # the mirror orbit changes the sign
        else: m,g=z.m.values,z.g_.values
        B=[sl(m[i],g[i]) for i in rng.integers(0,len(z),(400,len(z)))];print(f'  {n}, significance {a}-{b}: {len(z)} stars, slope {sl(m,g):.2f} +- {np.std(B):.2f}; median shift seen {z.m.abs().median():.4f}, Gaia {z.g_.abs().median():.4f}; median Gaia e {z.eccentricity.median():.3f}')
c=x[(x.m.abs()<.003)&(x.P<12)];print('\nstars under 12 d whose second eclipse sits within 0.003 of half a turn: circular orbits')
for n,z in c.groupby('kind_'): print(f'  {n}: {len(z)} stars, Gaia e median {z.eccentricity.median():.3f}, largest {z.eccentricity.max():.2f}; e x significance: 16% {z.es.quantile(.16):.2f}, median {z.es.median():.2f}, 84% {z.es.quantile(.84):.2f}, 95% {z.es.quantile(.95):.2f}, largest {z.es.max():.2f}')
if os.environ.get('YARD'):
    y=pd.concat([pd.read_csv(p,usecols=['solution_type','significance','period','eccentricity']) for p in sorted(glob.glob(os.environ['YARD']+'/*.csv.gz'))]);y=y[y.solution_type=='Orbital'];print(f'\n{len(y):,} sky-only orbits (type Orbital) of the yardstick')
    for a,b in((0,8),(8,12),(12,20),(20,40),(40,100),(100,1e5)):
        k=y[y.significance.between(a,b)];print(f'  significance {a}-{b:.0f}: {len(k):,}, median e {k.eccentricity.median():.3f}, e under 4/significance (no sign of eccentricity) {(k.eccentricity*k.significance<4).mean():.2f}')
    print(f'  all: {(y.eccentricity*y.significance<4).mean():.3f} under 4/significance')
    # what noise alone would make of the sure orbits' eccentricities: draw e from orbits over 100, add a 2-D error of size sig/s matched to the circular stars
    t=y[y.significance>100];k=c[c.kind_=='sky only'];s0=np.median(k.es)/1.1774;print(f'  one-axis error of e: {s0:.2f}/significance')
    for a,b in((0,8),(8,12),(12,20),(20,40),(40,100)):
        z=y[y.significance.between(a,b)].sample(20000,random_state=1,replace=True);e=t.eccentricity.sample(20000,random_state=2,replace=True).values;n=rng.normal(size=(2,20000))*s0/z.significance.values;m=np.hypot(e+n[0],n[1]);print(f'  {a}-{b}: median e seen {z.eccentricity.median():.3f}; the sure orbits\' eccentricities with that error {np.median(np.where(m<1,m,np.nan)[m<1]):.3f}')
