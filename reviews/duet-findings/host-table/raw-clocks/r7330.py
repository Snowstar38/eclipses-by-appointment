"""R7330 (TIC 462926299): all its eclipses in the raw light, on 24.327 d and on the tabled 19.726 d -> r7330-output.txt.   python3 r7330.py (after ../../circumbinary/raw-search/light.py)"""
import os,sys;H2=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H2+'../../circumbinary/raw-search')
from events import *
r='R7330';a=q.loc[r];S=series(r);L=[];say=lambda *z:(L.append(' '.join(map(str,z))),print(*z))
def lost(s,t,h):
    Z=find(r,s);y=light(Z[r].astype(float),Z[r+'|xy'])[0];x=abs(S[s][0]-t);return np.median(y[(x>.7*h/24)&(x<.7*h/24+.4)])-np.median(y[x<.12*h/24])
E=[]
for c in (1630.924,1635.465,2385.076,2389.62,3771.73,3776.216,3796.057):
    s=[k for k,v in S.items() if v[0][0]<c<v[0][-1]]
    z=tt(*S[s[0]],c,4.2/24) if s else None
    if z and z[2]>8 and z[1]<.02: E.append((s[0],)+z);say('s%d BTJD %.4f +- %.4f  %.0f ppt %.1f h, light lost %.0f'%(E[-1][:5]+(lost(s[0],z[0],z[3]),)))
    else: say(c,'not covered' if z is None else 'no clean eclipse')
for P,T in ((24.327325,2385.0732),(19.7261476,2385.0578)):
    say('on',P,'d the phases are',' '.join('%.4f'%(((x[1]-T)/P+.02)%1-.02) for x in E))
    for s,(t,y,ok) in S.items():
        for n in range(int((t[0]-T)/P)-1,int((t[-1]-T)/P)+2):
            x=T+n*P
            if t[0]+.1<x<t[-1]-.1 and (ok&(abs(t-x)<.1)).sum()>5: i=ok&(abs(t-x)<.035);o=ok&(abs(t-x)>.12)&(abs(t-x)<.4);say('   window %.2f in sector %d: %.0f ppt'%(x,s,1e3*(1-np.median(y[i])/np.median(y[o]))))
open(H2+'r7330-output.txt','w').write('\n'.join(L)+'\n')
