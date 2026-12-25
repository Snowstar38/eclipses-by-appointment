"""R3227's eclipse times and depths with and without Gaia DR4's third star: the best three-body solution (switch-R3227.json), and the same pair refitted with next to no third star.
Run: python3 reviews/duet-findings/triples/r3227_null.py > reviews/duet-findings/triples/r3227-null-output.txt"""
import os,json,numpy as np
import switch_photodyn as S
S.setup('R3227');S.TE,S.DE=.001,.03;p=np.array(json.load(open(os.path.join(S.H,'switch-R3227.json')))['x'])
def tell(n,x):
    r=S.times(x,False);O=[o for o in S.times(x,full=True) if o[0]];print('%s: chi2 of %d eclipses %.1f in times, %.1f in depths'%(n,len(O),(r[0::2]**2).sum(),(r[1::2]**2).sum()))
    for o in O: print('   %+d BTJD %.3f  O-C %+5.1f min  depth %.1f ppt, model %.1f'%(o[0],o[1],o[2]*1440,1e3*o[3],1e3*o[4]))
q=S.lsq(p,60);tell('with the third star',q.x)
S.HI[11]=.0501;S.LO[11]=.05;S.HI[7]=S.HI[8]=1e-3;S.LO[7]=S.LO[8]=-1e-3;S.LO[5],S.HI[5]=1400,1500;best=None
for i in(86,94,84.7,95.3):
    y=p.copy();y[11]=.05;y[5]=1450;y[7]=y[8]=0;y[4]=i;z=S.lsq(y,60)
    if best is None or z.cost<best.cost: best=z
tell('pair alone',best.x)
