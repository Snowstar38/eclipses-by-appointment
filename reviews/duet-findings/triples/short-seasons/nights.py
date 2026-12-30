"""R9427's three readings against ASAS-SN visit by visit (r9427-nights.csv.gz, the house's; each visit against its own camera and season), which no fit has seen.   python3 nights.py > r9427-nights-output.txt"""
import sys;sys.argv=['x'];import seasons as S,json,numpy as np,pandas as pd
d=pd.read_csv(S.H+'r9427-nights.csv.gz').sort_values('btjd');t=d.btjd.values;y=1-10**(-.4*d.depth_mmag.values/1e3);e=np.maximum(d.err_mmag.values/1086,.012);yr=2014.94+t/365.25;w=1/e**2;c=lambda m:(((y-m)/e).clip(-5,5)**2).sum();print('%d visits, no eclipses: chi2 %.0f (25 at most a visit)'%(len(t),c(0*y)))
for f,v in json.load(open(S.H+'solutions.json'))['9427'].items():
    X=S.Star('9427');X.T=t;X.n=len(t);X.span=min(t.min(),X.TE)-5,max(t.max(),X.TE)+5;b=1-X.light(np.array(v[1]))[0];u=b>.003
    print('%s: TESS %.0f, ASAS-SN %.0f; light lost, seen for foretold (visits): '%(f,v[0],c(b))+', '.join('%d %.1f+-%.1f%% for %.1f (%d)'%(Y,100*(w*y)[i].sum()/w[i].sum(),100/np.sqrt(w[i].sum()),100*(w*b)[i].sum()/w[i].sum(),i.sum()) for Y in range(2014,2027) for i in [u&(yr>=Y)&(yr<Y+1)] if i.sum()))
