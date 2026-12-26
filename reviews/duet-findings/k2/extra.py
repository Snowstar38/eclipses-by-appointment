"""What else dips in K2's light of the 69 rows: the eclipses cut out, slow changes taken off with a 1.5-d running median, then (a) single dips of 1.5 to 12 h, (b) repeating ones (box search, 0.3-35 d).
Run from the repository root:  python3 reviews/duet-findings/k2/extra.py   (writes extra-single.csv, extra-periodic.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore');from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import clocks as K
def clean(r):
    ev=pd.read_csv(D+'/events.csv');ev=ev[ev.row_id==r];O=[]
    for nm,t,y,ex in K.sets(r,True):
        m=np.zeros(len(t),bool)
        for k,g in ev.groupby('kind'):
            q=g[(g.set=='k2')&g.err_min.notna()];P=g.P0.iloc[0];T=max(g.T14_h.max(),1)/24
            if len(q): c=np.median(q.btjd-q.n*P);m|=np.abs((t-c+P/2)%P-P/2)<.62*T+.03
        z=y.copy();ok=~m
        for _ in range(3):
            f=K.flat(t,y,~ok,1.5);s=1.4826*np.nanmedian(np.abs(f[ok]-1));ok=~m&(np.abs(f-1)<4*s)
        O.append((nm,t,f,m,s))
    return O
def star(r):
    try: O=clean(r)
    except Exception as e: return [],[],r+repr(e)
    A=[];B=[]
    for nm,t,f,m,s in O:
        if len(t)<300: continue
        k=~m&np.isfinite(f);t,x=t[k],np.clip(f[k]-1,-1,3*s)
        for w in(.0625,.125,.25,.5):
            i,j=np.searchsorted(t,t-w/2),np.searchsorted(t,t+w/2);c=np.r_[0,np.cumsum(x)];n=j-i;mu=(c[j]-c[i])/n;exp=w/.0204;ok=n>.6*exp;sd=1.4826*np.nanmedian(np.abs(mu[ok]-np.median(mu[ok])));u=mu.copy();u[~ok]=0
            for _ in range(4):
                a=u.argmin()
                if u[a]>-5*sd: break
                e=np.abs(t-t[a])<1.2*w;edge=min(t[a]-t[0],t[-1]-t[a]);gap=np.max(np.diff(t[max(0,a-60):a+60])) if len(t) else 0;A.append(dict(row_id=r,seg=nm,btjd=t[a],w_h=w*24,depth_ppm=-1e6*mu[a],snr=-mu[a]/sd,edge_d=edge,gap_d=gap,noise_ppm=s*1e6));u[np.abs(t-t[a])<1.5*w]=0
        n=len(t);best=None;F=np.arange(1/min(35,np.ptp(t)/2),1/.3,.25/np.ptp(t));v=np.clip(x,-1,3*s);S0=s*s
        for q0 in F:
            nb=int(max(20,min(400,1/q0/.06)));ph=((t*q0)%1*nb).astype(int);cnt=np.bincount(ph,minlength=nb);sm=np.bincount(ph,v,nb)
            for w in(1,2,4) if nb>40 else(1,2):
                cc=np.convolve(np.r_[cnt,cnt[:w-1]],np.ones(w),'valid');ss=np.convolve(np.r_[sm,sm[:w-1]],np.ones(w),'valid');z=np.where(cc>4,-ss/np.sqrt(np.maximum(cc,1)),0);a=z.argmax()
                if best is None or z[a]>best[0]: best=(z[a],1/q0,a/nb/q0,w/nb/q0,-ss[a]/cc[a],cc[a])
        B.append(dict(row_id=r,seg=nm,snr=best[0]/s,P=best[1],T0=np.floor(t[0]/best[1])*best[1]+best[2]+best[3]/2,w_h=best[3]*24,depth_ppm=1e6*best[4],n=best[5],noise_ppm=s*1e6))
    return A,B,''
if __name__=='__main__':
    R=sorted(pd.read_csv(D+'/match.csv').row_id.unique())
    with Pool(3) as p: Z=p.map(star,R,chunksize=1)
    [print(z[2]) for z in Z if z[2]];a=pd.DataFrame([x for z in Z for x in z[0]]);b=pd.DataFrame([x for z in Z for x in z[1]]);a=a.sort_values('snr',ascending=False);K0=[]
    for q in a.itertuples():
        if not any(q.row_id==k.row_id and abs(q.btjd-k.btjd)<.5 for k in K0): K0.append(q)
    a=pd.DataFrame(K0).drop(columns='Index').sort_values(['row_id','btjd']);a.round(4).to_csv(D+'/extra-single.csv',index=False);b.sort_values('snr',ascending=False).round(5).to_csv(D+'/extra-periodic.csv',index=False)
    print(a[(a.edge_d>1)&(a.gap_d<.6)&(a.snr>7)].round(3).to_string());print(b.sort_values('snr',ascending=False).round(4).head(40).to_string())
