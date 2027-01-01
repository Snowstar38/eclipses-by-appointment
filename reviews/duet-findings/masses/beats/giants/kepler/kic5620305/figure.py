"""ringing.svg: the giant's own ringing in Kepler's light once its partner's waves are out.   python3 figure.py (needs ringing.npz)"""
import os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';z=np.load(H+'ringing.npz');X,S,p=z['X'].astype(float),z['S'].astype(float),z['p'];A,sl,cu,h,nm,s,D,eps,wd=p;L=np.log(X/100);B=np.exp(A+sl*L+cu*L*L);q=S/B;b=7;n=len(q)//b*b;g=np.ones(n//b,bool);k=np.ones(5)/5;r=np.convolve(q,k,'same')
INK,SUB,GRID,BL,OR='#191919','#666666','#e4e4e4','#257de0','#f47230';W,HT,x0,w,y0,ht=1000,420,70,890,370,270;lo,hi=70,136;m=(X>lo)&(X<hi);top=4.5
fx=lambda v:x0+(v-lo)/(hi-lo)*w;fy=lambda v:y0-np.clip(v,0,top)/top*ht
o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {HT}" font-family="system-ui,Segoe UI,Helvetica,Arial,sans-serif" font-size="13"><rect width="{W}" height="{HT}" fill="#ffffff"/>']
T=lambda x,y,t,a='start',c=INK,z=13,f=400:o.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" fill="{c}" font-size="{z}" font-weight="{f}">{t}</text>')
for v in range(70,137,10): o.append(f'<line x1="{fx(v):.1f}" y1="{y0}" x2="{fx(v):.1f}" y2="{y0+5}" stroke="{SUB}" stroke-width="1"/>');T(fx(v),y0+20,str(v),'middle',SUB,12)
for v in(0,1,2,3,4): o.append(f'<line x1="{x0}" y1="{fy(v):.1f}" x2="{x0+w}" y2="{fy(v):.1f}" stroke="{GRID}" stroke-width="1"/>');T(x0-8,fy(v)+4,str(v),'end',SUB,12)
for i in range(5,20):
    c=(i+eps%1-.06+(0))*D
    if lo<c<hi: o.append(f'<rect x="{fx(c-.16*D):.1f}" y="{y0-ht}" width="{fx(c+.16*D)-fx(c-.16*D):.1f}" height="{ht}" fill="#f47230" opacity="0.16"/>')
o.append('<polyline fill="none" stroke="#257de0" stroke-width="1.6" points="'+' '.join(f'{fx(a):.1f},{fy(c):.1f}' for a,c in zip(X[m],r[m]))+'"/>')
T(x0,30,"The giant of KIC 5620305 rings every 8.29 microhertz",'start',INK,16,600);T(x0,52,'power over the background, half a microhertz wide, 160 waves of its partner taken out; shaded: a comb 8.29 apart','start',SUB,12);T(x0,84,'power','start',SUB);T(x0+w/2,y0+42,'microhertz','middle',SUB);o.append('</svg>');open(H+'ringing.svg','w').write('\n'.join(o))
