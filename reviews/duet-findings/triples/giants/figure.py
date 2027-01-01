"""Two pairs crossing their giants, and the swing of their clocks -> giants.png     python3 figure.py"""
import numpy as np,re
from PIL import Image,ImageDraw,ImageFont
f=lambda s:ImageFont.load_default(s);im=Image.new('RGB',(1240,860),'white');D=ImageDraw.Draw(im)
def frame(x0,y0,w,h,X,Y,title,xl,yl,xt,yt):
    lo,hi=min(Y),max(Y);p=(hi-lo)*.07;lo-=p;hi+=p;a,b=min(X),max(X);p=(b-a)*.02;a-=p;b+=p;fx=lambda u:x0+w*(u-a)/(b-a);fy=lambda v:y0+h*(hi-v)/(hi-lo);D.rectangle([x0,y0,x0+w,y0+h],outline='#999');D.text((x0,y0-22),title,fill='black',font=f(16))
    for t in xt: D.text((fx(t),y0+h+5),'%g'%t,fill='black',font=f(13),anchor='mt')
    for t in yt: D.text((x0-5,fy(t)),'%g'%t,fill='black',font=f(13),anchor='rm')
    D.text((x0+w/2,y0+h+24),xl,fill='black',font=f(13),anchor='mt');D.text((x0,y0-4),yl,fill='#555',font=f(12),anchor='ls') if 0 else D.text((x0+w-4,y0+h-6),yl,fill='#555',font=f(12),anchor='rs');return fx,fy
dot=lambda x,y,c,r=2:D.ellipse([x-r,y-r,x+r,y+r],fill=c)
for j,(i,c,nm,tk,yk) in enumerate((('4318896349869520384',2424.54,'G 9.2, pair of 1.54 days, every 107 days',(-1,0,1),(0,-4,-8)),('2221801391269240192',3575.07,'G 11.7, touching pair of 0.85 days, every 715 days',(-4,-2,0,2,4),(0,-2)))):
    t,y,pair,m=np.loadtxt('crossing-%s.csv'%i,delimiter=',',skiprows=1).T;A=np.c_[np.ones(len(t)),t-c];k=np.linalg.lstsq(A,y-m,rcond=None)[0];y=100*(y-A@k-1);m=100*(m-1);x0=70+j*610
    fx,fy=frame(x0,40,520,330,t-c,np.r_[y,m],nm,'days from the middle of the crossing','light, per cent',tk,yk)
    g=np.flatnonzero(np.diff(t)<.1)
    for a in g: D.line([fx(t[a]-c),fy(m[a]),fx(t[a+1]-c),fy(m[a+1])],fill='#d1495b',width=2)
    for a,b in zip(t-c,y): dot(fx(a),fy(b),'#1d3557')
    R=[l.split() for l in open('clock-%s-output.txt'%i) if re.match(r'\s*\d+\s+\d+\.\d+\s',l)];R=np.array(R,float);q={'4318896349869520384':(107.0338,0),'2221801391269240192':(715.18,0)}[i][0];ph=((R[:,1]-c)/q)%1;o=np.argsort(ph);off=np.mean(R[:,2]-R[:,4])
    L=R[:,2];fx,fy=frame(x0,470,520,320,[0,1],np.r_[L-R[:,3],L+R[:,3]],'how late the pair\'s eclipses come','turns of the wide orbit since a crossing','minutes',(0,.25,.5,.75,1),(-5,0,5,10) if j else (-2,0,2))
    for a,b,e in zip(ph,L,R[:,3]): D.line([fx(a),fy(b-e),fx(a),fy(b+e)],fill='#1d3557',width=2);dot(fx(a),fy(b),'#1d3557',4)
    pp=[(fx(ph[a]),fy(R[a,2]-R[a,5])) for a in o]
    for a in pp: D.line([a[0]-7,a[1],a[0]+7,a[1]],fill='#d1495b',width=3)
im.save('giants.png')
