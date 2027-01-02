"""Gaia DR4's parallax zero point from 46,000 giants whose partners give no light: sky orbit over velocity orbit must be 1, and a shift of the parallax makes it 1 + z/parallax.
python3 zero_point.py > zero-point-output.txt     (zero-point-sky.csv: 48 patches)"""
import pandas as pd,numpy as np
d=pd.read_csv("sizes.csv.gz")
g=d[(d.m2_15>.25)&(d.m2_15<.7)&(d.r_e/d.ratio<.15)&(d.ratio>.5)&(d.ratio<1.8)].copy()
def fit(g,cols,clip=4):
    X=np.c_[tuple(cols)];s=g.r_e.values;r=g.ratio.values;k=np.ones(len(g),bool)
    for _ in range(8): W=1/s[k]**2;C=np.linalg.inv((X[k].T*W)@X[k]);b=C@((X[k].T*W)@r[k]);z=(r-X@b)/s;k=np.abs(z)<clip
    return b,np.sqrt(np.diag(C)),1.4826*np.median(abs(z)),k.sum()
o=np.ones(len(g));P=1/g.parallax;A=1/g.semi_major_axis
show=lambda n,f:print('%-26s'%n,' '.join('%.4f+-%.4f'%v for v in zip(f[0],f[1])),'scatter %.2f n %d'%f[2:])
show('scale, z/plx',fit(g,[o,P]));show('scale, z/plx, b/a',fit(g,[o,P,A]));show('scale, z/plx, err^2/a^2',fit(g,[o,P,(g.semi_major_axis_error/g.semi_major_axis)**2]));show('... + (plx err/plx)^2',fit(g,[o,P,(g.semi_major_axis_error/g.semi_major_axis)**2,(g.parallax_error/g.parallax)**2]))
for a,b in((0,.3),(.3,.5),(.5,.75),(.75,1),(1,1.5),(1.5,2.5),(2.5,4),(4,8),(8,30)):
    k=g[(g.parallax>a)&(g.parallax<=b)];show('ratio at parallax %g-%g'%(a,b),fit(k,[np.ones(len(k))]))
for a,b in((0,100),(100,200),(200,330),(330,400),(400,700),(700,1200),(1200,2000),(2000,6000)):
    k=g[(g.period>a)&(g.period<=b)];show('period %d-%d d'%(a,b),fit(k,[np.ones(len(k)),1/k.parallax]))
h=g[g.g.notna()];print(len(h))
for a,b in((3,7),(7,8),(8,9),(9,10),(10,11),(11,11.5),(11.5,12),(12,12.5)):
    k=h[(h.g>a)&(h.g<=b)];show('G %g-%g'%(a,b),fit(k,[np.ones(len(k)),1/k.parallax]))
for a,b in((.85,1.05),(1.05,1.2),(1.2,1.35),(1.35,1.6),(1.6,3)):
    k=h[(h.bp_rp>a)&(h.bp_rp<=b)];show('BP-RP %g-%g'%(a,b),fit(k,[np.ones(len(k)),1/k.parallax]))
for a,b in((.0,.1),(.1,.2),(.2,.3),(.3,.5),(.5,1),(1,3),(3,50)):
    k=h[(h.semi_major_axis>a)&(h.semi_major_axis<=b)];show('a0 %g-%g mas'%(a,b),fit(k,[np.ones(len(k)),1/k.parallax]))
for a,b in((.25,.35),(.35,.45),(.45,.55),(.55,.62),(.62,.7),(.7,.8)):
    k=d[(d.m2_15>a)&(d.m2_15<=b)&(d.r_e/d.ratio<.15)&(d.ratio>.5)&(d.ratio<1.8)];show('m2 %g-%g'%(a,b),fit(k,[np.ones(len(k)),1/k.parallax]))
print('\nby patches of the sky (HEALPix order 1, nested, equatorial), scale held at 0.9974')
g['pix']=g.source_id//2**57
def fitz(g):
    X=1/g.parallax.values;s=g.r_e.values;r=g.ratio.values-.9974;k=np.ones(len(g),bool)
    for _ in range(8): W=1/s[k]**2;v=1/(W*X[k]**2).sum();b=v*(W*X[k]*r[k]).sum();k=abs((r-b*X)/s)<4
    return b,v**.5,k.sum()
O=[]
for p,h in g.groupby('pix'):
    b,e,n=fitz(h);O.append((p,-1e3*b,1e3*e,n))
O=pd.DataFrame(O,columns='pix zero_uas err_uas giants'.split());w=1/O.err_uas**2;m=(w*O.zero_uas).sum()/w.sum();O.round(1).to_csv('zero-point-sky.csv',index=False);print('mean %.1f, chi2 %.0f for %d, spread beyond errors %.1f'%(m,(w*(O.zero_uas-m)**2).sum(),len(O)-1,np.sqrt(max(0,O.zero_uas.var()-(O.err_uas**2).mean()))))
