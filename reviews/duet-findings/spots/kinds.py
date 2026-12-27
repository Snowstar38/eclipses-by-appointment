"""The leans of turning-light-stars.csv against beaming's prediction (turning and orbital motion both in), by how wide the eclipse is and how alike the two stars are.
Run from the repository root:  python3 reviews/duet-findings/spots/kinds.py > reviews/duet-findings/spots/kinds-output.txt   (10 s, after turning_light_sum.py)"""
from turning_light_sum import *
p=t[t.kind==0].copy();p['J']=(t[t.kind==1].set_index('row_id').D.reindex(p.row_id).values/p.D).fillna(0);p['wide']=p.W/p.P
for lo,hi in((0,.1),(.1,.14),(.14,.2),(.2,.3)): show(p[p.wide.between(lo,hi)],f'eclipse {lo}-{hi} of the orbit')
for lo,hi in((0,.1),(.1,.3),(.3,.7),(.7,1.1)): show(p[p.J.between(lo,hi)],f'second eclipse {lo}-{hi} of the first')
for lo,hi in((0,.05),(.05,.15),(.15,.35),(.35,1)): show(p[p.D.between(lo,hi)],f'depth {lo}-{hi}')
