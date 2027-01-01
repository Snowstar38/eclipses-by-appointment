"""giant-pairs.png: the clocks of six hidden pairs on Gaia's orbits, the weight ratios of all, and R5160's pair going behind its giant.   python3 figure.py"""
import os,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/';f=lambda s:ImageFont.load_default(s);im=Image.new('RGB',(1320,1180),'white');D=ImageDraw.Draw(im)
t=pd.read_csv(H+'lags.csv',dtype={'gaia_dr4':str});m=pd.read_csv(H+'giants-with-pairs.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4')
def box(x0,y0,w,h,xl,yl,xt,yt,xr,yr,title,tc='black'):
    fx=lambda v:x0+w*(v-xr[0])/(xr[1]-xr[0]);fy=lambda v:y0+h*(yr[1]-v)/(yr[1]-yr[0]);D.rectangle([x0,y0,x0+w,y0+h],outline='#aaa');D.text((x0,y0-20),title,fill=tc,font=f(14))
    for v in xt: D.text((fx(v),y0+h+4),'%g'%v,fill='#333',font=f(12),anchor='mt')
    for v in yt: D.text((x0-5,fy(v)),'%g'%v,fill='#333',font=f(12),anchor='rm')
    D.text((x0+w/2,y0+h+20),xl,fill='#333',font=f(12),anchor='mt')
    if yl: D.text((x0+5,y0+4),yl,fill='#555',font=f(12))
    return fx,fy
dot=lambda x,y,r,c:D.ellipse([x-r,y-r,x+r,y+r],fill=c)
for i,r in enumerate(['5713669146486271744','3255880261738996096','531656619844910720','2086075927893003648','497238847877377792','430109436760422656']):
    z=t[t.gaia_dr4==r];x0=60+(i%3)*430;y0=40+(i//3)*260;q=m.loc[r];hi=max(abs(z.lag_min).max(),abs(z.path_min).max())*1.15;st=max(1,round(hi/2));fx,fy=box(x0,y0,370,190,'turns of Gaia\'s orbit','minutes late',(0,.5,1),(-st,0,st),(0,1),(-hi,hi),'G %.1f, pair %.3f d, giant every %.0f d'%(q.G,q.clock_d,q.orbit_d))
    o=z.sort_values('phase')
    for a,b,e in zip(o.phase,o.lag_min,o.err_min): D.line([fx(a),fy(b-e),fx(a),fy(b+e)],fill='#1d3557');dot(fx(a),fy(b),3,'#1d3557')
    for a,p in zip(o.phase,o.path_min): D.line([fx(a)-6,fy(p),fx(a)+6,fy(p)],fill='#d1495b',width=3)
s=m[(m.status=='solid')&(m.ratio_err<.2*m.ratio)].sort_values('ratio');fx,fy=box(60,600,560,500,'weight of the giant over weight of its pair','',(0,.5,1,1.5,2),(),(0,2.3),(0,len(s)+1),'%d giants: hardly a pair outweighs its giant twice over (line)'%len(s));D.line([fx(.5),600,fx(.5),1100],fill='#d1495b',width=2)
for i,(a,e) in enumerate(zip(s.ratio,s.ratio_err)): D.line([fx(a-e),fy(i+1),fx(a+e),fy(i+1)],fill='#8aa',width=1);dot(fx(a),fy(i+1),3,'#1d3557')
d=np.loadtxt(H+'r5160-model.csv',delimiter=',',skiprows=1);d=d[d[:,0]<1727];fx,fy=box(700,600,560,500,'days, BTJD - 1700 (August 2019)','light, per cent',(12,14,16,18,20,22,24,26),(-3,-2,-1,0),(1711.2,1727.2),(-3.5,.6),'R5160: the two stars of its pair go behind the giant one by one')
fx,fy=(lambda v:700+560*(v-1711.2)/16),(lambda v:600+500*(.6-v)/4.1)
D.rectangle([701,1101,1259,1118],fill='white')
for v in range(1712,1728,2): D.text((fx(v),1104),'%d'%(v-1700),fill='#333',font=f(12),anchor='mt')
for a,b in zip(d,d[1:]):
    if b[0]-a[0]<.05: D.line([fx(a[0]),fy(100*a[2]-100),fx(b[0]),fy(100*b[2]-100)],fill='#d1495b',width=2)
for a in d: dot(fx(a[0]),fy(100*a[1]-100),2,'#1d3557')
im.save(H+'giant-pairs.png')
