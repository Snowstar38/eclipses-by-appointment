"""Twenty-eight of the bright eclipsing giants, one eclipse each, as the images give it with a straight line taken out -> bright-giants.png      python3 figure.py light.pkl bright-look.csv   (bright_sheet.py's light)"""
import sys,os,pickle,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/';G=pickle.load(open(sys.argv[1],'rb'));v=pd.read_csv(sys.argv[2]);t=pd.read_csv(H+'eclipsing-bright-giants.csv',dtype={'gaia':str});t=t[t.status.str.startswith('solid')&t.catalogue_row.isna()];v['gaia']=v.row.str[1:];v=v[v.gaia.isin(t.gaia)].merge(t,on='gaia',suffixes=('','_t'))
def whole(r): T,y=G[r.k][:2];w=r.w/48;a=T[(T>r.t-1.6*w)&(T<r.t+1.6*w)];return len(a)>.93*3.2*w*48 and np.diff(a).max()<.15
v=v[[whole(r) for r in v.itertuples()]];v=v[v.sn>60].sort_values('g_t').head(28);f=lambda s:ImageFont.load_default(s);W,Hh,nc=390,230,4;im=Image.new('RGB',(W*nc,Hh*7+30),'white');D=ImageDraw.Draw(im)
for j,r in enumerate(v.itertuples()):
    T,y=G[r.k][0],G[r.k][2];x0,y0=W*(j%nc),Hh*(j//nc);h=max(2.2*r.w/48,.6);i=abs(T-r.t)<h;X,y=T[i]-r.t,y[i];o=abs(X)>1.4*r.w/48;Y=100*(y/np.polyval(np.polyfit(X[o],y[o],1),X)-1);lo,hi=Y.min(),max(Y.max(),0);p=(hi-lo)*.08;lo-=p;hi+=p;fx=lambda u:x0+44+(W-58)*(u+h)/2/h;fy=lambda q:y0+30+(Hh-58)*(hi-q)/(hi-lo)
    for a,b in zip(fx(X),fy(Y)): D.ellipse([a-1.6,b-1.6,a+1.6,b+1.6],fill='#1d3557')
    D.rectangle([x0+44,y0+30,x0+W-14,y0+Hh-28],outline='#999');D.text((x0+44,y0+12),'G %.1f, every %.1f days, %.0f R☉'.replace('R☉','solar radii')%(r.g_t,r.period_t,r.giant_rsun),fill='black',font=f(14))
    d=-min(Y);z=min([1,2,5,10,20,40],key=lambda s:abs(s-.7*d));D.text((x0+40,fy(0)),'0',fill='black',font=f(12),anchor='rm');D.text((x0+40,fy(-z)),'-%g%%'%z,fill='black',font=f(12),anchor='rm')
    for u in np.arange(-np.floor(h),np.floor(h)+1,max(1,np.floor(h/2))): D.text((fx(u),y0+Hh-24),'%+d'%u if u else '0',fill='black',font=f(12),anchor='mt')
D.text((W*nc/2,Hh*7+16),'days from the middle of the eclipse; light in per cent of the whole',fill='black',font=f(15),anchor='mm');im.save(H+'bright-giants.png');print(len(v),im.size)
