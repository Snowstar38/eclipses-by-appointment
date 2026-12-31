"""t178010808.svg: the crossing with its model, and the pair's clock over the wide orbit.   python3 figure.py"""
import json,numpy as np,together as g,weigh as W
x=np.array(json.load(open(g.H+'fits.json')))[:1];m=(1-g.blocked(x)/g.m_)[0];w=g.w1(x);o=[];q=lambda s:o.append(s);A=lambda x0,x1,a,b:(lambda v:x0+(v-a)/(b-a)*(x1-x0))
q('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 380" font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#222"><rect width="900" height="380" fill="#fff"/>')
X,Y=A(60,430,-.95,.95),A(330,50,.80,1.02);q('<text x="60" y="28" font-size="15">The pair crosses the third star, 2019 January</text>')
for v in(.8,.85,.9,.95,1.): q(f'<line x1="60" x2="430" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e4e4e4"/><text x="54" y="{Y(v)+4:.1f}" text-anchor="end">{v:.2f}</text>')
for v in(-.5,0,.5): q(f'<text x="{X(v):.0f}" y="350" text-anchor="middle">{v:+.1f}</text>')
q('<text x="245" y="370" text-anchor="middle">days from BTJD 1512.69 (pair\'s own eclipses divided out)</text><polyline fill="none" stroke="#c4472b" stroke-width="2" points="'+' '.join(f'{X(a-1512.69):.1f},{Y(b):.1f}' for a,b in zip(g.x_,m))+'"/>')
for a,b in zip(g.x_,g.r_): q(f'<circle cx="{X(a-1512.69):.1f}" cy="{Y(b):.1f}" r="2.3" fill="#1f4e79"/>')
P=x[0,0];d=W.T['shift_d']*86400;L=x[0,5]+x[0,6]*(W.T['btjd']-W.TR)/1e3;ph=((W.T['btjd']-x[0,3])/P+.3)%1-.3;X,Y=A(520,880,-.3,.7),A(330,50,-230,190);q('<text x="520" y="28" font-size="15">The pair\'s eclipses run early and late (s)</text>')
for v in(-200,-100,0,100): q(f'<line x1="520" x2="880" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e4e4e4"/><text x="514" y="{Y(v)+4:.1f}" text-anchor="end">{v}</text>')
for v in(-.25,0,.25,.5): q(f'<text x="{X(v):.0f}" y="350" text-anchor="middle">{v:g}</text>')
u=np.linspace(-.3,.7,300);c=W.clock(w,x[0,3]+u*P)[0]-(x[0,5]+x[0,6]*(x[0,3]+u*P-W.TR)/1e3);q('<text x="700" y="370" text-anchor="middle">turns of the 69-day orbit from the crossing</text><polyline fill="none" stroke="#c4472b" stroke-width="2" points="'+' '.join(f'{X(a):.1f},{Y(b):.1f}' for a,b in zip(u,c))+'"/>')
for s,k in((7,'#1f4e79'),(34,'#3a8a5a'),(111,'#8a5aa8')):
    for a,b,e in zip(ph[W.T['sector']==s],(d-L)[W.T['sector']==s],W.T['err_d'][W.T['sector']==s]*86400): q(f'<line x1="{X(a):.1f}" x2="{X(a):.1f}" y1="{Y(b-e):.1f}" y2="{Y(b+e):.1f}" stroke="{k}"/><circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="2.6" fill="{k}"/>')
    q(f'<text x="{ {7:530,34:600,111:680}[s] }" y="62" fill="{k}">sector {s}</text>')
q('</svg>');open(g.H+'t178010808.svg','w').write('\n'.join(o))
