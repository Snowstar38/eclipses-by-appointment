"""Where on a tidally locked star do the spots sit, and for how long?  The light's wave at the orbital period, sector by sector and spacecraft orbit by spacecraft orbit
(masses/beaming/harmonics.csv; phase 0 = primary eclipse, companion in front), less each row's median over its sectors, which takes off what is fixed: the companion's reflected light and beaming.
What is left is spots.  (1) Does the wave point along the line to the companion (0 or 180 deg) more than across it?  (2) How far has it turned 13 d later, and which way (a star that spins slower than
its orbit turns it forwards)?  (3) How alike are two sectors as a function of the time between them?  Errors: bootstrap over stars.  Control: the wave across random axes has no preferred direction by construction.
Run from the repository root:  python3 reviews/duet-findings/circularisation/spin/spot_longitudes.py > reviews/duet-findings/circularisation/spin/spot-longitudes-output.txt   (10 s)"""
import os,numpy as np,pandas as pd
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..');h=pd.read_csv(D+'/masses/beaming/harmonics.csv');c=pd.read_csv(D+'/masses/companions/companions.csv').drop_duplicates('row_id').set_index('row_id');sa=pd.read_csv(D+'/masses/companions/sample.csv').set_index('row_id')
h['P']=c.P.reindex(h.row_id).values;h['e']=sa.gaia_eccentricity.reindex(h.row_id).values;h['T']=sa.Teff.reindex(h.row_id).values;h['q']=(c.M2/c.M1).reindex(h.row_id).values
g=h.groupby('row_id');n=g.s1.transform('size');m=g[['s1','c1']].transform('median')
h['z']=(h.c1-m.c1)+1j*(h.s1-m.s1);h['za']=(h.c1a-m.c1)+1j*(h.s1a-m.s1);h['zb']=(h.c1b-m.c1)+1j*(h.s1b-m.s1);h=h[(n>=3)&(h.e<.1)&(h['T']<6700)];rng=np.random.default_rng(1)
def boot(t,f,B=300):
    d=[x for _,x in t.groupby('row_id')];v=[f(pd.concat([d[i] for i in rng.integers(0,len(d),len(d))])) for _ in range(B)];return f(t),np.std(v,axis=0)
bins=((1,2.5),(2.5,4),(4,6),(6,9),(9,12));print(len(h),'sectors of',h.row_id.nunique(),'rows with three or more sectors, e < 0.1, Teff < 6,700 K\n')
print('1. mean cos of twice the wave\'s angle to the companion: +1 all along the line, -1 all across it, 0 no preference (waves over 3 sigma)')
s=h[abs(h.z)>3*h.e1]
for a,b in bins+((1,6),(1,12)): t=s[s.P.between(a,b)];v,e=boot(t,lambda t:np.cos(2*np.angle(t.z)).mean());print(f'  {a}-{b} d: {len(t):5d} sectors {t.row_id.nunique():4d} rows  {v:+.3f} +- {e:.3f}')
t=s[(s.P<6)&(s.q>.5)];v,e=boot(t,lambda t:np.cos(2*np.angle(t.z)).mean());print(f'  under 6 d, companion over half the mass: {t.row_id.nunique()} rows {v:+.3f} +- {e:.3f}')
print('\n2. turn of the wave between the two halves of a sector, 13 d apart: mean cosine (1 = stays put), mean sine (sign = direction), and the median slip of the spin against the orbit')
t2=h[np.minimum(abs(h.za),abs(h.zb))>3*h.e1].copy();t2['d']=np.angle(t2.zb/t2.za)
for a,b in bins: t=t2[t2.P.between(a,b)];v,e=boot(t,lambda t:np.array([np.cos(t.d).mean(),np.sin(t.d).mean(),np.median(t.d/2/np.pi*t.P/13)]));print(f'  {a}-{b} d: {len(t):5d} sectors {t.row_id.nunique():4d} rows  cos {v[0]:.2f} +- {e[0]:.2f}  sin {v[1]:+.2f} +- {e[1]:.2f}  slip {1e2*v[2]:+.2f} +- {1e2*e[2]:.2f} %')
print('\n3. two sectors of one star: mean cosine between their waves, by the days between them (the median taken off makes unrelated sectors average about -1/(n-1))')
R=[]
for k,x in s.groupby('row_id'):
    x=x.sort_values('sector');S=x.sector.values;Z=x.z.values/abs(x.z.values);f=-1/(max(len(h[h.row_id==k]),2)-1)
    for i in range(len(x)):
        for j in range(i): R.append((k,x.P.iloc[0],27.0*(S[i]-S[j]),(Z[i]*Z[j].conjugate()).real,f))
R=pd.DataFrame(R,columns=['row_id','P','lag','c','base'])
for a,b in((1,4),(4,8),(8,12)):
    o=[]
    for u,w in((20,30),(50,60),(75,115),(130,340),(600,830),(1000,3000)):
        t=R[R.P.between(a,b)&R.lag.between(u,w)]
        if t.row_id.nunique()>7: v,e=boot(t,lambda t:np.array([t.c.mean(),t.base.mean()]),100);o.append(f'{u}-{w} d {v[0]:+.2f} +- {e[0]:.2f} (unrelated {v[1]:+.2f}; {t.row_id.nunique()} rows)')
    print(f'  {a}-{b} d:  '+';  '.join(o))
