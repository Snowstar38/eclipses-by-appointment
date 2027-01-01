"""Do the waves of a hidden vibrating star swing with Gaia's orbit?  One ratio (giant over vibrating star; negative: the waves are the giant's) for all sectors, pitches free.
LIGHT=cache/ python3 swing.py light.pkl waves.csv out.csv [ids]     (light.pkl and waves.csv from vanish.py)"""
import sys;AR=sys.argv
import os,pickle,numpy as np,pandas as pd;os.environ['OMP_NUM_THREADS']='1'
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../'
sys.path[:0]=[R+'triples/giants/pairs',R+'triples/tipping',R+'ffi-pixels',R+'novelty'];import inner as I,clock2 as K
from multiprocessing import Pool
def one(a):
    r,S,f0=a;o=K.q.loc[r];S=sorted(S,key=lambda x:x[1]);T=np.concatenate([x[2] for x in S]);Y=np.concatenate([x[3] for x in S]);SS=np.concatenate([np.full(len(x[2]),x[1]) for x in S]);tc=T.mean();z=K.z1(T,o)*1.;a1=np.ptp(K.z1(np.linspace(0,o.period,200),o))/2*86400
    def des(F,k,T,z): x=T-tc+k*z;return np.concatenate([[np.cos(2*np.pi*f*x),np.sin(2*np.pi*f*x)] for f in F]).T,x
    def solve(k,F,T,Y,z,it=5):
        F=np.array(F,float)
        for _ in range(it):
            D,x=des(F,k,T,z);c=np.linalg.lstsq(D,Y,rcond=None)[0];J=np.array([2*np.pi*x*(-c[2*i]*np.sin(2*np.pi*f*x)+c[2*i+1]*np.cos(2*np.pi*f*x)) for i,f in enumerate(F)]).T;F=F+np.clip(np.linalg.lstsq(np.c_[D,J],Y,rcond=None)[0][2*len(F):],-2e-4,2e-4)
        D,x=des(F,k,T,z);c=np.linalg.lstsq(D,Y,rcond=None)[0];return ((Y-D@c)**2).sum(),F,c
    def start(k):   # coherent pitches for a given ratio
        res=Y.copy();F=[];x=T-tc+k*z
        for f in f0:
            g=np.arange(f-.012,f+.012,.12/max(np.ptp(T),30));p=[abs((res*np.exp(-2j*np.pi*u*x)).mean()) for u in g];F.append(g[int(np.argmax(p))]);D,_=des(F,k,T,z);res=Y-D@np.linalg.lstsq(D,Y,rcond=None)[0]
        return solve(k,F,T,Y,z,4)
    KK=np.arange(-3,3.01,.25);V=[start(k) for k in KK];c=np.array([v[0] for v in V]);s2=c.min()/(len(Y)-3*len(f0));C=(c-c.min())/s2;j=int(c.argmin());k=KK[j];F=V[j][1]
    for h in(.1,.04):
        g=k+h*np.arange(-3,4);u=[solve(x,F,T,Y,z,3) for x in g];cc=np.array([v[0] for v in u])/s2;p=np.polyfit(g,cc,2);k=np.clip(-p[1]/2/p[0],g[0],g[-1]) if p[0]>0 else g[cc.argmin()];F=u[int(cc.argmin())][1]
    e=1/np.sqrt(max(p[0],1e-9));J=[]
    sec=sorted(set(SS))
    if len(sec)>=3:
        for s in sec:
            m=SS!=s;g=k+np.array([-.4,-.2,0,.2,.4]);p=np.polyfit(g,[solve(x,F,T[m],Y[m],z[m],3)[0]/s2 for x in g],2);J.append(-p[1]/2/p[0] if p[0]>0 else np.nan)
        J=np.array(J);ej=np.sqrt((len(J)-1)/len(J)*((J-J.mean())**2).sum())
    else: ej=np.nan
    v=solve(k,F,T,Y,z);zero=solve(0,F,T,Y,z,5)[0]
    return dict(gaia_dr4=r[1:],G=o.g,period=o.period,sectors=len(sec),ratio=round(k,3),err=round(e,3),err_sectors=round(ej,3),gain=round((min(zero,c[12])-v[0])/s2,1),other_side=round(C[KK<-.2].min(),1),right_side=round(C[KK>.2].min(),1),giant_swing_s=round(a1,1),f_mass=o.f,waves=' '.join('%.5f'%x for x in F),ppt=' '.join('%.2f'%(1e3*np.hypot(v[2][2*i],v[2][2*i+1])) for i in range(len(F))))
if __name__=='__main__':
    D=pickle.load(open(AR[1],'rb'));w=pd.read_csv(AR[2],dtype={'gaia_dr4':str}).set_index('gaia_dr4');ids=AR[4:] or list(w.index);J=[('G'+i,D['G'+i],[float(x) for x in w.f[i].split()][:6]) for i in ids]
    with Pool(4) as p: o=pd.DataFrame(p.map(one,J,chunksize=1))
    f=o.f_mass;o['vibrating_msun']=(f*(1+o.ratio)**2).round(2);o['giant_msun']=(f*(1+o.ratio)**2*o.ratio).round(2);o.to_csv(AR[3],index=False);pd.set_option('display.width',250);print(o.drop(columns=['waves','ppt']).round(3).to_string())
