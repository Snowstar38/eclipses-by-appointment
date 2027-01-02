"""steps.svg: the two stars going behind the giant one after the other.   python3 figure.py"""
import numpy as np
d=np.genfromtxt('model.csv',delimiter=',',names=True);W,H,L,T=760,360,62,46;x0,x1,y0,y1=1612.3,1622.5,.955,1.004
X=lambda t:L+(t-x0)/(x1-x0)*(W-L-16);Y=lambda v:T+(y1-v)/(y1-y0)*(H-T-44);o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12"><rect width="{W}" height="{H}" fill="#fff"/><text x="{L}" y="20" font-size="15" fill="#1a1a1a">A red giant hides its two partners, one and then the other</text><text x="{L}" y="37" fill="#555">TIC 307257111, TESS sector 11, May 2019; line: three discs on two orbits</text>']
for v in(.96,.97,.98,.99,1.): o.append(f'<line x1="{L}" x2="{W-16}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e3e3"/><text x="{L-8}" y="{Y(v)+4:.1f}" text-anchor="end" fill="#555">{100*v:.0f}%</text>')
for v in range(1613,1623): o.append(f'<text x="{X(v):.1f}" y="{H-24}" text-anchor="middle" fill="#555">{v}</text>')
o.append(f'<text x="{(W+L)/2}" y="{H-7}" text-anchor="middle" fill="#555">day (BTJD)</text>')
o+= [f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="1.5" fill="#2a6fb0"/>' for a,b in zip(d['btjd'],d['light']) if a>x0]
p=[(X(a),Y(b)) for a,b in zip(d['btjd'],d['model']) if a>x0];o.append('<polyline fill="none" stroke="#c4501b" stroke-width="1.3" points="'+' '.join('%.1f,%.1f'%q for q in p)+'"/>')
for t,v,s in((1614.62,.9835,'one hidden'),(1617.0,.9625,'both hidden'),(1619.6,.9835,'one back')): o.append(f'<text x="{X(t):.1f}" y="{Y(v):.1f}" text-anchor="middle" fill="#1a1a1a">{s}</text>')
open('steps.svg','w').write('\n'.join(o)+'</svg>\n')
