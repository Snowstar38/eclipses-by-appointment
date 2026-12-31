"""The two-day dip of sector 43 that the search smoothed away: the outer planet of J. A. Orosz's talk crossing the bright star, over one of the pair's second eclipses.   python3 outer.py -> outer-output.txt (after fetch.py)"""
from lcs import *
L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a));A={r:light(43,10.,r) for r in(1.6,2.6,3.2)};t,bg=A[2.6][0],A[2.6][3];tc=T0+round((2480.9-T0)/P-PS)*P+PS*P
ok=(abs(fo(t))>.12)&(abs(fo(t,PS))>.12);out=ok&((t>2477.2)&(t<2479.2)|(t>2482.6)&(t<2484.2));z={r:1e3*(A[r][1]/np.polyval(np.polyfit(t[out]-2481,A[r][1][out],1),t-2481)-1) for r in A}
deep=ok&(t>2480.3)&(t<2481.5);say('depth ppt, middle 1.2 d, by aperture:',' '.join('%.1f px %.2f'%(r,-np.median(z[r][deep])) for r in A),'; scatter outside %.2f'%(1.48*np.median(abs(z[2.6][out]))),'; sky inside %.1f, outside %.1f'%(np.median(bg[deep]),np.median(bg[out])))
h=np.median(z[2.6][deep])/2;s=np.array([np.median(z[2.6][ok&(abs(t-x)<.03)]) if (ok&(abs(t-x)<.03)).sum()>2 else np.nan for x in t]);lo=t[(t<2480.4)&(s>h)].max();hi=t[(t>2481.4)&(s<h)].max();say('half depth at BTJD %.2f and %.2f: %.1f h, middle %.2f'%(lo,hi,24*(hi-lo),(lo+hi)/2))
say('second eclipse of the pair inside it at %.3f'%tc,'; dip of 2928.253 comes %.1f d after the middle'%(2928.253-(lo+hi)/2));open(H+'outer-output.txt','w').write('\n'.join(L)+'\n')
