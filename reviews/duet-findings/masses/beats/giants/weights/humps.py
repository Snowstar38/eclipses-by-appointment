"""The control for inner.py: in every star's beats, a second swing of 5-100 days and a hump tied to TESS's sectors.   python3 humps.py > humps-output.txt   (5 min; humps.csv)"""
import beats as T,sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');np.set_printoptions(legacy='1.25')
def go(a):
    g,L,o,k0,hi=a
    try:
        S=T.Star(L,o);f=S.extract(25,k0,hi);f,k,c,r,X,V=S.solve(f,k0,it=8,freek=True);m=len(f);x=S.t+k*S.z-S.tm;ph=2*np.pi*np.outer(x,f);att=np.sinc(np.outer(S.tx,f));C=np.cos(ph)*att;Q=np.sin(ph)*att;G=(-Q*c[:m]+C*c[m:])*2*np.pi;sw=np.sqrt(S.w)[:,None];B=np.c_[C,Q,G*x[:,None],(G*f).sum(1)*S.z]*sw;one=(G*f*sw).sum(1);q=np.linalg.qr(B)[0];y=r*sw[:,0];v=y-q@(q.T@y);red=(v**2).sum()/len(v)
        def fit(A): A=A-q@(q.T@A);N=A.T@A;d=np.linalg.solve(N,A.T@v);return d*86400,np.sqrt(np.diag(np.linalg.inv(N))*red)*86400,d@(A.T@v)/red
        mid=np.zeros(len(S.t))
        for s in np.unique(S.s): i=S.s==s;t=S.t[i];u=(t-(t.min()+t.max())/2)/13.;mid[i]=u*u-1/3
        d,e,h=fit((one*mid)[:,None]);F=np.arange(1/100.,1/5.,.2/S.span);O=[]
        for i in range(0,len(F),32):
            p=2*np.pi*np.outer(S.t-S.tm,F[i:i+32]);A=one[:,None]*np.cos(p);D=one[:,None]*np.sin(p);A-=q@(q.T@A);D-=q@(q.T@D);aa,dd,ad=(A*A).sum(0),(D*D).sum(0),(A*D).sum(0);ya,yd=v@A,v@D;z=aa*dd-ad*ad;ca,cd=(dd*ya-ad*yd)/z,(aa*yd-ad*ya)/z;O+=list(zip((ca*ya+cd*yd)/red,np.hypot(ca,cd)*86400))
        O=np.array(O);j=int(O[:,0].argmax());far=abs(np.log(F/F[j]))>.5;return dict(gaia_dr4=g,sectors=len(np.unique(S.s)),waves=m,hump_s=d[0],hump_err=e[0],hump_gain=h,period=1/F[j],gain=O[j,0],swing_s=O[j,1],next_gain=O[far,0].max(),swing_noise=np.median(O[:,1]))
    except Exception as e: return dict(gaia_dr4=g,waves=-1)
if __name__=='__main__':
    from multiprocessing import Pool
    D=T.get();t=T.rows();w=pd.read_csv(T.H+'beats.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4');w=w[(w.gain_steady>25)&(w.ratio>.3)]
    with Pool(4) as p: R=list(p.imap_unordered(go,[(g,D[g],t.loc[g],w.ratio[g],70) for g in w.index],chunksize=1))
    d=pd.DataFrame(R).merge(w[['G','ratio']],left_on='gaia_dr4',right_index=True).sort_values('gain',ascending=False);d.round(3).to_csv(T.H+'humps.csv',index=False,lineterminator='\n');pd.set_option('display.width',200);print(d.head(25).round(2).to_string(index=False));z=(d.hump_s/d.hump_err).dropna();print('hump over its error: %d stars, middle %.2f, scatter %.2f, beyond 4: %d (below nought %d)'%(len(z),z.median(),1.48*abs(z-z.median()).median(),(abs(z)>4).sum(),(z<-4).sum()))
