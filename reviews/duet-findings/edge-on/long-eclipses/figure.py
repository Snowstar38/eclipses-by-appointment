"""Five slow pairs, both eclipses of each, with the fitted discs -> long-eclipses.svg   (after pairfit.py)"""
import pickle,numpy as np,pairfit as F
R=pickle.load(open('pairfit.pkl','rb'));W,H=300,170;S=[]
def panel(x0,y0,r,p,D,kind,title):
    P,T0=p[0],p[1];X=[];Y=[]
    e=np.hypot(p[2],p[3]);tt=np.linspace(0,1,6001)*P+T0;m=F.model(tt,p);far=(np.abs((tt-T0)/P-.5)<.35);c=T0 if kind=='a' else tt[far][m[far]<1-.5*(1-m[far].min())].mean()
    for t,y,Q,h in D:
        f=F.model(t,p);z=y-f;n=round((t.mean()-c)/P);u=t-c-n*P
        if abs(u.mean())>3: continue
        X+=list(u);Y+=list(f+z-Q@(Q.T@z))
    X,Y=np.array(X),np.array(Y);w=max(1.2,1.25*np.ptp(tt[(np.abs(tt-c)<P/4)&(m<.9999)]) if kind!='a' else 1.25*2*np.max(np.abs(tt-T0)[(np.abs(tt-T0)<P/4)&(m<.9999)]))/2+.3;k=np.abs(X)<w;X,Y=X[k],Y[k];lo,hi=min(Y.min(),.999),max(Y.max(),1.001);d=hi-lo;lo-=.06*d;hi+=.1*d
    fx=lambda u:x0+38+(W-50)*(u+w)/2/w;fy=lambda v:y0+24+(H-50)*(hi-v)/(hi-lo)
    S.append('<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#999"/>'%(x0+38,y0+24,W-50,H-50));S.append('<text x="%g" y="%g" font-size="11">%s</text>'%(x0+38,y0+18,title))
    for a,b in zip(X,Y): S.append('<circle cx="%.1f" cy="%.1f" r="1.1" fill="#345"/>'%(fx(a),fy(b)))
    g=np.linspace(-w,w,241);S.append('<polyline fill="none" stroke="#d33" stroke-width="1.2" points="%s"/>'%' '.join('%.1f,%.1f'%(fx(a),fy(b)) for a,b in zip(g,F.model(g+c,p))))
    for v in(1.,round(1-(1-Y.min())*.9,3)): S.append('<text x="%g" y="%.1f" font-size="9" text-anchor="end">%.3g</text>'%(x0+35,fy(v)+3,v))
    for u in range(-int(w),int(w)+1): S.append('<text x="%.1f" y="%g" font-size="9" text-anchor="middle">%d</text>'%(fx(u),y0+H-14,u))
for i,(r,p,e,c2,n,_,D) in enumerate(R):
    panel(0,i*H,r,p,D,'b','TIC %s (%.3f d): small star hidden'%(r[1:],p[0]));panel(W,i*H,r,p,D,'a','small star in front')

# the same as a PNG
import re
from PIL import Image,ImageDraw,ImageFont
k=2;im=Image.new('RGB',(2*W*k,(5*H+12)*k),'white');d=ImageDraw.Draw(im);t=''.join(S)
try: fo={s:ImageFont.load_default(s*k) for s in(9,11)}
except TypeError: fo={s:ImageFont.load_default() for s in(9,11)}
for a,b,c,e in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"',t): a,b,c,e=[float(v)*k for v in(a,b,c,e)];d.rectangle([a,b,a+c,b+e],outline='#999')
for a,b in re.findall(r'cx="([-\d.]+)" cy="([-\d.]+)"',t): a,b=float(a)*k,float(b)*k;d.ellipse([a-2,b-2,a+2,b+2],fill='#345')
for s in re.findall(r'points="([^"]+)"',t): d.line([tuple(float(v)*k for v in q.split(',')) for q in s.split()],fill='#d33',width=3)
for a,b,c,z,x in re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="(\d+)"( text-anchor="\w+")?>([^<]*)',t): d.text((float(a)*k,float(b)*k),x,fill='black',font=fo[int(c)],anchor={'':'ls',' text-anchor="end"':'rs',' text-anchor="middle"':'ms'}[z])
d.text((W*k,(5*H+8)*k),'days from the middle of the eclipse',fill='black',font=fo[11],anchor='ms');im.save('long-eclipses.png')
