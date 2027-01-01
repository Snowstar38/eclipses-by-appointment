"""The light round each dip of a list, drifts out (black) and raw (grey), 70 to a sheet; each CCD is read once.   MINE=the cache python3 bright_sheet.py look.csv out-prefix      (columns row,f,t,w,k)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,longfit as L
from PIL import Image,ImageDraw
from multiprocessing import Pool
def ccd(a):
    f,J=a;s=int(f.split('-')[0]);S=L.sets(L.C+('lc' if s>98 else 'lc1')+'/'+f+'.npz');t=S[0][1]['t'];Cv={}
    for m,Z in S: Cv.update({(k if m else 'c'+k):v for k,v in L.curves(Z).items()})
    P,_,ok=L.drifts(t,Cv);T=t[ok];u=(T-t.mean())/(t[-1]-t[0])*2;Q=np.linalg.qr(np.c_[np.ones(len(T)),u,u*u,P.T[ok]])[0];O=[]
    for k,r,tc,w in J:
        y=L.mend(Cv[r][0])[ok];X=L.trap(T,tc,w);A=np.c_[Q,X];c=np.linalg.lstsq(A,y,rcond=None)[0];O.append((k,T,y-Q@c[:-1],y,c[-1]*X))
    return O
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]);J=[(f,list(g[['k','row','t','w']].itertuples(index=False,name=None))) for f,g in d.groupby('f')]
    with Pool(4) as p: G={x[0]:x[1:] for v in p.imap_unordered(ccd,J) for x in v}
    import pickle;pickle.dump(G,open(sys.argv[2]+'light.pkl','wb'))
    Wd,Hh,nc,per=224,110,7,70;d=d.set_index('k')
    for k0 in range(0,len(d),per):
        K=list(d.index[k0:k0+per]);im=Image.new('RGB',(Wd*nc,Hh*((len(K)+nc-1)//nc)),'white');D=ImageDraw.Draw(im)
        for j,k in enumerate(K):
            t,y,raw,m=G[k];x0,y0=Wd*(j%nc),Hh*(j//nc);raw=raw-np.median(raw);lo=min(np.percentile(y,.5),m.min());hi=max(np.percentile(y,99.5),0);g=(hi-lo)*.12+1e-4;lo-=g;hi+=g
            fx=lambda u:x0+4+(Wd-8)*(u-t[0])/(t[-1]-t[0]);fy=lambda v:y0+14+(Hh-18)*(hi-np.clip(v,lo,hi))/(hi-lo)
            for a,b in zip(fx(t),fy(raw)): D.point([a,b],fill='#99d')
            for a,b in zip(fx(t),fy(y)): D.ellipse([a-.7,b-.7,a+.7,b+.7],fill='black')
            D.line(list(zip(fx(t),fy(m))),fill='red');D.rectangle([x0+1,y0+1,x0+Wd-1,y0+Hh-1],outline='#aaa');D.text((x0+4,y0+2),'%d w%d %.1f%s'%(k,d.w[k],-m.min()*1e3,' off' if abs(d.turn[k])>.04 else ''),fill='red')
        im.save('%s%d.png'%(sys.argv[2],k0//per))
