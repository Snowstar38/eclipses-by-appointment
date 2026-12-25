"""R1003's solutions (r1003-solutions.json) sector by sector: where the light's misfit sits, the run of depths inside 2026's sectors 99-101, and what sectors 112-114 should show.
Run: ST=24 GAIA=1 python3 reviews/duet-findings/triples/r1003_check.py > reviews/duet-findings/triples/r1003-check-output.txt"""
import os,json,numpy as np
import switch_photodyn as S
S.setup('R1003');S.use('R1003');Z=[(q['chi2'],np.array(q['x'])) for q in json.load(open(os.path.join(S.H,'r1003-solutions.json')))];F=[S.fitted(x)[0] for _,x in Z];E=[S.seasons(x,3000,4560,9) for _,x in Z]
print('solutions:','; '.join('%d: chi2 %.0f, tilt %.0f, m1 m2 m3 %.2f %.2f %.2f, R1 R2 %.2f %.2f'%(i+1,c,S.tilt(x),x[12],x[13],x[11],x[14],x[15]) for i,(c,x) in enumerate(Z)))
for n,s in enumerate(S.SS):
    e=np.hypot(S.SG[s],3e-4);print('  sector %d: %d points, chi2 of a flat line %.0f; of each solution %s'%(S.SEC[s][0] if hasattr(S,'SEC') else n,s.sum(),(((S.Y[s]-1)/e)**2).sum(),' '.join('%.0f'%(((S.Y-f)[s]/np.hypot(e,.01*abs(1-f[s])))**2).sum() for f in F)))
V=S.EV[(S.EV[:,1]>4070)&(S.EV[:,1]<4099)]
for k,nm in((1,'primaries'),(-1,'secondaries')):
    v=V[V[:,0]==k];sl,ce=np.polyfit(v[:,1]-4086,1e3*v[:,3],1,cov=True);sd=np.sqrt(ce[0,0])*365.25
    print('sector 100 %s: seen depth change %+.0f +- %.0f ppt a year (trapezoids); solutions %s'%(nm,sl[0]*365.25,sd,' '.join('%+.0f'%(365.25*np.polyfit([q[1] for q in e if q[0]==k and 4073<q[1]<4099],[1e3*q[3] for q in e if q[0]==k and 4073<q[1]<4099],1)[0]) for e in E)))
yr=lambda t:2000+(t+2457000-2451544.5)/365.25
for a,b,n in((4035,4071,'sector 99'),(4072,4099,'sector 100'),(4100,4125,'sector 101'),(4384,4412,'sector 112'),(4412,4440,'sector 113'),(4440,4467,'sector 114')):
    print(n,'(%.2f)'%yr((a+b)/2),'primary, secondary depth, ppt:',' | '.join('%.0f %.0f'%tuple(1e3*np.mean([q[3] for q in e if q[0]==k and a<q[1]<b]) for k in(1,-1)) for e in E))
print('primaries of 2027 January:');M=[q for q in E[0] if q[0]==1 and 4400<q[1]<4420]
for o in M: print('  BTJD %.3f %s; minutes from solution 1: %s'%(o[1],S.iso(o[1]),' '.join('%+.0f'%((min((q for q in e if q[0]==1),key=lambda q:abs(q[1]-o[1]))[1]-o[1])*1440) for e in E)))
