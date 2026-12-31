"""place.py's measure put to the pair's second eclipses, whose place is known: how far off it can be.   python3 control.py -> control-output.txt"""
from place import *;L.clear()
for s in S:
    t,y,c,bg,xy,R=light(s,10.);ok=np.isfinite(y);G=lambda p:[m for m in(T0+(n+p)*P for n in range(int((t[0]-T0)/P)-2,int((t[-1]-T0)/P)+2)) if ((t>m-.45)&(t<m-.1)).sum()>=15 and ((t<m+.45)&(t>m+.1)).sum()>=15 and (abs(t-m)<.05).sum()>=5]
    if not G(0): continue
    K=np.mean([diff(t,c,ok,m,.08,.05)[0] for m in G(0)],0);w=R<3.2;gy,gx=np.gradient(K);O=[]
    for m in G(PS):
        D,e=diff(t,c,ok,m,.11);A=np.c_[K[w],-gx[w],-gy[w],np.ones(w.sum())]/e[w][:,None];q=np.linalg.lstsq(A,D[w]/e[w],rcond=None)[0];O.append((q[1]/q[0],q[2]/q[0]))
    say(f's{s}: '+' '.join('%+.3f,%+.3f'%o for o in O))
open(H+'control-output.txt','w').write('\n'.join(L)+'\n')
