"""both-giants.svg from model.csv (fit.py): the two kinds of eclipse of Gaia DR4 3152548429541899264."""
import os,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';D=np.genfromtxt(H+'model.csv',delimiter=',',names=True);P,T=84.2378,2207.7284
INK,MUT,GRID,BLUE,LINE='#0b0b0b','#52514e','#e1e0d9','#2a78d6','#0b0b0b';o=[]
def txt(x,y,s,c=MUT,a='start',z=13,w=400): o.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{z}" font-weight="{w}" text-anchor="{a}">{s}</text>')
txt(20,30,'Two red giants take turns hiding each other for over a week',INK,z=18,w=600);txt(20,50,'Gaia DR4 3152548429541899264, magnitude 11.7, every 84.24 days. Dots: TESS, 2019, 2020 and 2024. Line: two discs on one orbit.')
Y=lambda v:90+(1.01-v)/.30*330
for v in(1,.9,.8): o.append(f'<line x1="70" x2="870" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}"/>');txt(62,Y(v)+4,f'{v*100:.0f}%',a='end')
for j,(x0,s,c0,n) in enumerate(((70,(33,),0,'The smaller goes behind'),(490,(7,87),.5,'The smaller crosses in front'))):
    X=lambda d:x0+(d+6)/12*380
    for q in s:
        k=D['sector']==q;t,y,m=D['btjd'][k],D['light'][k],D['model'][k];x=(t-T-c0*P)/P;x=(x-np.round(x))*P;v=t-t.mean();B=np.stack([v**i for i in range(2 if q==7 else 3)],1)*m[:,None];b=B@np.linalg.lstsq(B,y,rcond=None)[0]/m;i=abs(x)<6
        o+=[f'<circle cx="{X(a):.1f}" cy="{Y(z):.1f}" r="2.4" fill="{BLUE}"/>' for a,z in zip(x[i],(y/b)[i])]
        for z in np.split(np.flatnonzero(i),np.flatnonzero(np.diff(t[i])>.2)+1): o.append(f'<polyline fill="none" stroke="{LINE}" stroke-width="1.2" points="'+' '.join(f'{X(a):.1f},{Y(c):.1f}' for a,c in zip(x[z],m[z]))+'"/>')
    txt(x0+190,82,n,INK,'middle',w=600)
    for d in(-4,-2,0,2,4): txt(X(d),440,f'{d:+d}' if d else 'middle',a='middle')
txt(470,462,'days',a='middle')
open(H+'both-giants.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 890 475" width="890" height="475" font-family="system-ui,sans-serif"><rect width="890" height="475" fill="#fcfcfb"/>'+''.join(o)+'</svg>\n')
