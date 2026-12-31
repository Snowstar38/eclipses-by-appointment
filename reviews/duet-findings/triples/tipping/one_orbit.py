"""The control for survey.py: the same look at stars that Gaia gives one orbit only, the 1,116 repeating eclipsers of ../../edge-on/eclipsers.csv.
python3 one_orbit.py fetch   up to four sectors with an eclipse due, over 20 sectors or more (6 min, network)     python3 one_orbit.py -> one-orbit.csv.gz and the stars whose depth moves in both apertures (2 min)
Those that come up were read by eye: crowded fields, spots, one bad sector, or a period too loose for the dates."""
import os,sys,glob,re,json,numpy as np,pandas as pd,cut as lk
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
FW=lk.FW;q=pd.read_csv(lk.H+'../../edge-on/eclipsers.csv');q=q[(q.kind=='repeats')&(q.place!='off the star')&(q.depth>.004)].drop_duplicates('tic').set_index('tic');PL=lk.O+'one-orbit-plan.json'
def plan():
    global SP,V,X,u
    with ThreadPoolExecutor(32) as p: SP=list(p.map(lambda s:FW.span(s,1,1),range(1,112)))
    V=[(s,c,k,FW.cube_meta(s,c,k)['wcs']) for s in range(1,112) for c in range(1,5) for k in range(1,5)];u=lambda a,d:np.array([np.cos(np.radians(d))*np.cos(np.radians(a)),np.cos(np.radians(d))*np.sin(np.radians(a)),np.sin(np.radians(d))])
    X=np.array([u(w['CRVAL1'],w['CRVAL2']) for *_,w in V])
def due(t):
    z=q.loc[t];g=[]
    for i in np.flatnonzero(X@u(z.ra,z.dec)>np.cos(np.radians(9.5))):
        s,c,k,w=V[i];o=FW.sky2pix(w,z.ra,z.dec)
        if o is None or not(52<=o[0]<=2083 and 8<=o[1]<=2039): continue
        a,b=SP[s-1];n=np.arange(np.ceil((a+.6-z.epoch_btjd)/z.P),(b-.6-z.epoch_btjd)/z.P);tc=z.epoch_btjd+n*z.P;tc=tc[abs(tc-(a+b)/2)>1.2]
        if len(tc): g.append(s)
    g=sorted(set(g))
    return [] if len(g)<2 or g[-1]-g[0]<20 else [(int(t),float(z.ra),float(z.dec),g[k]) for k in np.unique(np.linspace(0,len(g)-1,min(4,len(g))).round().astype(int))]
def one(j):
    tic,ra,de,s=j;fn=f'{lk.O}{tic}-{s}.npz';z=q.loc[tic];h=max(z.hours,1.)/48;O=[]
    try: L=[lk.lc(fn,ra,de,r=r,cad=10 if h<.2 else 30) for r in (1.6,2.8)]
    except Exception: return O
    t,_,_,bg,_,_=L[0];m=np.median(bg);ok=bg<m+6*1.48*np.median(abs(bg-m))+30
    for k,ph in ((0,0.),(1,z.second_phase)):
        if ph!=ph: continue
        for n in np.arange(np.floor((t[0]-z.epoch_btjd)/z.P-ph),np.ceil((t[-1]-z.epoch_btjd)/z.P-ph)+1):
            d=t-z.epoch_btjd-(n+ph)*z.P;i=(abs(d)<3.2*h+.1)&ok;o=i&(abs(d)>1.5*h);dt=np.median(np.diff(t))
            if (o&(d<0)).sum()<.5*h/dt+2 or (o&(d>0)).sum()<.5*h/dt+2 or (abs(d[i])<.7*h).sum()<max(3,.8*h/dt): continue
            v=[]
            for a in L:
                f=a[1];p=np.polyfit(d[o],f[o],1);y=1-f[i]/np.polyval(p,d[i]);x=d[i];w=max(.3*h,.8*dt);g=[y[abs(x-c)<w].mean() for c in np.linspace(-h*.7,h*.7,15) if (abs(x-c)<w).sum()>=1];v.append(1e3*max(g))
            sg=1e3*np.std((L[0][1]/np.polyval(np.polyfit(d[o],L[0][1][o],1),d))[o])/np.sqrt(max(1,.6*h/dt));O.append((tic,k,s,z.epoch_btjd+(n+ph)*z.P,v[0],v[1],sg))
    return O
if __name__=='__main__':
    if sys.argv[1:]==['fetch']:
        plan()
        with Pool(4) as p: J=[x for y in p.map(due,q.index,chunksize=20) for x in y]
        json.dump(J,open(PL,'w'))
        with ThreadPoolExecutor(64) as p: list(p.map(lk.fetch1,J))
        sys.exit()
    with Pool(4) as p: r=[x for y in p.imap_unordered(one,json.load(open(PL)),chunksize=10) for x in y]
    d=pd.DataFrame(r,columns='tic k sector t d1 d2 sg'.split());d.round(3).to_csv(lk.H+'one-orbit.csv.gz',index=False);O=[]
    for (t,k),g in d.groupby(['tic','k']):
        a=g.groupby('sector').agg(d=('d1','median'),D=('d2','median'),s=('sg',lambda v:np.sqrt((v**2).mean()/len(v))),n=('d1','size'),t=('t','mean'))
        if len(a)<2: continue
        e=np.hypot(a.s,.025*a.d.abs()+.4);w=1/e**2;m=(w*a.d).sum()/w.sum();c=((a.d-m)/e).pow(2).sum()/(len(a)-1);c2=((a.D-(w*a.D).sum()/w.sum())/e).pow(2).sum()/(len(a)-1);M=max(a.d.median(),1.);O.append((t,k,q.P[t],q.g[t],round(m,1),len(a),round(c,1),round(c2,1),round((a.d.max()-a.d.min())/M,2),round((a.D.max()-a.D.min())/M,2),' '.join(f'{s}:{x:.1f}/{y:.1f}' for s,x,y in zip(a.index,a.d,a.D))))
    r=pd.DataFrame(O,columns='tic k P G depth n c1 c2 r1 r2 series'.split()).sort_values('c2',ascending=False);pd.set_option('display.width',250);pd.set_option('display.max_colwidth',110);print(len(r),r.tic.nunique());x=r[(r.c1>8)&(r.c2>8)&(r.r1>.12)&(r.r2>.12)];print(len(x));print(x.to_string(index=False))
