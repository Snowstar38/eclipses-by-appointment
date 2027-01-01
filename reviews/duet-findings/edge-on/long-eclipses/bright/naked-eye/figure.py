"""aboo.svg: the last twelve days of A Bootis in TESS's sector 23 (aboo.npz)."""
import os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';Z=np.load(H+'aboo.npz');t,y=Z['t'],Z['y'];k=t>1943;t,y=t[k],y[k];y=y/np.median(y[(t>1951)&(t<1953.9)])
INK,MUT,GRID,BLUE='#0b0b0b','#52514e','#e1e0d9','#2a78d6';o=[];X=lambda v:80+(v-1943)/16*740;Y=lambda v:90+(1.003-v)/.016*250
def txt(x,y,s,c=MUT,a='start',z=13,w=400): o.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{z}" font-weight="{w}" text-anchor="{a}">{s}</text>')
txt(20,30,'A Boötis starts an eclipse on the last day of TESS’s view',INK,z=18,w=600);txt(20,50,'A star of magnitude 4.8. Each dot is an hour of light. Shaded: when Gaia’s orbit puts the second star behind the giant.')
o.append(f'<rect x="{X(1954.05):.1f}" y="70" width="{X(1957.3)-X(1954.05):.1f}" height="280" fill="#eeede8"/>')
for v in(1,.995,.99): o.append(f'<line x1="80" x2="820" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>');txt(72,Y(v)+4,f'{v*100:g}%',a='end')
o+=[f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="2" fill="{BLUE}"/>' for a,b in zip(t,y)]
o.append(f'<line x1="{X(t[-1]):.1f}" x2="{X(t[-1]):.1f}" y1="70" y2="350" stroke="{MUT}" stroke-dasharray="4 4"/>');txt(X(t[-1])+8,84,'TESS’s view ends',INK)
import datetime
for d in range(1943,1960,3): txt(X(d+.0),370,(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=d+5455)).strftime('%b %-d'),a='middle')
txt(450,392,'2020',a='middle')
open(H+'aboo.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 405" width="840" height="405" font-family="system-ui,sans-serif"><rect width="840" height="405" fill="#fcfcfb"/>'+''.join(o)+'</svg>\n')
