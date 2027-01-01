"""sheet.py in.csv out-prefix : row,s,f,t,w -> light of the sector with the CCD's drifts taken out (black) and raw (grey)"""
import sys,numpy as np,pandas as pd
sys.argv_=sys.argv;MODE='long'
import longfit as L
from PIL import Image,ImageDraw
from multiprocessing import Pool
def get(a):
    r,s,f,tc,w=a;S=L.sets(L.C+('lc' if s>98 else 'lc1')+'/'+f+'.npz');t=S[0][1]['t'];Cv={}
    for m,Z in S: Cv.update({(k if m else 'c'+k):v for k,v in L.curves(Z).items()})
    P,sh,ok=L.drifts(t,Cv);y=L.mend(Cv[r][0]);B=L.basis(t,P,ok);T,Q=B[0],B[1];X=L.trap(T,tc,w);A=np.c_[Q,X];c=np.linalg.lstsq(A,y[ok],rcond=None)[0];res=y[ok]-Q@c[:-1]
    return T,res,y[ok],c[-1]*X
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]);J=list(d[['row','s','f','t','w']].itertuples(index=False,name=None))
    with Pool(4) as p: G=p.map(get,J)
    Wd,Hh,nc=330,150,5;per=40
    for k in range(0,len(J),per):
        Y=list(zip(J,G))[k:k+per];im=Image.new('RGB',(Wd*nc,Hh*((len(Y)+nc-1)//nc)),'white');D=ImageDraw.Draw(im)
        for j,((r,s,f,tc,w),(t,y,raw,m)) in enumerate(Y):
            x0,y0=Wd*(j%nc),Hh*(j//nc);raw=raw-np.median(raw);lo=min(np.percentile(y,.5),m.min());hi=max(np.percentile(y,99.5),0);g=(hi-lo)*.12+1e-4;lo-=g;hi+=g
            fx=lambda u:x0+5+(Wd-10)*(u-t[0])/(t[-1]-t[0]);fy=lambda v:y0+16+(Hh-22)*(hi-np.clip(v,lo,hi))/(hi-lo)
            for a,b in zip(fx(t),fy(raw)): D.ellipse([a-.8,b-.8,a+.8,b+.8],fill='#aac')
            for a,b in zip(fx(t),fy(y)): D.ellipse([a-1,b-1,a+1,b+1],fill='black')
            D.line(list(zip(fx(t),fy(m))),fill='red');D.rectangle([x0+2,y0+2,x0+Wd-2,y0+Hh-2],outline='#aaa');D.text((x0+5,y0+3),'%d %s s%d t%.1f w%d %.1fppt'%(k+j,r,s,tc,w,-m.min()*1e3),fill='red')
        im.save('%s%d.png'%(sys.argv[2],k//per))
