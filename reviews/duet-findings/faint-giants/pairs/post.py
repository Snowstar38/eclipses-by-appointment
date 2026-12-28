"""k, masses and forecasts of the stars whose clock follows Gaia, Gaia's own errors let in."""
import sys,os,pickle;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np,pandas as pd,oc,bls
from types import SimpleNamespace as SN
from concurrent.futures import ProcessPoolExecutor
V=bls.W;N=4000
def draws(r,n,rng):
    e0=r.eccentricity if np.isfinite(r.eccentricity) else 0.;w0=r.arg_periastron if np.isfinite(r.arg_periastron) else 0.;ew=r.arg_periastron_error if np.isfinite(r.arg_periastron_error) else 1.;ew=min(ew,60)
    dw=rng.normal(0,ew,n);P=r.period+rng.normal(0,r.period_error,n);e=np.clip(e0+rng.normal(0,r.eccentricity_error if np.isfinite(r.eccentricity_error) else .02,n),0,.95);sl=r.k1_error/r.k1
    Tp=r.t_periastron+dw/360*P*(1-e0)**1.5/np.sqrt(1+e0)+rng.normal(0,1,n)*P*sl/2/np.pi*1.5;K=r.k1+rng.normal(0,r.k1_error,n)
    return [SN(period=P[i],eccentricity=e[i],arg_periastron=w0+dw[i],t_periastron=Tp[i],k1=K[i]) for i in range(n)]
def lin(X,y,w): A=X*w[:,None];V=np.linalg.inv(A.T@A);c=V@(A.T@(y*w));return c,V,(((y-X@c)*w)**2).sum()
def star(a):
    (o,O,Dm),r=a;t=O[:,1];y=O[:,2];s=np.hypot(O[:,3],np.hypot(.5/1440,o['jit']/1440));w=1/s;t0=t.mean();B=np.c_[np.ones(len(t)),(t-t0)/1000];cl,Vl,ql=lin(B,y,w);rng=np.random.default_rng(1);tl=np.arange(3850,4760,2.);S=[];F=[]
    for q in [r]+draws(r,N,rng):
        D=oc.delay(t,q);ck,Q,chi=lin(np.c_[B,D],y,w);cc=ck+np.linalg.cholesky(Q+1e-30*np.eye(3))@rng.normal(size=3);S.append((chi,cc[2],q.period,q.eccentricity,q.arg_periastron,q.t_periastron,q.k1));F.append(cc[0]+cc[1]*(tl-t0)/1000+cc[2]*oc.delay(tl,q))
    S=np.array(S);F=np.array(F);p=np.exp(-.5*(S[:,0]-S[:,0].min()))*(S[:,1]>0);p/=p.sum();q=lambda v:np.interp([.16,.5,.84],np.cumsum(p[np.argsort(v)]),np.sort(v));k=S[:,1];f=1.0361e-7*(1-S[:,3]**2)**1.5*S[:,6]**3*S[:,2];mp=f*(1+k)**2;mg=mp*k
    for n,v in(('k',k),('Mp',mp),('Mg',mg)): o[n+'_lo'],o[n+'_mid'],o[n+'_hi']=q(v)
    fm=p@F;fs=np.sqrt(p@(F-fm)**2);fl=cl[0]+cl[1]*(tl-t0)/1000;fls=np.sqrt(Vl[0,0]+Vl[1,1]*((tl-t0)/1000)**2+2*Vl[0,1]*(tl-t0)/1000);o['chi_line']=ql;o['chi_best']=S[:,0].min();o['neff']=1/(p**2).sum()
    return o,O,dict(tl=tl,fm=fm,fs=fs,fl=fl,fls=fls,best=S[p.argmax()],t0=t0)
def main():
    R=pickle.load(open(V+'stage.pkl','rb'));tab=pd.read_pickle(V+'sample.pkl').drop_duplicates('source_id').set_index('source_id');J=[(z,SN(**tab.loc[z[0]['source_id']].to_dict())) for z in R if z[1] is not None and z[0].get('n',0)>=5 and z[0]['k']/z[0]['ek']>3 and z[0]['k']<3.5]
    with ProcessPoolExecutor(4) as p: Q=list(p.map(star,J))
    pickle.dump(Q,open(V+'post.pkl','wb'));o=pd.DataFrame([x[0] for x in Q]);o.to_csv(V+'post.csv',index=False);return o
if __name__=='__main__': o=main();pd.set_option('display.width',250);print(o[['source_id','P','amp','n','k','ek','k_lo','k_mid','k_hi','Mg_lo','Mg_mid','Mg_hi','Mp_lo','Mp_mid','Mp_hi','chi_line','chi_best','neff']].round(2).to_string())
