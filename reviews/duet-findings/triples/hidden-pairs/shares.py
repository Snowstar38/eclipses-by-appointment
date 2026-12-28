"""What share of unseen heavy partners are close pairs, once the lean law of tilts.py stands in for tilts at random.
Ordinary stars: the counts of reviews/2026-12-28-hidden-pairs (stars searched per bin from its README), each find weighed by one over its chance to eclipse.  A sky orbit (Orbital) faces every way, so its pair's chance is the plain 0.30 P^(-2/3) whatever
the lean; a velocity orbit is picked for its pull along the line of sight, half of them within 12.4 deg of edge-on (the house's 1,159 AstroSpectroSB1 giants with heavy partners), and a flat pair in it eclipses more often.
Nothing is added for eclipses the search missed.   Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/shares.py > reviews/duet-findings/triples/hidden-pairs/shares-output.txt"""
from tilts import *
d=pd.read_csv(H+'hosts.csv');z=np.load(H+'hosts.npz');N,M=z['N'].astype(float),z['M'].astype(float);good=d.outcome.isin(['confirmed','already claimed by others']).values
LAW=[W('flat + wide',fit('flat + wide',N[m],M[m])[0]) for m in(good&d.gaia_period_days.between(*b).values for b in PB)]
def half(md):
    S=np.linspace(.05,3,600);v=[np.interp(.5,(lambda w:np.cumsum(w)/w.sum())(np.exp(-.5*(G/s)**2)),G) for s in S];w=np.exp(-.5*(G/S[np.argmin(np.abs(np.array(v)-np.sin(np.radians(md))))])**2);return w/w.sum()
g=half(12.4);T=[ecl(b) for b in BL]
def chance(P,Pw,vel): b=np.clip(.3*P**(-2/3),.02,.6);return ((LAW[np.digitize(Pw,[300,1000])]@T[np.abs(np.log(BL/b)).argmin()])*g).sum() if vel else b
if __name__=='__main__':
    x=pd.read_csv(RV+'decisions.csv');h=pd.read_csv(RV+'host-stars.csv').set_index('tic').dr4_solution;x=x[(x.search=='too-heavy partner')&x.outcome.isin(['confirmed','probable','already claimed by others'])&(x.clock!='own orbit')&~(x.gaia_period_days/x.period_days<4)].copy();x['gaia_period_days']=x.gaia_period_days.fillna(700.);x['period_days']=x.period_days.fillna(x.period_days.median());x['sol']=x.tic.map(h);v=x.sol.str.contains('SB1');print('how the wide orbit of the finds was measured:',x.sol.value_counts().to_dict(),'; those claimed by others are given the mean of the two chances, and the median pair period where theirs is not listed')
    print('partner / star, searched, finds, seen eclipsing, share if tilts were at random, share with the lean law, counting error')
    for (lo,hi),n in dict(zip([(.9,1),(1,1.2),(1.2,1.5),(1.5,2),(2,99)],[5942,5023,2212,773,262])).items():
        k=x[x.mass_ratio_lower.between(lo,hi,inclusive='left')];a=np.array([1/chance(p,w,False) for p,w in zip(k.period_days,k.gaia_period_days)]);b=np.array([1/chance(p,w,True) for p,w in zip(k.period_days,k.gaia_period_days)]);u=k.sol.str.contains('SB1').values.astype(object);c=np.where(k.sol.isna(),.5*(a+b),np.where(k.sol.str.contains('SB1').fillna(False),b,a));print(f'   {lo}-{hi}: {n:5d} {len(k):4d}  {len(k)/n:.3f}   {a.sum()/n:.2f}   {c.sum()/n:.2f} +- {np.sqrt((c**2).sum())/n:.2f}')
    # giants of faint-giants/pairs: each find's own chance, of two like dwarfs of half the partner's mass each, with the lean law of its wide orbit
    k=pd.read_csv(H+'../../faint-giants/pairs/giants-with-pairs.csv');k=k[(k.standing=='solid')&(k.light=='eclipses')]
    print('\ngiants (both temperature groups of pairs.py; partner scale m60; solid finds; chance and recovery as there): searched, finds, seen eclipsing, share if tilts were at random, share with the lean law')
    P=k.true_period.fillna(k.pair_period)
    for (lo,hi),(n,rec,md) in {(1.6,2.2):(1019+298,.76,13.1),(2.2,3):(292+118,.74,12.5),(3,5):(97+53,.65,11.7)}.items():
        i=k.partner_least.between(lo,hi)&(k.partner_least>0);q=k[i];m=q.partner_least.values;r=np.where(m<2,(m/2)**.88,(m/2)**.6);b=np.clip(1.8*r/(4.208*m**(1/3)*P[i].values**(2/3)),.02,.6);gg=half(md)
        c=np.array([((LAW[np.digitize(w,[300,1000])]@T[np.abs(np.log(BL/z)).argmin()])*gg).sum() for z,w in zip(b,q.giant_period)]);print(f'   {lo}-{hi}: {n} {len(q)}  {(1/b).sum()/n/rec:.2f}  {(1/c).sum()/n/rec:.2f} +- {np.sqrt((1/c**2).sum())/n/rec:.2f}')
