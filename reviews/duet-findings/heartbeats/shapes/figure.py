"""shapes.svg: the stars of passed.csv, light between eclipses (dots) and the tide's shape (line)"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';p=pd.read_csv(H+'passed.csv').sort_values('e');F=pd.read_csv(H+'folds.csv.gz')
W,Q,nc=250,150,4;nr=-(-len(p)//nc);o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*nc+20} {Q*nr+60}" font-family="Helvetica,Arial,sans-serif"><rect width="100%" height="100%" fill="#fcfcfb"/><text x="14" y="24" font-size="17" fill="#0b0b0b">Light between eclipses of {len(p)} stars, folded on the orbit, in order of the stretch it asks for</text><text x="14" y="42" font-size="12" fill="#52514e">Dots: TESS. Line: tide on a stretched orbit. Main eclipse at the middle, cut out. Height of each panel in ppt.</text>']
for i,r in enumerate(p.itertuples()):
    a=F[F.row==r.row].sort_values('x');x0,y0=14+W*(i%nc),56+Q*(i//nc);w,h=W-24,Q-42;lo,hi=a.fit.min(),a.fit.max();lo=max(lo,np.percentile(a.y,3));m=.18*(hi-lo);lo-=m;hi+=m
    X=lambda v:x0+w*(v+.5);Y=lambda v:y0+18+h*(1-(np.clip(v,lo,hi)-lo)/(hi-lo));g=f' (Gaia {r.gaia_e:.2f})' if r.gaia_e==r.gaia_e else ''
    o.append(f'<rect x="{x0}" y="{y0+18}" width="{w}" height="{h}" fill="none" stroke="#e1e0d9"/><text x="{x0}" y="{y0+12}" font-size="12" fill="#0b0b0b">{r.row}  {r.P:.2f} d, e {r.e:.2f}{g}</text><text x="{x0+w}" y="{y0+12}" font-size="11" text-anchor="end" fill="#52514e">{hi-lo:.0f} ppt</text>')
    o+= [f'<circle cx="{X(u):.1f}" cy="{Y(v):.1f}" r="1.5" fill="#2a78d6"/>' for u,v in zip(a.x,a.y) if lo<v<hi]
    for s in(a[a.x<0],a[a.x>0]): o.append('<polyline fill="none" stroke="#eb6834" stroke-width="1.6" points="'+' '.join(f'{X(u):.1f},{Y(v):.1f}' for u,v in zip(s.x,s.fit))+'"/>')
open(H+'shapes.svg','w').write('\n'.join(o)+'\n</svg>\n')
