"""Plot median flux profiles of bracketed events in two square apertures."""
from measure import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from collections import defaultdict
@lru_cache(None)
def ft(s,b):
 for base in ('segoeui'+('b' if b else '')+'.ttf','DejaVuSans'+('-Bold' if b else '')+'.ttf'):
  try:return ImageFont.truetype(base,s)
  except OSError:pass
 return ImageFont.load_default()
im=Image.new('RGB',(1440,905),'#0B1C2A');d=ImageDraw.Draw(im)
ink='#F8F6EB';dim='#B7C9D7';line='#294559';sea='#6FE4CC';amber='#FFCA75'
def txt(x,y,s,col=ink,size=21,b=False,a='lm'):d.text((x,y),s,col,font=ft(size,b),anchor=a)
txt(50,43,'TESS    /    ECLIPSE PHOTOMETRY                                         ',sea,17,True)
txt(50,99,'One eclipse deepens as another fades',ink,46,True)
txt(50,155,'Flux lost near the predicted primary, in parts per thousand. Each column shares a vertical scale.',dim,23)
for x,s,c in [(1000,'3 × 3 pixels',sea),(1198,'5 × 5 pixels',amber)]:
 d.line((x,46,x+40,46),c,4)
 txt(x+50,45,s,c,19,True)
m=defaultdict(list)
for row,v in panels():
 if v is not None:m[row['tic'],row['sector'],row['aperture']].append((row['deficit_ppt'],v))
for col,(tic,ss,limit,yt) in enumerate([('1340608',[62,89,99],3,[0,15,30]),('143047115',[36,63,100],9,[0,4,8])]):
 x=50+col*700
 txt(x,217,'TIC '+tic,ink,32,True)
 txt(x+625,218,'Core deficit',dim,19,True,'rm')
 for j,sec in enumerate(ss):
  y=276+166*j
  left=x+65;w=420;h=110
  X=lambda a:left+.5*w*(a/limit+1)
  Y=lambda a:y+h*(a/yt[-1])
  for a in yt:
   txt(left-12,Y(a),str(a),dim,16,False,'rm')
   d.line((left,Y(a),left+w,Y(a)),line if a else '#517085',2)
  for k in [-limit,0,limit]:
   d.line((X(k),y-14,X(k),y+h+10),line,1)
   if j==2:txt(X(k),y+h+19,f'{k:+d}' if k else '0',dim,17,False,'mt')
  for ap,color in [(5,amber),(3,sea)]:
   a=m[tic,sec,ap];values=np.array([z[0] for z in a])
   xx,yy=map(np.concatenate,zip(*(z[1] for z in a)))
   idx=np.floor((xx/limit+1)*14.5)
   prev=None
   for k in range(29):
    q=idx==k
    if not q.any():prev=None;continue
    u=X((k-14)*limit/14.5);v=Y(float(np.median(yy[q])))
    if prev:d.line((prev,(u,v)),color,4 if ap==3 else 3)
    d.ellipse((u-2.6,v-2.6,u+2.6,v+2.6),fill=color);prev=(u,v)
  txt(x+625,y+4,'Sector '+str(sec),ink,20,True,'rm')
  txt(x+625,y+49,f'{np.median(values):.2f}',sea,32,True,'rm')
  txt(x+625,y+92,f"{len(values)} event"+('s' if len(values)!=1 else ''),dim,17,False,'rm')
 txt(x+275,790,'Hours from predicted minimum',dim,19,False,'mm')
d.line((50,823,1390,823),line,2)
txt(50,861,'Numbers give the median 3 × 3 core deficit. Both apertures use the same exposures. Only events with two measured shoulders enter.',dim,19)
im.save(here/'changing.png')
