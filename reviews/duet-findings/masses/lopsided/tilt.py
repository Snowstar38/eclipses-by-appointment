"""Lopsided eclipses: does the light sit lower on one side of mid-eclipse than on the other, sector after sector?  A star that spins fast is darker round its equator; if its spin axis leans across the orbit, the
companion covers unequal halves and the eclipse comes out tilted (DI Herculis).  Spots do the same for a while and then move.
Every whole primary and secondary of the rows timed in timing/light-travel and timing/orbits-turning, with their own symmetric templates (fit.py's shape): each sector's eclipses are fitted with a straight
baseline per eclipse, the template, its time derivative (a shift) and the template times u, u running from -1 at the start to +1 at the end.  tilt = that last coefficient over the depth: +0.02 means the second half
2% of the depth deeper at its end.  Writes sectors.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/lopsided/tilt.py   (after both download.py scripts; about 3 min on 4 cores)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../../timing/light-travel')
from fit import *
H=os.path.dirname(os.path.abspath(__file__))+'/';TI=H+'../../timing/';INJ=float(os.environ.get('INJ',0))   # INJ=0.05: the same tilt put into every eclipse, for a test
def tilt(ev,W,tau,c,dt):
    A=[];Y=[];keep=None;h=W/200
    for it in range(4):
        A=[];Y=[]
        for e in ev:
            x=e[2];S=lambda z:shape(z-dt,W,tau,c,e[4]);T=S(x);M=proj(x,np.c_[-T,(S(x+h)-S(x-h))/(2*h),-T*(x-dt)*2/W,e[3]]);A.append(M[:,:3]);Y.append(M[:,3])
        a=np.vstack(A);y=np.concatenate(Y);k=np.ones(len(y),bool)
        for _ in range(2): co=np.linalg.lstsq(a[k],y[k],rcond=None)[0];r=y-a@co;s=1.4826*np.median(np.abs(r[k]));k=np.abs(r)<5*max(s,1e-9)
        if co[0]<=0: return None
        dt+=float(np.clip(co[1]/co[0],-.05*W,.05*W))
        if abs(co[1]/co[0])<1e-6: break
    n=k.sum()-3-2*len(ev)
    if n<12: return None
    s=np.sqrt((r[k]**2).sum()/n);rr=r[k];rho=np.corrcoef(rr[1:],rr[:-1])[0,1];be=np.sqrt((1+max(rho,0))/(1-min(max(rho,0),.8)));cv=np.linalg.inv(a[k].T@a[k])*s*s*be**2
    return co[2]/co[0],np.sqrt(cv[2,2])/co[0],co[0],np.sqrt(cv[0,0]),dt
def job(r):
    L=load(int(r.tic));O=[]
    if not L: return O
    for kd,W,tau,c,ph in((0,r.W,r.tau,r.c,0.),(1,r.W2,r.tau2,r.c2,r.phase)):
        if not W==W or not ph==ph: continue
        tau=r.tau if tau!=tau else tau;c=r.c if c!=c else c
        for s,g in group(events(L,r.P,r['T0'],ph,W*1.05)).items():
            if INJ: g=[(q,m,x,y-INJ*(r.d_pri if kd==0 else r.d_sec)*shape(x,W,tau,c,ex)*x*2/W,ex,c0) for q,m,x,y,ex,c0 in g]
            z0=secfit(g,W,tau,c,0.) or secfit(g,W,tau,c,.15*W) or secfit(g,W,tau,c,-.15*W)
            if not z0 or z0[2]/z0[3]<12: continue
            try: z=tilt(g,W,tau,c,z0[0])
            except Exception: continue
            if z and abs(z[4])<.4*W: O.append(dict(row_id=r.row_id,kind=kd,sector=s,n=len(g),cad=round(g[0][4]*1440,1),t=np.mean([e[5] for e in g]),tilt=z[0],err=z[1],D=z[2],D_e=z[3],dt=z[4]*1440))
    return O
def table():
    a=pd.read_csv(TI+'light-travel/stars.csv').set_index('row_id');s=pd.read_csv(TI+'light-travel/sample.csv').drop_duplicates('row_id').set_index('row_id');a['T0']=s.T0.reindex(a.index);a['phase']=.5+a.dt2/86400/a.P;a['c2']=a.c
    b=pd.read_csv(TI+'orbits-turning/stars.csv').set_index('row_id');a=a[~a.index.isin(b.index)|a.W2.notna()];b=b[~b.index.isin(a.index)];o=pd.concat([a,b]);o=o[o.W.notna()];q=pd.concat([s,pd.read_csv(TI+'orbits-turning/sample.csv').drop_duplicates('row_id').set_index('row_id')]);q=q[~q.index.duplicated()];o['tic']=q.tic.reindex(o.index);return o.reset_index()
if __name__=='__main__':
    o=table();print(len(o))
    if len(sys.argv)>1: o=o.iloc[::int(sys.argv[1])]
    with Pool(4) as p: R=[x for v in p.imap_unordered(job,[r for _,r in o.iterrows()],chunksize=8) for x in v]
    if INJ: v=pd.DataFrame(R);v=v[v.err<.05];w=1/v.err**2;print('injected',INJ,': weighted mean recovered %.4f +- %.4f over %d sector fits'%((v.tilt*w).sum()/w.sum(),w.sum()**-.5,len(v)));sys.exit()
    d=pd.DataFrame(R).sort_values(['row_id','kind','sector']);d.round(5).to_csv(H+'sectors.csv',index=False,lineterminator='\n');print(len(d),'sector fits,',d.groupby(['row_id','kind']).ngroups,'eclipses')
