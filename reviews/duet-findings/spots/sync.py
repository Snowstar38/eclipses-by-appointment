"""Spin against orbit for every row whose light carries a clean rotation wave (rotation.csv: two harmonics take over 60% of the variance, period under 12 d), beside circularisation/spin's 260 hosts and Hut's (1981) pseudo-synchronous spin.
Run from the repository root:  python3 reviews/duet-findings/spots/sync.py > reviews/duet-findings/spots/sync-output.txt   (5 s)"""
from spin import *
C=pd.read_csv(F+'../../catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');r=pd.read_csv(H+'rotation.csv').set_index('row_id');s=pd.read_csv(F+'circularisation/spin/spin.csv').drop_duplicates('row_id').set_index('row_id');st=pd.read_csv(H+'stars.csv')
r['e']=pd.to_numeric(C.gaia_eccentricity.reindex(r.index),errors='coerce');q=r[(r.quality>.6)&(r.Prot<12)&(r.amplitude>.0008)&(r.sectors>1)].copy();q=q[~q.index.isin(pd.read_csv(H+'other-star.csv').row_id)]  # waves of neighbours
q['x']=q.Prot/q.P
both=q.index.intersection(s.index);a=q.x[both]/s.x[both];print(f'{len(q)} rows with a clean wave; {len(both)} also in circularisation/spin: same period within 6% in {(np.abs(a-1)<.06).mean():.2f}, half or double in {((np.abs(a-.5)<.04)|(np.abs(a-2)<.12)).mean():.2f}')
print('\n    P (d)     rows   locked (within 5%)   half the orbit   slower   faster   median spin/orbit period of the rest')
n=~(np.abs(q.x-.5)<.04)
for lo,hi in((1,2),(2,3),(3,4),(4,6),(6,8),(8,11),(11,16),(16,70)):
    v=q[q.P.between(lo,hi)];l=np.abs(v.x-1)<.05;h=np.abs(v.x-.5)<.03
    if len(v): print(f'  {lo:3d}-{hi:<3d}   {len(v):5d}      {l.mean():.2f}               {h.mean():.2f}          {((v.x>1.05)).mean():.2f}     {((v.x<.95)&~h).mean():.2f}     {v.x[~l&~h].median():.2f}')
def hut(e): e2=e*e;return (1+3*e2+3/8*e2**2)*(1-e2)**1.5/(1+7.5*e2+45/8*e2**2+5/16*e2**3)          # period of pseudo-synchronous spin over the orbit's
t=st[(st.kind==0)&~st.aside].set_index('row_id');own=t.index[(t.ratio<-3*t.err)&(t.ratio>-9)]
print('\neccentric rows (e over 0.1): spin period over the orbit\'s, and over Hut\'s; * = the eclipses\' lean shows that the eclipsed star itself makes the wave');v=q[(q.e>.1)&(q.P<30)].copy();v['h']=v.x/hut(v.e)
for i,x in v.sort_values('e').iterrows(): print(f'  {i:6s} P {x.P:8.4f} e {x.e:.3f}  spin {x.Prot:6.3f} d  /orbit {x.x:.3f}  /Hut {x.h:.2f}  wave {1e3*x.amplitude:.1f} ppt quality {x.quality:.2f} {"*" if i in own else ""}')
from scipy.stats import spearmanr;w=v[(v.P<13)];print('  P < 13 d:',len(w),'rows; spin/orbit falls with e: Spearman %.2f, p %.1g; median over Hut %.2f (16-84%%: %.2f-%.2f)'%(*spearmanr(w.e,w.x),w.h.median(),*np.percentile(w.h,[16,84])))
u=q[(q.P>13)];print('\norbits longer than 13 d with a spin under 12 d:');[print(f'  {i:6s} P {x.P:8.4f} e {x.e if x.e==x.e else float("nan"):.3f}  spin {x.Prot:6.3f} d  wave {1e3*x.amplitude:.1f} ppt quality {x.quality:.2f} {"*" if i in own else ""}') for i,x in u.sort_values("Prot").iterrows()]
