"""R2776's primary and secondary depths from 2002 to 2024 by the solutions of switch_photodyn.py, and every eclipse of 2004-2022 (r2776-past.csv) for older surveys to test.
Run: GAIA=1 python3 reviews/duet-findings/triples/r2776_past.py > reviews/duet-findings/triples/r2776-past-output.txt"""
import os,json,numpy as np,switch_photodyn as S
S.setup('R2776');Z=json.load(open(os.path.join(S.H,'r2776-solutions.json')));K=[]
for c,x in Z:
    if all(abs(S.tilt(x)-S.tilt(z[1]))>1 for z in K): K.append((c,x))
yr=lambda t:2000+(t+2457000-2451544.5)/365.25;O=[S.seasons(np.array(x),-5500,3500) for c,x in K];print('solutions (chi2, tilt):',[(round(c,1),round(S.tilt(x),1)) for c,x in K]);print('mean depth by year, ppt: primary (star 1 behind) / secondary')
for y in range(2002,2024): print(y,'   '.join('%3.0f/%3.0f'%tuple(1e3*np.mean([o[3] for o in q if o[0]==k and y<=yr(o[1])<y+1]) for k in(1,-1)) for q in O))
with open(os.path.join(S.H,'r2776-past.csv'),'w') as f:
    f.write('kind,utc_mid,'+','.join('btjd_%d,depth_%d'%(j,j) for j in range(1,len(O)+1))+'\n')
    for o in O[0]:
        if not 2004<yr(o[1])<2022.6: continue
        w=[min((u for u in q if u[0]==o[0]),key=lambda u:abs(u[1]-o[1])) for q in O];f.write('%s,%s,'%('P' if o[0]>0 else 'S',S.iso(o[1]))+','.join('%.3f,%.3f'%(u[1],u[3]) for u in w)+'\n')
