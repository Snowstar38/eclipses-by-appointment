"""Row by row means of sectors.csv, and what they say: how lopsided the eclipses are beyond their errors, by colour, and which rows stand out.
Run from the repository root:  python3 reviews/duet-findings/masses/lopsided/summary.py > reviews/duet-findings/masses/lopsided/summary-output.txt"""
import os,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';D=H+'../../'
d=pd.read_csv(H+'sectors.csv');d=d[d.err>0];o=pd.read_csv(D+'timing/orbits-turning/turning.csv').set_index('row_id');h=pd.read_csv(D+'masses/inverted/hosts.csv').drop_duplicates('row_id').set_index('row_id');R=[]
for (r,k),g in d.groupby(['row_id','kind']):
    e=np.hypot(g.err,.003);w=1/e**2;m=(g.tilt*w).sum()/w.sum();c=(((g.tilt-m)/e)**2).sum()/max(len(g)-1,1);R.append(dict(row_id=r,eclipse='second' if k else 'primary',sectors=len(g),years=np.ptp(g.t)/365.25,tilt=m,err=w.sum()**-.5*max(1,c**.5),chi2=c,depth=g.D.median(),same_sign=(np.sign(g.tilt)==np.sign(m)).mean()))
R=pd.DataFrame(R).set_index('row_id');R['z']=R.tilt/R.err;R['P']=o.P.reindex(R.index).fillna(h.P.reindex(R.index));R['e']=o.e.reindex(R.index).fillna(h.e.reindex(R.index));R['colour']=h.col.reindex(R.index);R.round(4).to_csv(H+'rows.csv',lineterminator='\n')
u=R[R.sectors>=3];print(len(R),'eclipses,',len(u),'in three or more sectors; z has 16-84% at',*u.z.quantile([.16,.84]).round(2),'; beyond 5:',(u.z.abs()>5).sum())
def scatter(q):
    f=lambda s:(q.tilt**2/(q.err**2+s*s)+np.log(q.err**2+s*s)).sum();g=np.linspace(0,.03,601);v=np.array([f(s) for s in g]);i=v.argmin();return g[i],g[v<v.min()+4].max()
c=u[(u.e.fillna(0)<.05)&~u.index.isin(['R3589','R836','R1314'])]          # R3589: a neighbour's 1.155-d pair in the light; R836: a giant's slow waves
for n,q in(('near-circular (e < 0.05)',c),('  known to 1% of the depth',c[c.err<.01]),('  BP-RP < 0.6',c[c.colour<.6]),('  0.6-0.9',c[c.colour.between(.6,.9)]),('  > 0.9',c[c.colour>.9]),('  primaries over 3% deep',c[(c.depth>.03)&(c.eclipse=='primary')])): s=scatter(q);print(f'{n:30s}{len(q):5d}  scatter beyond the errors {s[0]:.4f} of the depth, under {s[1]:.4f} (2 sigma)')
print('\nbeyond 4 sigma');print(u[u.z.abs()>4].sort_values('z',key=abs,ascending=False).round(3).to_string())
