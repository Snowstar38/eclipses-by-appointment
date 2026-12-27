"""What the tides of tides.py say: how many giants keep Gaia's phase, and how much hot light their partners add.
Companion light: a tide is 1.13 times as large in green as in red for a cool giant alone; a hotter partner's steady light shrinks the green one more.  The solid eclipsers of wide-giants-found.csv that lose a flat-bottomed share of light with the partner hidden set the scale.
Run from the repository root:  python3 reviews/duet-findings/faint-giants/tides_say.py > reviews/duet-findings/faint-giants/tides-output.txt   (writes tides-giants.csv)"""
import numpy as np,pandas as pd,wide_giants as W
H=W.H;t=pd.read_csv(H+'tides.csv.gz');d=W.table();g,r=(t[t.band==b].set_index('source_id') for b in 'gr');b=g.join(r,lsuffix='_g',rsuffix='_r',how='inner').join(d[['ra','dec','g','bp_rp','period','eccentricity','k1','k1_error']])
f=pd.read_csv(H+'wide-giants-found.csv').set_index('source_id');b['size']=np.hypot(b.lock_r,b.cross_r);b['s']=b['size']/b.noise_r;b['angle']=np.degrees(np.arctan2(b.cross_r,b.lock_r));b['ratio']=b.lock_g/b.lock_r;b['ratio_err']=b.ratio.abs()*np.hypot(b.lock_err_g/b.lock_g,b.lock_err_r/b.lock_r);b['fm']=1.0361e-7*b.k1**3*b.period*(1-b.eccentricity.fillna(0)**2)**1.5
print(len(b),'giants with both bands\ndouble wave over the noise: stars, troughs within 20 deg of the conjunctions, within 20 deg of the quadratures')
for lo,hi in((0,3),(3,5),(5,10),(10,1e9)):
    x=b[(b.s>lo)&(b.s<=hi)];print(f'{lo}-{hi:g}',len(x),(x.angle.abs()<20).sum(),(x.angle.abs()>160).sum())
q=b[(b.s>3)&(b.angle.abs()<20)];print(len(q),'tides;',(q['size']>.05).sum(),'over 0.05 mag,',(q['size']>.1).sum(),'over 0.1; period quartiles',q.period.quantile([.25,.5,.75]).round(1).tolist())
x=b[(b.s>4)&(b.angle.abs()<25)&(b.ratio_err<.1)&(b['size']>.01)].join(f[(f.conjunction=='B')&(f.grade=='solid')&(f.ingress<.35)][['dg','dr']],how='inner').dropna(subset=['dg','dr']);n=x.ratio*(1-x.dr)/(1-x.dg)
print(f'scale: {len(x)} eclipsers, correlation of green/red tide with green/red light left in eclipse {np.corrcoef(x.ratio,(1-x.dg)/(1-x.dr))[0,1]:.2f}; giant alone {n.median():.3f}, scatter {(n.quantile(.84)-n.quantile(.16))/2:.3f}')
h=b[(b.s>5)&(b.angle.abs()<25)&(b['size']>.015)&(b.ratio_err<.1)&~b.index.isin(f.index)]
print('giants without a known eclipse, by mass function: stars, with green/red under 0.9 (a hot partner shines), median')
for lo,hi in((0,.2),(.2,.5),(.5,1),(1,2),(2,9)): y=h[(h.fm>lo)&(h.fm<=hi)];print(f'{lo}-{hi}',len(y),(y.ratio<.9).sum(),round(y.ratio.median(),2))
q.sort_values('size',ascending=False)[['ra','dec','g','bp_rp','period','eccentricity','k1','k1_error','fm','size','s','angle','lock_g','lock_err_g','lock_r','lock_err_r','ratio','ratio_err']].round(4).to_csv(H+'tides-giants.csv',lineterminator='\n')
