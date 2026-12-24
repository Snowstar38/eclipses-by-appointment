"""The lobe-filling fits under other assumptions: a fifth of the light from elsewhere, stronger and weaker gravity darkening on either star, other limb darkening on the hot star, a hot star of 1.3 times
the main-sequence mass. For each: chi2 of the best fit, its rise at 0.75 of the lobe, fill, M2, R2. Reads fits/, writes variants.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/variants.py R3350 ... > reviews/duet-findings/masses/donors/variants-output.txt"""
import sys,os,json,numpy as np,pandas as pd
ids=sys.argv[1:];sys.argv=sys.argv[:1];import roche as M,ellc
from multiprocessing import Pool
V=dict(base={},third_light_20=dict(l3=.25),gd_hot_low=dict(b1=.6),gd_hot_high=dict(b1=1.4),gd_cool_low=dict(b2=.5),gd_cool_high=dict(b2=2.),limb_hot=dict(ld=[.30,.20]),mass_up=dict(m=1.3))
def mk(v):
    def model(p,ph,T1,vary=None):
        r1,fill,inc,q,sb,heat,sh=p;T2=min(max(4500.,T1*.6),6000.);ld1=v.get('ld') or ([.17,.27] if T1>7200 else [.24,.29])
        f=ellc.lc(ph-sh,radius_1=r1,radius_2=fill*M.rl(q),sbratio=sb,incl=inc,t_zero=0,period=1,q=q,shape_1='roche',shape_2='roche',ld_1='quad',ld_2='quad',ldc_1=ld1,ldc_2=[.40,.22],
            gdc_1=v.get('b1',1)*M.gd(T1,.25 if T1>7200 else .1),gdc_2=v.get('b2',1)*M.gd(T2,.08),heat_2=heat,grid_1='sparse',grid_2='sparse',verbose=0)
        return f+v.get('l3',0)*np.median(f)
    return model
MS=M.MS.copy()
def job(a):
    r,n=a;v=V[n];o=json.load(open(os.path.join(M.H,'fits',r+'.json')));t=np.loadtxt(os.path.join(M.H,'fits',r+'.txt'));M.model=mk(v);M.MS=MS*np.array([1,v.get('m',1)]);tie=(o['P'],o['K1'])
    st=[o['p'],[.22,.97,66,.2,.15,.5,0]];b=M.fit(t[:,0],t[:,1],t[:,2],o['T1'],starts=st,tie=tie);c=M.fit(t[:,0],t[:,1],t[:,2],o['T1'],{1:.75},[list(b[1]),st[1]],tie);m=M.phys(b[1],*tie)
    return dict(row_id=r,variant=n,chi2=b[0],rise75=c[0]-b[0],fill=b[1][1],q=b[1][3],r1=b[1][0],M1=m[0],M2=m[1],R1=m[2],R2=m[3])
if __name__=='__main__':
    with Pool(4) as p: d=pd.DataFrame(p.map(job,[(r,n) for r in ids for n in V],chunksize=1))
    d.round(4).to_csv(os.path.join(M.H,'variants.csv'),index=False,lineterminator='\n')
    for r in ids:
        q=d[d.row_id==r];print(f"{r}: fill {q.fill.min():.2f}-{q.fill.max():.2f}, M2 {q.M2.min():.2f}-{q.M2.max():.2f}, R2 {q.R2.min():.2f}-{q.R2.max():.2f} | chi2, rise at 0.75: "+'; '.join(f'{a} {b:.0f} +{c:.0f}' for a,b,c in zip(q.variant,q.chi2,q.rise75)))
