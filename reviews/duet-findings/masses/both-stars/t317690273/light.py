"""TIC 317690273's three whole eclipses from TESS's full-frame cubes, 10-min steps, 1.6-pixel aperture -> light.csv; and the days where the other conjunction falls.   python3 light.py > light-output.txt (4 min, network)"""
import os,sys,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../../triples/tipping',H+'../../../ffi-pixels',H+'../../../novelty'];import cut as lk
TIC,ra,de=317690273,88.76747,-16.97187;P=80.552845;O=[]
from concurrent.futures import ThreadPoolExecutor
S=(6,33,87,98,107,108,109,110)
with ThreadPoolExecutor(8) as p: list(p.map(lk.fetch1,[(TIC,ra,de,s) for s in S]))
for s in S:
    t,y,c,bg,*_=lk.lc(os.path.expanduser(f'~/.cache/duet-tipping/{TIC}-{s}.npz'),ra,de,cad=10.);ok=bg<np.median(bg)+20*1.48*np.median(abs(bg-np.median(bg)));t,y=t[ok],y[ok]/np.median(y[ok])
    for k in range(-12,30):
        tc=2216.457+k*P;i=abs(t-tc)<1.3
        if i.sum()>150: d=t[i]-tc;o=abs(d)>.45;q=np.polyfit(d[o],y[i][o],1);z=y[i]/np.polyval(q,d);e=1.48*np.median(abs(np.diff(z[o])))/2**.5;print(f'sector {s} eclipse {k}: depth {1-np.median(z[abs(d)<.02]):.4f}, step noise {e*1e6:.0f} ppm, shoulders {np.std(z[o])*1e6:.0f}');O+=[(k,s,a,b) for a,b in zip(t[i],z)]
        elif i.sum()>20: print(f'sector {s} eclipse {k}: part only, lowest {y[i].min():.3f}')
        for ph in np.arange(0,1,.02):   # any other eclipse, by phase
            a=tc+ph*P;j=abs(t-a)<.8
            if .05<ph<.97 and j.sum()>60: d=t[j]-a;q=np.polyfit(d[abs(d)>.4],y[j][abs(d)>.4],1) if (abs(d)>.4).sum()>10 else np.polyfit(d,y[j],1);m=1-np.median((y[j]/np.polyval(q,d))[abs(d)<.15]) if (abs(d)<.15).sum()>5 else np.nan;print(f'   phase {ph:.2f} (s{s}, BTJD {a:.1f}): {m*1e3:.1f} ppt') if m>.003 or .15<ph<.2 else 0
np.savetxt(H+'light.csv',O,delimiter=',',fmt=['%d','%d','%.5f','%.6f'],header='eclipse,sector,btjd,light',comments='')
