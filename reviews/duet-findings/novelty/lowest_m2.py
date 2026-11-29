"""Lowest companion masses among the counted systems' Gaia single-lined orbits.
Run from the repository root:
  python3 reviews/duet-findings/novelty/lowest_m2.py
Every review gaia.json under reviews/ whose path names a counted system's TIC (overview/systems.csv)
gives its Gaia SB1 K1, P and e; with TIC's mass for the host (1 Msun where TIC has none) and sin i = 1
(the systems eclipse), the companion mass follows from the mass function. Writes lowest-m2.csv.
"""
import json, glob, os, re, pandas as pd, numpy as np
sysd=pd.read_csv('overview/systems.csv'); sysd=sysd[sysd.count_included.astype(str).str.lower()=='true']
tics=set(sysd.tic.astype(str))
rows={}
for f in glob.glob('reviews/**/gaia.json',recursive=True):
    try: g=json.load(open(f))
    except Exception: continue
    for n in g.get('nss',[]) if isinstance(g,dict) else []:
        sid=n.get('source_id'); 
        if n.get('nss_solution_type') not in ('SB1','SB1C','AstroSpectroSB1','SB2','SB2C'): continue
        # tic from path
        mm=re.findall(r'/(\d{6,10})/',f)
        tic=next((x for x in mm if x in tics),None)
        if tic is None: continue
        K=n.get('semi_amplitude_primary'); 
        if not K: continue
        rows.setdefault(tic,dict(tic=int(tic),typ=n['nss_solution_type'],P=float(n['period']),K1=float(K),eK=float(n.get('semi_amplitude_primary_error') or 'nan'),
             e=float(n.get('eccentricity') or 0),sig=float(n.get('significance') or 'nan'),K2=n.get('semi_amplitude_secondary') or '',src=f))
d=pd.DataFrame(rows.values()); print(len(d), d.typ.value_counts().to_dict())
d=d.merge(sysd[['review_id','tic','tier']],on='tic')
t=pd.read_csv('reviews/duet-findings/masses/tic-records.csv').set_index('ID')
d['M1']=d.tic.map(t['mass']); d['R1']=d.tic.map(t['rad'])
d['f']=1.036149e-7*(1-d.e**2)**1.5*d.K1**3*d.P
def m2(f,m1):
    x=(f*m1**2)**(1/3)
    for _ in range(40): x=(f*(m1+x)**2)**(1/3)
    return x
d['M2']=[m2(f,(M if M==M else 1.0)) for f,M in zip(d.f,d.M1)]
d=d[d.K2=='']
print(f'{len(d)} single-lined orbits, {d.M1.notna().sum()} with a TIC mass; companion masses below 0.15 Msun:')
pd.set_option('display.width',250)
d.sort_values('M2')[['review_id','tier','tic','typ','P','K1','eK','e','sig','M1','R1','M2','src']].round(5).to_csv('reviews/duet-findings/novelty/lowest-m2.csv',index=False)
print(d.sort_values('M2').query('M2 < 0.15')[['review_id','tier','tic','typ','P','K1','eK','e','sig','M1','R1','M2']].to_string())
