"""X-ray light of the catalogue's pairs against their periods, colours and size: stacks of eRASS1 counts (counts.py) beside the stars' own light (stars.py).
A stack's L_X/L_bol is its summed counts over the background, divided by the counts that L_X = L_bol would give; 1 count/s in 0.2-2.3 keV = 9.3e-13 erg/cm2/s (a 0.5-keV corona behind 3e20 cm-2).  Errors: 400 resamplings of the stars.
Run from the repository root:  python3 reviews/duet-findings/xrays/glow.py > reviews/duet-findings/xrays/glow-output.txt   (writes detected.csv)"""
import os,sys,numpy as np,pandas as pd;from scipy.stats import poisson;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','old-stars')];import isofit as IF
rng=np.random.default_rng(0);ECF=9.3e-13
d=pd.read_csv(os.path.join(H,'counts.csv')).set_index('row_id');s=pd.read_csv(os.path.join(H,'stars.csv')).set_index('row_id');a=s.join(d,how='inner');a=a[a.exp>0]
print(f'{len(a)} rows on the X-ray sky, exposure {a.exp.median():.0f} s (median)');cc=a[['c0','c1','c2','c3']].values;bb=a[['b0','b1','b2','b3']].values;print(f'control places 6 arcmin off: {cc.sum()} counts where {bb.sum():.0f} are due; over 1e-4 in {np.mean(poisson.sf(cc-1,bb)<1e-4):.4f} of them')
a['p']=poisson.sf(a.n-1,a.bkg);print(f'rows with a source (chance < 1e-4): {(a.p<1e-4).sum()}, and {4934 and len(a)*np.mean(poisson.sf(cc-1,bb)<1e-4):.0f} expected from the control places')
# a source must sit on its star: the photons' centre within 5 arcsec plus three times its own error; rows whose source sits elsewhere are left out of every stack
ph=pd.read_csv(os.path.join(H,'photons.csv.gz'));ph=ph[(ph.PI<2300)&(np.hypot(ph.dx,ph.dy)<40)];g=ph.groupby('row_id');off=np.hypot(g.dx.median(),g.dy.median());oe=1.25*np.hypot(g.dx.std(),g.dy.std())/2**.5/g.size()**.5;f=(1-a.bkg/a.n).reindex(off.index).clip(.3,1);a['off']=off/f;a['off_e']=oe/f
src=a.p<1e-4;bad=src&(a.off>5+3*a.off_e);print(f'on their star: {(src&~bad).sum()}; elsewhere: {bad.sum()}, the brightest '+' '.join(f'{r} ({a.off[r]:.0f}\" off)' for r in a[bad].sort_values('n',ascending=False).index[:8]));a=a[~bad]
# drop places inside bright diffuse light
a=a[(a.bkg/a.exp<.05)];a=a[a.plx>.2].copy();E=.03;a['MG']=a.G+5*np.log10((a.plx+.03)/100);T=np.clip(5772/IF.Tcol(.82,0)*IF.Tcol(a.bp_rp-E,0),3600,9500);a['T']=T;a['fbol']=2.518e-5*10**(-.4*(a.G+IF.bc(np.clip(T,3900,8000))));a['Lb']=a.fbol*4*np.pi*(3.0857e21/(a.plx+.03))**2/3.828e33
a['unit']=a.exp*a.fbol/ECF          # counts that L_X = L_bol would give
a['R']=(a.n-a.bkg)/a.unit;a['LX']=(a.n-a.bkg)/a.exp*ECF*4*np.pi*(3.0857e21/(a.plx+.03))**2
def stack(k,B=400):
    x=(k.n-k.bkg).values;u=k.unit.values;w=np.minimum(1.,1.)
    f=lambda i:x[i].sum()/u[i].sum();i=rng.integers(0,len(k),(B,len(k)));z=x[i].sum(1)/u[i].sum(1);return f(slice(None)),np.std(z),np.median(k.R),int((k.p<1e-4).sum())
def show(nm,k):
    if len(k)<8: return
    r=stack(k);print(f'  {nm:34s} n {len(k):4d}  L_X/L_bol {r[0]*1e6:7.1f} +- {r[1]*1e6:6.1f} e-6   counts {k.n.sum():5.0f} over {k.bkg.sum():6.1f}   own source {r[3]:3d}   mean L_X {np.sum(k.LX*k.exp)/k.exp.sum()/1e29:6.2f}e29')
