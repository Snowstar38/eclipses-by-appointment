"""vanish.svg: AF Ari's eclipse of 2024 November 16 in TESS's sector 85, and its flicker through it.   python3 figure.py   (light.npz, eclipses.npz)"""
import os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';Z=np.load(H+'light.npz');E=np.load(H+'eclipses.npz');T0=3630.986
k=Z['s']==85;t,r,z=Z['t'][k]-T0,Z['r'][k]*1e6,Z['z'][k];te,ye=E['t85']-T0,E['y85'];ye=ye/np.median(ye[abs(te)>1.5]);X=lambda x:80+(x+2.6)/7.3*740
INK,MUT,GRID,BLUE,GREY='#0b0b0b','#52514e','#e1e0d9','#2a78d6','#eeede8';o=[]
def txt(x,y,s,c=MUT,a='start',z=13,w=400): o.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{z}" font-weight="{w}" text-anchor="{a}">{s}</text>')
txt(20,30,'The flicker stops when the hidden star goes behind its giant',INK,z=18,w=600);txt(20,50,'AF Ari, magnitude 6.4, TESS sector 85. Shaded: the vibrating star is wholly behind the giant.')
o.append(f'<rect x="{X(-.80):.1f}" y="70" width="{X(.80)-X(-.80):.1f}" height="400" fill="{GREY}"/>')
Y=lambda v:90+(1.005-v)/.145*150
for v in(1,.95,.9): o.append(f'<line x1="80" x2="820" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>');txt(72,Y(v)+4,f'{v*100:.0f}%',a='end')
o+= [f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="1.6" fill="{BLUE}"/>' for a,b in zip(te,ye) if a>-2.6];txt(85,84,'All the light',INK,w=600)
U=lambda v:375-v/1200*80
for v in(1000,0,-1000): o.append(f'<line x1="80" x2="820" y1="{U(v):.1f}" y2="{U(v):.1f}" stroke="{GRID}"/>');txt(72,U(v)+4,f'{v/1e4:+.1f}%' if v else '0',a='end')
txt(85,290,'Its flicker, slow changes taken out',INK,w=600)
for g in np.split(np.arange(len(t)),np.flatnonzero((np.diff(t)>.05)|(np.diff(z)!=0))+1):
    g=g[(t[g]>-2.6)&(t[g]<4.7)]
    if len(g)>2: o.append(f'<polyline fill="none" stroke="{BLUE}" stroke-width="1.2" points="'+' '.join(f'{X(a):.1f},{U(b):.1f}' for a,b in zip(t[g],r[g]))+'"/>')
for d in range(-2,5): txt(X(d),490,f'{d:+d}' if d else 'mid-eclipse',a='middle')
txt(450,512,'days',a='middle')
open(H+'vanish.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 525" width="840" height="525" font-family="system-ui,sans-serif"><rect width="840" height="525" fill="#fcfcfb"/>'+''.join(o)+'</svg>\n')
