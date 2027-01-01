"""two-giants.png: both eclipses, TESS and ZTF on the fitted orbit.   python3 figure.py"""
import json,numpy as np,sys,os
sys.argv=['x'];H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import orbit as O
from PIL import Image,ImageDraw,ImageFont
x=np.array(json.load(open(H+'orbit.json')));W,Hh=1500,760;im=Image.new('RGB',(W,Hh),'white');d=ImageDraw.Draw(im)
def font(s):
    for p in('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',):
        if os.path.exists(p): return ImageFont.truetype(p,s)
    return ImageFont.load_default(s)
F,G=font(20),font(25);P,T0=x[:2];C=dict(T='#222222',g='#1b8a5a',r='#c8553d');L=dict(T='TESS, January 2024',g='ZTF green, 2018-2024',r='ZTF red, 2018-2024')
g=np.linspace(0,P,100001)+T0+20;dd,fr=O.pos(g,*x[:4],x[6]);T2=g[~fr][dd[~fr].argmin()]
for k,(tc,ttl) in enumerate(((T0,'The smaller giant passes behind'),(T2,'The smaller giant crosses in front'))):
    x0=95+k*710;w=660;y0,h=90,560;fx=lambda t:x0+w*(t+12)/24;fy=lambda f:y0+h*(1.05-f)/.5
    d.rectangle([x0,y0,x0+w,y0+h],outline='#888');d.text((x0,y0-45),ttl,fill='#222',font=G)
    for v in(1,.9,.8,.7,.6):
        d.line([x0,fy(v),x0+w,fy(v)],fill='#e4e4e4')
        if k==0: d.text((x0-58,fy(v)-12),'%d%%'%(100*v),fill='#444',font=F)
    for v in range(-10,11,5): d.line([fx(v),y0+h,fx(v),y0+h+7],fill='#888');d.text((fx(v)-12,y0+h+10),'%d'%v,fill='#444',font=F)
    d.text((x0+w/2-120,y0+h+42),'days from the middle',fill='#444',font=F);t=np.linspace(-12,12,800);d.line([(fx(a),fy(b)) for a,b in zip(t,O.model(x,'T',tc+t))],fill='#8a8fd8',width=5)
    for b,tt,y,s in O.D:
        m=O.model(x,b,tt);y=y*(m@m)/(m@y);u=((tt-tc)/P+.5)%1-.5;i=abs(u*P)<12;R=3 if b=='T' else 6
        for a,c in zip(u[i]*P,y[i]): d.ellipse([fx(a)-R,fy(c)-R,fx(a)+R,fy(c)+R],fill=C[b])
for j,b in enumerate('Tgr'): d.ellipse([850,500+j*34,862,512+j*34],fill=C[b]);d.text((875,494+j*34),L[b],fill='#222',font=F)
im.save(H+'two-giants.png')
