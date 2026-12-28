"""The spin steps tried on Kepler's eclipsing binaries (Lurie et al. 2017, J/AJ/154/250): the comb and the giants' pattern unmoved, on spin over orbit; run from the repository root: writes lurie-output.txt"""
import sys,os,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path[:0]=[H];import steps as S
r=[l.rstrip('\n').split('\t') for l in open(H+'lurie-2017.tsv') if l[0]!='#' and l.strip()][3:]
f=lambda s:float(s) if s.strip() else np.nan
v=[];P=[];K=[]
for x in r:
    if x[3].strip()!='sp': continue
    po=f(x[2]);a=[f(x[6]),f(x[7])];c=f(x[4]);m=np.nanmean(a) if np.isfinite(a).any() else c
    if not np.isfinite(m) or (np.isfinite(c) and abs(np.log(c/m))>.2): continue
    v.append(m/po);P.append(po);K.append(x[1])
v=np.array(v);P=np.array(P);print(len(v),'spins; in range',((v>.28)&(v<1.2)).sum())
rng=np.random.default_rng(3)
gg=S.pd.read_csv(H+'steps.csv');GG=gg[gg.set.str[0]=='G'].ratio.values
for nm,m in(('all',P>0),('P>8 d',P>8),('P 3-12',(P>3)&(P<12)),('P>12',P>12)):
    S.say(nm,v[m],rng,GG);w=S.inside(v[m]);D=S.draws(w,rng);g=lambda q:sum((abs(np.log(q/c))<.045) for c in(.884,.619,.442)).sum(-1);print('    pairs own places',g(w),g(D).mean().round(1),g(D).std().round(1))
print(np.histogram(S.inside(v),bins=np.arange(.28,1.24,.04)))
