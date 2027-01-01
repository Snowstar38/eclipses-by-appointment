"""hidden.png: R5209's pair before and behind its giant, TIC 197066119's pair behind its own.   python3 hidden_figure.py"""
import os,numpy as np
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/';f=lambda s:ImageFont.load_default(s);im=Image.new('RGB',(1300,820),'white');D=ImageDraw.Draw(im)
A=np.loadtxt(H+'r5209-light.csv',delimiter=',',skiprows=1);M=np.loadtxt(H+'r5209-model.csv',delimiter=',',skiprows=1);N=np.loadtxt(H+'t197066119-model.csv',delimiter=',',skiprows=1)
def pan(n,t,y,m,title,c,lo,hi,hw):
    x0=70+(n%2)*640;y0=40+(n//2)*400;X=lambda v:x0+(v+hw)/(2*hw)*550;Y=lambda v:y0+300*(hi-np.clip(v,lo,hi))/(hi-lo);D.rectangle([x0,y0,x0+550,y0+300],outline='#aaa');D.text((x0,y0-22),title,fill='black',font=f(15))
    for v in range(-int(hw),int(hw)+1,2): D.text((X(v),y0+304),'%d'%v,fill='#333',font=f(12),anchor='mt')
    for v in np.arange(np.ceil(lo*200)/2,hi*100+.01,.5): D.text((x0-5,Y(v/100)),'%g'%v,fill='#333',font=f(12),anchor='rm')
    D.text((x0+275,y0+322),'days from %s; light in per cent'%c,fill='#333',font=f(12),anchor='mt');g=np.flatnonzero(np.diff(t)<.1)
    if m is not None:
        for i in g: D.line([X(t[i]),Y(m[i]),X(t[i+1]),Y(m[i+1])],fill='#d1495b',width=2)
    for a,b in zip(t,y): D.ellipse([X(a)-1.6,Y(b)-1.6,X(a)+1.6,Y(b)+1.6],fill='#1d3557')
import json;p=json.load(open(H+'r5209-fit.json'))
for n,l,nm in((0,0,'R5209: its pair crosses the giant, August 2021'),(1,12,'R5209: the same crossing twelve laps on, July 2024')):
    c=p['tc']+l*p['P'];k=abs(M[:,0]-c)<5.5;t=M[k,0]-c;o=abs(t)>2.3;q=np.polyfit(t[o],M[k,2][o],3);b=np.polyval(q,t);pan(n,t,M[k,1]/b-1,M[k,2]/b-1,nm,'mid-crossing',-.021,.004,5.5)
c=p['tc']+4*p['P']-38.74;k=abs(A[:,1]-c)<5.5;t=A[k,1]-c;y=A[k,2];o=(t<-.5)|(t>2.4);q=np.polyfit(t[o],y[o],3);pan(2,t,y/np.polyval(q,t)-1,None,'R5209: and half a turn earlier it comes out from behind, June 2022','Gaia\'s date',-.012,.004,5.5)
p=json.load(open(H+'t197066119-fit.json'));t=N[:,0]-p['tc'];k=abs(t)<8;t=t[k];o=abs(t)>2.9;q=np.polyfit(t[o],N[k,2][o],3);b=np.polyval(q,t);pan(3,t,N[k,1]/b-1,N[k,2]/b-1,'TIC 197066119: its pair goes behind, January 2020','the middle',-.022,.006,8)
im.save(H+'hidden.png')
