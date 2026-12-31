"""Depth of the eclipses by sector for all 184 two-orbit eclipsers, in the cubes, one aperture.
python3 survey.py fetch  up to 14 sectors a star (8 min, network)     python3 survey.py  -> survey.csv, and the stars whose depth moves (neighbours in crowded fields move too: compare apertures before believing one)"""
import os,sys,glob,re,numpy as np,pandas as pd;import cut as lk
from multiprocessing import Pool
B=lk.H+'../two-orbits/';q=pd.read_csv(B+'eclipsers.csv').set_index('tic');TT=pd.read_csv(B+'times.csv.gz')
def star(tic):
    z=q.loc[tic];O=[];E=[]
    for k in (0,1):
        g=TT[(TT.tic==tic)&(TT.second==k)&(TT.err_d<.03)]
        if len(g)<2 or g.cycle.nunique()<2: continue
        w=1/g.err_d.clip(lower=.001);c=np.polyfit(g.cycle,g.btjd,1,w=w);E.append((k,c,g.cycle.median()%1))
    if not E and z['T0']==z['T0']: E=[(0,np.array([z.P,z['T0']]),0.)]
    h=min(z.hours,12.)/48
    for fn in glob.glob(f'{lk.O}{tic}-*.npz'):
        s=int(re.findall(r'-(\d+)\.',fn)[0])
        try: t,f,c_,bg,xy,R=lk.lc(fn,z.ra,z.dec,cad=10 if h<.15 else 30)
        except Exception: continue
        m=np.median(bg);ok=bg<m+6*1.48*np.median(abs(bg-m))+30;t,f=t[ok],f[ok]
        if len(t)<150: continue
        for k,c,fr in E:
            D=[]
            for n in np.arange(np.floor((t[0]-c[1])/c[0])-1,np.ceil((t[-1]-c[1])/c[0])+1)+fr:
                d=t-np.polyval(c,n);H=max(2.8*h,.12);i=abs(d)<H;o=i&(abs(d)>1.5*h)
                if (o&(d<0)).sum()<3 or (o&(d>0)).sum()<3 or (abs(d)<.5*h).sum()<max(1,.6*h/np.median(np.diff(t))): continue
                p=np.polyfit(d[o],f[o],1);y=1-f[i]/np.polyval(p,d[i]);sg=1.48*np.median(abs(np.diff(y)))/2**.5
                x=d[i];W=np.linspace(-1.0*h,1.0*h,17);v=max([np.mean(y[abs(x-u)<max(.35*h,.012)]) if (abs(x-u)<max(.35*h,.012)).any() else -9 for u in W]);D.append(v)
            if D: O.append((tic,k,s,1e3*np.median(D),1e3*np.std(D)/len(D)**.5,1e3*sg,len(D)))
    return O
def fetch():
    from concurrent.futures import ThreadPoolExecutor
    J=[]
    for t in q.index: v=[x for x in range(1,112) if lk.FW.locate(x,q.ra[t],q.dec[t])];J+=[(t,q.ra[t],q.dec[t],v[i]) for i in np.unique(np.linspace(0,len(v)-1,min(14,len(v))).round().astype(int))] if v else []
    with ThreadPoolExecutor(48) as p: list(p.map(lk.fetch1,J))
if __name__=='__main__':
    if sys.argv[1:]==['fetch']: fetch();sys.exit()
    with Pool(4) as p: r=[x for y in p.imap_unordered(star,q.index,chunksize=2) for x in y]
    d=pd.DataFrame(r,columns='tic second sector depth err noise n'.split());d.to_csv(lk.H+'survey.csv',index=False);O=[]
    for (t,k),g in d.groupby(['tic','second']):
        g=g.sort_values('sector')
        if len(g)<2: continue
        e=np.hypot(np.hypot(g.err,g.noise/np.sqrt(3*g.n)),.02*g.depth.abs()+.3);w=1/e**2;m=(w*g.depth).sum()/w.sum();c=((g.depth-m)/e).pow(2).sum()/(len(g)-1);x=g.sector;sl=np.polyfit(x,g.depth,1,w=1/e)[0]*100 if len(g)>2 else 0;O.append((t,k,z_:=round(q.P[t],3),q.period2[t],q.g[t],round(m,1),len(g),round(c,1),round((g.depth.max()-g.depth.min())/max(m,1),2),round(sl/max(m,1),2),' '.join(f'{a}:{b:.1f}' for a,b in zip(g.sector,g.depth))))
    r=pd.DataFrame(O,columns='tic k P P2 G depth n chi range slope series'.split()).sort_values('chi',ascending=False);pd.set_option('display.width',300);pd.set_option('display.max_colwidth',130);print(len(r),r.tic.nunique());print(r[(r.chi>6)&(r['range']>.12)].to_string(index=False))
