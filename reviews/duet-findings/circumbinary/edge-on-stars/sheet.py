"""Contact sheets of the quiet stars' dips, four days round each star's strongest one.   python3 sheet.py out-prefix"""
import os,sys;C=os.path.expanduser('~/.cache/duet-quietlight/');os.environ.update(ROWS=C+'rows.csv',LIGHT=C)
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../raw-search')
from dips import *;H=os.path.dirname(os.path.abspath(__file__))+'/';from PIL import Image,ImageDraw
K=pd.read_csv(C+'quiet.csv');D=pd.read_csv(C+'dates.csv').fillna({'earlier':''}).sort_values('G')
def lc(r,s,c,k):
    Z=np.load(f'{C}{"lc" if s>98 else "lc1"}/{s}-{c}-{k}.npz');a=q.loc[r];t0=Z['t'];y1,y2,bg,g=light(Z[r].astype(float),Z[r+'|xy']);return t0+lk.delay(t0,a.ra_deg,a.dec_deg)-lk.delay(t0,*Z['cr']),y1/np.median(y1),y2/np.median(y2),bg/np.median(y1)
if __name__=='__main__':
    X=[]
    for r in D[D.earlier==''].row:
        g=K[K.row==r].sort_values('sn').iloc[-1];t,y,y2,bg=lc(r,int(g.s),int(g.cam),int(g.ccd));i=abs(t-g.t)<2.2;X.append((r,g,t[i],y[i],y2[i]))
    W,Hh,nc=300,150,5
    for p in range(0,len(X),35):
        Y=X[p:p+35];im=Image.new('RGB',(W*nc,Hh*((len(Y)+nc-1)//nc)),'white');d=ImageDraw.Draw(im)
        for j,(r,g,t,y,y2) in enumerate(Y):
            x0,y0=W*(j%nc),Hh*(j//nc);lo,hi=np.percentile(y,.5),np.percentile(y,99.5);m=(hi-lo)*.12+1e-4;lo-=m;hi+=m
            for u,v in zip(t,np.clip(y,lo,hi)): a=x0+5+(W-10)*(u-g.t+2.2)/4.4;b=y0+16+(Hh-22)*(hi-v)/(hi-lo);d.ellipse([a-1.2,b-1.2,a+1.2,b+1.2],fill='black')
            d.rectangle([x0+2,y0+2,x0+W-2,y0+Hh-2],outline='#aaa');d.text((x0+5,y0+3),'%s G%.1f s%d %.0fppt P%.0f'%(r,g.G,g.s,g.ppt,g.Pg),fill='red')
        im.save('%s%d.png'%(sys.argv[1],p//35))
    print(len(X))
