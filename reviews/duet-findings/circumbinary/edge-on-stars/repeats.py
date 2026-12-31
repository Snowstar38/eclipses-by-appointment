"""New eclipsers known by one dip on Gaia's date: every other lap that Gaia's period allows within four of its errors, searched in the raw light for a dip of the same length and depth.
python3 repeats.py plan|fetch|look   (1, 5 and 1 min; network)   look -> repeats.csv;   control: the same light asked at dates 0.31 and 0.69 of a turn off;   times: every dip timed with one shape a star -> periods in repeats.csv   (repeats-output.txt holds look, control and times)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../';sys.path[:0]=[R+'triples/tipping',R+'ffi-pixels',R+'novelty']
import cut as lk,ffi_wcs as FW
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
O=os.path.expanduser('~/.cache/duet-tipping/');d=pd.read_csv(H+'new-eclipsers.csv');d=d[(d.kind=="Gaia's orbit")&(d.dips==1)].copy()
def span(s):
    import tess_cube as TC;u=f'{TC.B}tess-s{s:04d}-1-1-cube.fits';l=TC.layout(u);T=TC.times(u,l);return s,float(np.nanmin(T['TSTART'][T['TSTART']>0])),float(T['TSTOP'].max())
OFF=float(os.environ.get('OFF','0'))
def laps(r,a,b):      # dates in a..b where the dip may fall, and how far off
    n0=int(np.floor((a-r.epoch_btjd)/r.gaia_period))-1;n1=int(np.ceil((b-r.epoch_btjd)/r.gaia_period))+1
    return [(n,r.epoch_btjd+(n+OFF)*r.gaia_period,abs(n)*4*r.gaia_period_error+.3) for n in range(n0,n1+1) if n and a-abs(n)*4*r.gaia_period_error-.3<r.epoch_btjd+(n+OFF)*r.gaia_period<b+abs(n)*4*r.gaia_period_error+.3]
def where(a): s,ra,de=a;return FW.locate(s,ra,de)
def look(i):
    r=list(d.itertuples())[i]
    F=[];h=r.length_h/24;hd=h/2
    for s,a,b in SP:
        fn=f'{O}{int(r.tic)}-{s}.npz'
        if not os.path.exists(fn): continue
        t,y,c,bg,*_=lk.lc(fn,r.ra,r.dec,cad=30.);ok=(bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.3)&np.isfinite(y)&(y>0);t,y=t[ok],y[ok]
        if len(t)<100: continue
        y=y/np.median(y);sd=np.arange(t[0]+.5,t[-1]-.5,.02);D=[];side=max(.35,.6*h)
        for x in sd:
            i=abs(t-x)<hd*.7;l=(t<x-hd*1.35)&(t>x-hd*1.35-side);u=(t>x+hd*1.35)&(t<x+hd*1.35+side)
            if i.sum()<max(3,.6*1.4*hd*48) or l.sum()<6 or u.sum()<6: D.append(np.nan);continue
            k=l|u;q=np.polyfit(t[k]-x,y[k],1);D.append(np.polyval(q,t[i]-x).mean()-np.median(y[i]))
        F.append((s,sd,np.array(D)*1e3))
    dep=None
    for s,sd,D in F:
        k=abs(sd-r.epoch_btjd)<.2
        if k.any() and np.isfinite(D[k]).any(): dep=np.nanmax(D[k])
    if dep is None: return r.tic,None,[],[]
    seen=[];empty=[]
    for s,sd,D in F:
        sg=1.48*np.nanmedian(abs(D-np.nanmedian(D)))
        for n,x,w in laps(r,sd[0],sd[-1]):
            k=(abs(sd-x)<w)&np.isfinite(D)
            if not k.any(): continue
            j=np.flatnonzero(k)[np.argmax(D[k])];o=D[np.isfinite(D)&(abs(sd-sd[j])>1.5*h+.3)];big=np.percentile(o,99) if len(o)>20 else 9e9
            if .6<D[j]/dep<1.6 and D[j]>7*sg and D[j]>1.8*big: seen.append((n,s,round(sd[j],2),round(D[j],1),round((sd[j]-x)/(abs(n)*r.gaia_period_error),2),round(D[j]/sg,1)))
            elif k.sum()>.85*(2*w/.02): empty.append((n,s,round(x,1)))
    return r.tic,round(float(dep),1),seen,empty
if __name__=='__main__':
    f=O+'spans.json'
    if not os.path.exists(f):
        with ThreadPoolExecutor(16) as p: json.dump(list(p.map(span,range(1,112))),open(f,'w'))
    SP=json.load(open(f));m=sys.argv[1]
    if m=='plan':
        L=[(int(r.tic),r.ra,r.dec,s) for r in d.itertuples() for s,a,b in SP if laps(r,a,b) or a<r.epoch_btjd<b]
        with ThreadPoolExecutor(24) as p: list(p.map(lambda k:FW.cube_meta(*k),[(s,c,k) for s in range(1,112) for c in range(1,5) for k in range(1,5)]))
        with Pool(4) as p: W=p.map(where,[(j[3],j[1],j[2]) for j in L],chunksize=50)
        L=[j for j,w in zip(L,W) if w];json.dump(L,open(O+'repeats-plan.json','w'));print(len(d),'stars,',len(L),'star-sectors')
    if m=='fetch':
        L=json.load(open(O+'repeats-plan.json'));t=time.time();L=[j for j in L if not os.path.exists(f'{O}{j[0]}-{j[3]}.npz')];print(len(L),'to go');T=float(sys.argv[2]) if len(sys.argv)>2 else 1e9
        with ThreadPoolExecutor(24) as p: G=list(p.map(lambda j:lk.fetch1(j) if time.time()-t<T else None,L))
        print(sum(g is not None for g in G),'fetched',[g for g in G if g and 'ERR' in str(g[1])][:3],round(time.time()-t))
    if m=='times':
        import datetime as DT;E=pd.read_csv(H+'repeats.csv');Q=[]
        E=E[E.tic!=373837483]      # its two dips have different shapes
        for t,g in E.groupby('tic',sort=False):
            r=d[d.tic==t].iloc[0];A=[(0,r.epoch_btjd)]+[(int(a),b) for a,b in zip(g.lap,g.btjd)];X=[]
            for n,x in A:
                s=[s for s,a,b in SP if a<x<b and os.path.exists(f'{O}{int(t)}-{s}.npz')][0];tt,y,c,bg,*_=lk.lc(f'{O}{int(t)}-{s}.npz',r.ra,r.dec,cad=30.);h=r.length_h/24;k=(abs(tt-x)<(2.3 if h>.6 else h+.45))&(bg<np.median(bg)*1.5+50);X.append((n,x,tt[k]-x,y[k]/np.median(y[k])))
            trap=lambda q,w,g:np.clip((w/2-abs(q))/(g*w)+.5,0,1);b=None
            for w in np.arange(.4,2.6 if h>.6 else 1.5,.1)*h:
                for g_ in(.2,.45,.7,.95):
                    z=[]
                    for n,x,q,y in X:
                        c=[]
                        for u in np.arange(-.6 if h>.6 else -.2,.601 if h>.6 else .201,.01): G=np.c_[np.ones(len(q)),q,trap(q-u,w,g_)];v=np.linalg.lstsq(G,y,rcond=None)[0];c.append((((y-G@v)**2).sum(),u,-v[2]*1e3))
                        z.append(min(c))
                    S=sum(a[0]/np.median(abs(np.diff(X[i][3])))**2 for i,a in enumerate(z))
                    if b is None or S<b[0]: b=(S,w,g_,z)
            _,w,g_,z=b;T=[]
            for (n,x,q,y),(c0,u0,dep) in zip(X,z):
                us=np.arange(u0-.04,u0+.0401,.002);c=[]
                for u in us: G=np.c_[np.ones(len(q)),q,trap(q-u,w,g_)];v=np.linalg.lstsq(G,y,rcond=None)[0];c.append(((y-G@v)**2).sum())
                c=np.array(c);p_=np.polyfit(us-u0,c/(c.min()/len(q)),2);T.append((n,x+u0-p_[1]/2/p_[0],max(1/max(p_[0],1)**.5,.002),dep))
            T=np.array(T);G=np.c_[np.ones(len(T)),T[:,0]]/T[:,2][:,None];N=np.linalg.inv(G.T@G);p_=N@G.T@(T[:,1]/T[:,2]);sd=N[1,1]**.5;k=int(np.ceil((4395-p_[0])/p_[1]));nx=[(DT.datetime(2014,12,8,12)+DT.timedelta(days=float(p_[0]+(k+j)*p_[1]))).strftime('%Y-%m-%d %H:%M') for j in(0,1)]
            print(f'TIC {int(t)} G {r.g}: P {p_[1]:.5f} +- {sd:.5f} d (Gaia {r.gaia_period} +- {r.gaia_period_error}); dips',[(round(a[1],3),'+-%.3f'%a[2],round(a[3],1)) for a in T],f'{w*24:.1f} h; off the clock, h:',(24*(T[:,1]-p_[0]-p_[1]*T[:,0])).round(1).tolist(),'; next',nx);Q.append((int(t),round(p_[1],5),round(sd,5),round(p_[0],4),nx[0]))
            for (n,x,q,y),a in zip(X,T): i=abs(q-(a[1]-x))<w*.9+.12;v=np.interp(np.linspace(-w*.9-.1,w*.9+.1,15)+a[1]-x,q,y)*1e3-1000;print('     lap %d:'%n,v.round(0).astype(int).tolist())
        q=pd.DataFrame(Q,columns='tic period period_error epoch next_utc'.split());E.drop(columns=[c for c in E if c in('period','period_error','epoch','next_utc')]).merge(q,on='tic').to_csv(H+'repeats.csv',index=False)
    if m=='look':
        with Pool(4) as p: G=p.map(look,range(len(d)),chunksize=2)
        E=[]
        for r,(t,dep,S,Z) in zip(d.itertuples(),G):
            if S or Z: print(int(t),'G',r.g,'P',r.gaia_period,'+-',r.gaia_period_error,'known dip',r.epoch_btjd,dep,'ppt; again:',S,'; empty laps:',[z[:2] for z in Z][:12])
            E+=[(int(t),dep,*s) for s in S]
        pd.DataFrame(E,columns='tic known_ppt lap sector btjd ppt gaia_sigma snr'.split()).to_csv(H+'repeats.csv',index=False) if not OFF else 0;print(len(d),'stars;',sum(1 for g in G if g[1] is None),'without their known dip in hand;',len({e[0] for e in E}),'with a repeat')
