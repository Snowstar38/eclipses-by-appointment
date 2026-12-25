"""The next eclipses of a switching or fading pair under every solution of its light (switch_photodyn.py's cache, or <row>-solutions.json here): times, depths, and the mean depth a year.
Run: python3 reviews/duet-findings/triples/next_eclipses.py R1692 4400 4800 2024,2027,2029,2031,2033,2036 [largest chi2 above the best]"""
import os,sys,json,numpy as np
import switch_photodyn as S
r,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);Y=[int(v) for v in sys.argv[4].split(',')];cut=float(sys.argv[5]) if len(sys.argv)>5 else 20
S.setup(r);f=os.path.join(S.H,f'{r.lower()}-solutions.json');yr=lambda t:2000+(t+2457000-2451544.5)/365.25
Z=[(q['chi2'],np.array(q['x'])) for q in json.load(open(f))];Z=[z for z in Z if z[0]<Z[0][0]+cut];E=[S.seasons(x,a,b,9) for _,x in Z]
print(r,'solutions:','; '.join('%d: chi2 %.1f, tilt %.1f, m3 %.2f'%(i+1,c,S.tilt(x),x[11]) for i,(c,x) in enumerate(Z)))
for o in E[0]:
    N=[min((q for q in e if q[0]==o[0]),key=lambda q:abs(q[1]-o[1])) for e in E];print('  %+d BTJD %.3f %s  minutes from solution 1: %s  depth, ppt: %s'%(o[0],o[1],S.iso(o[1]),' '.join('%+.0f'%((n[1]-o[1])*1440) for n in N),' '.join('%.0f'%(1e3*n[3]) for n in N)))
E=[S.seasons(x,3000,9000,9) for _,x in Z]
for y in Y: print('  %d mean primary depth, ppt: %s'%(y,' '.join('%.0f'%(1e3*np.mean([q[3] for q in e if q[0]==1 and abs(yr(q[1])-y-.5)<.5])) for e in E)))
