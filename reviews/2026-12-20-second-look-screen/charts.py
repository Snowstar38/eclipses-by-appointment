"""Review panels from the calibrated series and the audited event table."""
from pathlib import Path
import csv,sys,json,math
from collections import defaultdict
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
bg='#0a1f30';ink='#f5f7f1';dim='#b4cad6';mint='#66e2cf';gold='#ffc16a';grid='#284458'
@lru_cache(None)
def font(n,b=False):
 for name in ['segoeui'+('b' if b else '')+'.ttf','DejaVuSans'+('-Bold' if b else '')+'.ttf']:
  try:return ImageFont.truetype(name,n)
  except OSError:pass
 return ImageFont.load_default()
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def bins(x,y,n,left,right):
 ix=np.floor((x-left)*n/(right-left)).astype(int)
 m=(ix>=0)&(ix<n)
 z=np.full(n,np.nan)
 k=np.argsort(ix[m])
 groups,first=np.unique(ix[m][k],return_index=True)
 if len(groups):z[groups]=[np.median(a) for a in np.split(y[m][k],first[1:])]
 return left+(np.arange(n)+.5)*(right-left)/n,z
def chart(r,events,t,f,output):
 im=Image.new('RGB',(1100,620),bg)
 D=ImageDraw.Draw(im)
 def text(x,y,label,col=ink,n=16,b=False,a='lm'):D.text((x,y),label,col,font=font(n,b),anchor=a)
 def panel(col,row,title,unit,x,y,ticks,color,line=False):
  x,y=np.array(x,float),np.array(y,float)
  left,top=85+534*col,120+226*row
  w,h=434,145
  text(left,top-26,title,ink,18,True)
  text(left+w,top-26,unit,dim,14,False,'rm')
  if not np.isfinite(y).any():
   text(left+10,top+74,'No samples',dim);return
  lo,hi=min(np.nanmin(y),0),max(np.nanmax(y),0)
  b=max(.02,.09*(hi-lo));lo-=b;hi+=b
  X=lambda a:left+w*(a-ticks[0])/(ticks[-1]-ticks[0])
  Y=lambda a:top+h*(hi-a)/(hi-lo)
  for a in ticks:
   D.line((X(a),top,X(a),top+h),grid)
   text(X(a),top+h+16,f'{a:g}',dim,14,False,'mm')
  D.line((left,Y(0),left+w,Y(0)),'#517083')
  text(left-10,Y(0),'0',dim,14,False,'rm')
  for a in [lo+b,hi-b]:
   if abs(a)>1.9*b:text(left-10,Y(a),f'{a:.1f}',dim,14,False,'rm')
  prev=None
  for a,k in zip(x,y):
   if not np.isfinite(k):prev=None;continue
   pt=X(a),Y(k)
   if line and prev:D.line([prev,pt],color,2)
   if not line or len(x)<100:
    z=3.4 if not line else 2
    D.ellipse((pt[0]-z,pt[1]-z,pt[0]+z,pt[1]+z),fill=color)
   prev=pt
 tic=r['tic']
 p,e,d=map(float,(r['period_days'],r['epoch_btjd'],r['duration_h']))
 ph=((t-e)/p+.5)%1-.5
 y=1000*(f/np.median(f)-1)
 text(32,35,f"{r['review_id']}    /    TIC {tic}",ink,26,True)
 text(1065,35,f"{r['tier'].upper()}    ·    {p:.8f} days    ·    {r['primary_events']} primary times",mint,18,True,'rm')
 D.line((32,64,1068,64),grid)
 panel(0,0,'Orbital phase','flux change (ppt)',*bins(ph,y,200,-.5,.5),[-.5,-.25,0,.25,.5],mint,True)
 lim=round(min(.45*24*p,1.6*d),1)
 panel(1,0,'Hours from primary','flux change (ppt)',*bins(ph*24*p,y,64,-lim,lim),[-lim,-lim/2,0,lim/2,lim],gold,True)
 ev=[a for a in events if a['kind']=='primary' and (a['good']=='1' or (tic=='301891357' and a['sector']=='1' and a['snr'] and float(a['snr'])>20)) and a['btjd']]
 dates=np.array([float(a['btjd']) for a in ev])
 residual=(dates-e-np.rint((dates-e)/p)*p)*1440
 depths=[float(a['depth_ppt'] or 'nan') for a in ev]
 if len(dates):
  lower=math.floor(dates.min());upper=math.ceil(dates.max())
  if upper-lower<2:upper+=2
  ticks=[lower,round((lower+upper)/2),upper]
 else:ticks=[0,1]
 panel(0,1,'Primary times','O − C (min)',dates,residual,ticks,mint)
 panel(1,1,'Primary depths','depth (ppt)',dates,depths,ticks,gold)
 text(32,556,'Top    Median QLP flux in phase bins before wave removal. Gaps mark empty bins.' if tic!='1340608' else 'Top    Median QLP flux from sector 89. See the separate aperture series for sector 99.',dim,16)
 text(32,584,'Bottom    Individual measured events by BTJD. Timing offsets use the adopted linear reference.',dim,16)
 im.save(output)
def render(here,stage,hosts,out):
 queue=rows(stage/'queue.csv')
 events=defaultdict(list)
 for r in rows(here/'timing/events.csv'):events[r['tic']].append(r)
 omit={'207581780':[99,100,101,102],'1989681813':[27,67],'1340608':[8,35,62,99],'300394159':[99,100],'308268407':[99,100],'355742246':[24],'10666171':[25],'139675071':[33],'258340407':[26,53],'260895135':[54],'387283891':[78]}
 key={r['tic']:r for r in hosts}
 out.mkdir(parents=True,exist_ok=True)
 for batch in sorted({r['batch'] for r in queue}):
  with np.load(stage/'curves'/(batch+'.npz'),allow_pickle=False) as z:
   for q in queue:
    t=q['tic']
    if q['batch']!=batch or t not in key:continue
    time,f,s=[z[t+'_'+k] for k in ['t','f','s']]
    good=~np.isin(s,omit.get(t,[]))
    if t in ('138054549','327350030'):
     good&=~((s==85)&(((time>3611.1)&(time<3612.5))|((time>3624.2)&(time<3625.6))))
    assert sum(good)>0,t
    chart(key[t],events[t],time[good],f[good],out/(t+'.png'))
if __name__=='__main__':
 here=Path(__file__).resolve().parent
 render(here,here.parent/'2026-12-20-next-400',rows(here/'host-stars.csv'),here/'reports')
