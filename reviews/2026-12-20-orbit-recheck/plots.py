"""TESS aperture flux, eclipse shapes and event timing residuals."""
from base import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np,math
from functools import lru_cache
bg='#0c1e30';fg='#f6f5ec';dim='#b2c6d5';cyan='#69e2d5';gold='#ffc36b';grid='#31485e'
@lru_cache(None)
def font(n,b):
 try:return ImageFont.truetype('segoeui'+('b' if b else '')+'.ttf',n)
 except OSError:return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def chart(r,output):
 t=r['tic']
 p=json.load((here/'timing/stars'/f'{t}.json').open())
 im=Image.new('RGB',(1110,620),bg)
 dr=ImageDraw.Draw(im)
 def label(x,y,s,c=fg,n=17,b=False,a='lm'):dr.text((x,y),s,font=font(n,b),fill=c,anchor=a)
 def panel(col,row,title,x,y,xt,colour,unit,fl=True):
    l=87+col*538; h=116+row*241;w=441;ht=142
    label(l,h-30,title,fg,18,True)
    label(l+w,h-30,unit,dim,15,False,'rm')
    lo,hi=min(np.nanmin(y),0),max(np.nanmax(y),0)
    buf=max((hi-lo)*.08,.01)
    yl=lo-buf;yh=hi+buf
    def Y(v):return h+ht*(yh-v)/(yh-yl)
    def X(v):return l+(v-xt[0])/(xt[-1]-xt[0])*w
    for v in (hi,lo):
        if abs(v)<1.65*buf:continue
        label(l-9,Y(v),f'{v:+.1f}',dim,15,False,'rm')
    label(l-9,Y(0),'0',dim,15,False,'rm')
    for v in xt:
        dr.line((X(v),h,X(v),h+ht),grid)
        label(X(v),h+18+ht,f'{v:g}',dim,15,False,'mm')
    dr.line((l,Y(0),l+w,Y(0)),'#547087')
    last=None
    for xx,yy in zip(x,y):
        if not np.isfinite(yy):last=None;continue
        pt=X(xx),Y(yy)
        if last and fl:dr.line([last,pt],colour,2)
        if not fl or len(x)<100:
            a=2.6 if fl else 3.1
            dr.ellipse((pt[0]-a,pt[1]-a,pt[0]+a,pt[1]+a),fill=colour)
        last=pt
 label(36,34,r['review_id']+'   /   TIC '+t,fg,26,True)
 label(1070,34,f"{r['tier'].upper()}     ·     {p['P']:.7f} days     ·     {p['good_events']} primary times",cyan,18,True,'rm')
 dr.line((35,60,1075,60),grid)
 def flux(k):return (np.array(p[k],float)-1)*1000
 full=flux('fold_full')
 panel(0,0,'Orbital phase',(np.arange(200)+.5)/200-.5,full,[-.5,-.25,0,.25,.5],cyan,'flux change (ppt)')
 x=((np.arange(60)+.5)/10-3)*p['T14_h']
 w=round(3*p['T14_h']+.05,1)
 xt=[-w,-w/2,0,w/2,w]
 panel(1,0,'Primary  /  hours',x,flux('fold_prim'),xt,cyan,'flux change (ppt)')
 ev=[e for e in p['events'] if e['good']]
 z=np.array([e['tc'] for e in ev])
 if r['secondary_phase']:
    panel(0,1,'Secondary  /  hours',x,flux('fold_sec'),xt,gold,'flux change (ppt)')
 else:
    panel(0,1,'Before trend removal',(np.arange(100)+.5)/100-.5,flux('fold_raw'),[-.5,-.25,0,.25,.5],gold,'flux change (ppt)')
 residual=(z-p['T0']-p['P']*np.array([e['n'] for e in ev]))*1440
 panel(1,1,'Observed − fitted',z,residual,np.linspace(math.floor(z.min()),math.ceil(z.max()),3),gold,'minutes vs BTJD',False)
 label(36,577,f"TESS   /   QLP     ·     {p['mode']} fit     ·     primary depth {p['depth_ppt']:.2f} ppt     ·     primary duration {p['T14_h']:.2f} h     ·     timing RMS {p['timing_rms_min']:.2f} min",dim,17)
 im.save(output/f'{t}.png')
if __name__=='__main__':
 for r in read(here/'host-stars.csv'):chart(r,here/'reports')