dw=(a.MG>2.6)&(a.MG<9.5);cool=dw&a['T'].between(4800,6300)
print('\nSun-like pairs (4,800-6,300 K, M_G 2.6-9.5) by period');P=[0,1,2,3,4.5,6.5,9,13,20,35,1000]
for lo,hi in zip(P[:-1],P[1:]): show(f'{lo}-{hi} d',a[cool&(a.P>=lo)&(a.P<hi)])
q=a[cool&(a.P>=2)&(a.P<35)];g_=np.linspace(-3,.5,141)
def slope(k):          # Poisson likelihood of L_X/L_bol = A P^g over the stars without their own source's skew: medians of 60 blocks
    from scipy.optimize import minimize_scalar
    k=k[k.p>1e-4];x=np.log10(k.P/6);nll=lambda A,g:np.sum(k.bkg+k.unit*10**(A+g*x)-k.n*np.log(k.bkg+k.unit*10**(A+g*x)+1e-9));return min((minimize_scalar(lambda A:nll(A,g),bounds=(-7,-3.5),method='bounded').fun,g) for g in g_)[1]
B_=[slope(q.iloc[rng.integers(0,len(q),len(q))]) for _ in range(40)];print(f'  stars without a source of their own, 2-35 d: L_X/L_bol goes as P^{slope(q):.2f} +- {np.std(B_):.2f}')
print('  the same bins without the stars that have a source of their own')
for lo,hi in((0,2),(2,3),(3,4.5),(4.5,6.5),(6.5,9),(9,13),(13,20),(20,35),(35,1000)): show(f'{lo}-{hi} d',a[cool&(a.P>=lo)&(a.P<hi)&(a.p>1e-4)])
for nm,k in(('4,800-5,500 K',a['T']<5500),('5,500-5,900 K',a['T'].between(5500,5900)),('5,900-6,300 K',a['T']>=5900)):
    print('  '+nm)
    for lo,hi in((0,3),(3,6),(6,12),(12,1000)): show(f'  {lo}-{hi} d',a[cool&k&(a.P>=lo)&(a.P<hi)])
print('\nhot stars (over 6,800 K)')
for lo,hi in((0,3),(3,8),(8,1000)): show(f'{lo}-{hi} d',a[(a.MG<4)&(a['T']>=6800)&(a.P>=lo)&(a.P<hi)])
print('\n6,300-6,800 K')
for lo,hi in((0,3),(3,8),(8,1000)): show(f'{lo}-{hi} d',a[dw&a['T'].between(6300,6800)&(a.P>=lo)&(a.P<hi)])
print('\nred dwarfs (under 4,800 K)')
for lo,hi in((0,2),(2,8),(8,1000)): show(f'{lo}-{hi} d',a[(a.MG>5)&(a['T']<4800)&(a.P>=lo)&(a.P<hi)])
print('\ngiants (M_G under 2.6, under 5,600 K)')
for lo,hi in((0,10),(10,25),(25,60),(60,2000)): show(f'{lo}-{hi} d',a[(a.MG<2.6)&(a['T']<5600)&(a.P>=lo)&(a.P<hi)])
print('\nSun-like pairs of 3-9 d by orbit shape');q=a[cool&a.P.between(4,12)]
show('e under 0.05',q[q.e<.05]);show('e over 0.15',q[q.e>.15])
print('\nbrightest against their own light (chance under 1e-5)');z=a[a.p<1e-5].copy();z['logR']=np.log10(z.R.clip(1e-9));z['logLX']=np.log10(z.LX.clip(1));z['hard']=(z.n_hard-z.bkg_hard)/(z.n-z.bkg);z=z.sort_values('logR',ascending=False);z=z.assign(off=z.off.round(1));z[['tic','P','G','bp_rp','MG','T','plx','exp','n','bkg','n_hard','off','logLX','logR']].round(3).to_csv(os.path.join(H,'detected.csv'),lineterminator='\n');print(z[['P','G','bp_rp','MG','n','bkg','n_hard','logLX','logR']].head(40).round(2).to_string());print('\nmost luminous');print(z.sort_values('logLX',ascending=False)[['P','G','bp_rp','MG','n','bkg','n_hard','logLX','logR']].head(20).round(2).to_string())
