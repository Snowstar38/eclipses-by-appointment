"""How many of the catalogue's eclipses change depth by a quarter or more, against what Gaia DR4 says circles the pair -> census-output.txt, changers.csv.   python3 census.py   (needs pick.py a, pick.py b, history.py, place.py)"""
import numpy as np,pandas as pd
from depth import H,C,q
p=pd.concat([pd.read_csv(C+f'picks-{w}.csv').assign(w=w) for w in 'ab']);ok=p[(p.snr>8)&(p.span>700)].copy();h=pd.read_csv(H+'histories.csv');place=pd.read_csv(H+'place.csv').set_index('row').off_px
good=set(h.row[(h.amp>.22)&(h.AMP>.2)&(h.c0>4*h.c1)&(h.C0>2.5*h.C1)&(h.c0>40)])        # a parabola in time holds what a steady depth cannot, in both apertures
def swing(s):      # the plainer reading: change over the deepest, between the medians of visits 150 d apart
    v=[x.split(':') for x in str(s).split() if ':' in x]
    if len(v)<2: return 0.
    a=np.array(v,float);g=np.r_[0,np.cumsum(np.diff(a[:,0])>5)];m=np.array([np.median(a[g==k,1]) for k in range(g[-1]+1)]);return (m.max()-m.min())/max(m.max(),1.)
raw=pd.read_csv(H+'raw.csv').set_index('row').raw.map(swing)
eye=set('R10613 R10663 R1923 R4770 R5489 R5581 R5676 R5678 R5690 R5702 R5724 R5928 R6777 R8234 R8448 R9218 R9370 R9421 R9427 R9512 R9547 R9651 R1058 R2691'.split())      # too few sectors or too quick a change for that test, read by eye
earlier=set('A73 R1003 R1341 R2347 R2502 R2776 R288 R2916 R3227 R3241 R3279 R3285 R563 R3333 R755 R1857 R10572 R9113 R5554'.split())      # have entries of their own in triples/README.md
bad={'R7271':'one spoilt sector','R9339':'the eclipse moves in time','R10588':'one good visit','R814':'the eclipse is there, late','R835':'the eclipse is there, late','R1627':'two eclipses taken for each other','R3925':'period','R4730':'the fold misses the eclipse','R4689':'the eclipse is there, 5 h late','R9709':'stray light in sector 1','R3901':'a giant, eclipses 39 h long on its tide','R3614':'eclipses 36 h long','R1837':'the eclipse is there, late',**{r:'steady but for one thinly covered sector or a shallow, noisy one' for r in 'R4660 R4835 R4970 R3021 R3924 R3931 R737 R1790'.split()}}      # read by eye
off=set(place[place>1].index);ch=({r for r in good|eye if raw.get(r,0)>=.2}|earlier)-set(bad)-off;ok['changes']=ok.row.isin(ch);O=[]
def say(*a): s=' '.join(str(x) for x in a);print(s);O.append(s)
t=ok.type.fillna('none');ok['what']=np.where(ok.Pg>3*ok.P,'a wider orbit',np.where(abs(ok.Pg/ok.P-1)<.02,"the pair's own orbit only",np.where(t=='JerkColour','a curved path, no orbit','nothing, or another period')))
say(len(ok),'stars read twice or more over two years or longer with a clear eclipse;',int(ok.changes.sum()),'change by a quarter or more');say('pass the first reading and not the second:',' '.join(sorted(r for r in good|eye if raw.get(r,0)<.2 and r not in earlier)));say('left out by eye:','; '.join(f'{a} ({b})' for a,b in bad.items() if a in good));say('left out, more than a pixel off the star:',' '.join(sorted(off)));say('\nGaia sees: stars, changing, share');say(ok.groupby('what').changes.agg(['size','sum','mean']).round(4).to_string())
w=ok[ok.what=='a wider orbit'].copy();w['years']=w.Pg**2/w.P/365.25;b=[0,30,100,300,1000,3000,1e9]
for nm,g in(('all with a wider orbit',w),('confirmed rows only',w[w.c=='c'])): say(f'\n{nm}, by P3^2/P1 in years: stars, changing, share');say(g.groupby(pd.cut(g.years,b)).changes.agg(['size','sum','mean']).round(4).to_string())
open(H+'census-output.txt','w').write('\n'.join(O)+'\n');x=ok[ok.changes][['row','P','G','Pg','type','c','what','series']].assign(tic=lambda d:d.row.map(q.tic),off_px=lambda d:d.row.map(place));x.round(4).to_csv(H+'changers.csv',index=False)
