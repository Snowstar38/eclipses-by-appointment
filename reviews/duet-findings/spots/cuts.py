"""How far the size of the lean (measured over modelled, rows with a weighed dark companion) depends on the cuts: share of the light's variance that the wave takes, longest spin allowed, and whether far rows are clipped.  All primaries with error under 1, P > 2 d, b < 1.
Run from the repository root:  python3 reviews/duet-findings/spots/cuts.py > reviews/duet-findings/spots/cuts-output.txt   (5 s)"""
from spin import *
t=pd.read_csv(H+'stars.csv');v=t[~t.aside&(t.kind==0)&(t.wave>4*t.noise)&t.pred.notna()&(t.err<1)&(t.P>2)&(t.b<1)].copy();v['f']=v.ratio/v.pred;v['e']=v.err/v.pred.abs()
print('quality  spin <   rows   mean (own scatter 0.5)   median   clipped at +-3: rows, mean')
for q in(0,.5,.6,.7,.8):
    for s in(12,14):
        x=v[(v.quality>q)&(v.Prot<s)]
        m=lambda x:(lambda w:'%5.2f +- %.2f'%((w*x.f).sum()/w.sum(),w.sum()**-.5))(1/(x.e**2+.25));k=np.abs(x.f-x.f.median())<3*np.hypot(x.e,.5);print(f'{q:5.1f}  {s:5d}  {len(x):6d}   {m(x)}          {x.f.median():5.2f}     {k.sum():4d}  {m(x[k])}')
