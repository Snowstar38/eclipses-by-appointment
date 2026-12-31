"""python3 figure.py -> r611.svg: 72 days of R611's light in sectors 109-111, and the lone dip beside a main and a second eclipse."""
from times import L,P,T0,H;import numpy as np
S=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 520" font-family="sans-serif" font-size="13"><rect width="980" height="520" fill="#fff"/>'];tx=lambda x,y,s,c='#333',a='start',w=400:S.append(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{a}" font-weight="{w}">{s}</text>')
def level(t,y,c,h=.55,g=.17):
    i=abs(t-c)<h;o=i&(abs(t-c)>g);return t[i],100*(y[i]-np.polyval(np.polyfit(t[o]-c,y[o],1),t[i]-c))
tx(20,24,"One dip that is neither eclipse",'#111',w=700);tx(20,42,"R611, TESS sectors 109–111, 4 October to 15 December 2026. Light lost, %",'#666')
f=lambda t,ph:abs(((t-T0)/P-ph+.5)%1-.5)*P
for s in(109,110,111):
    t,y,ex=L[s];b=np.floor(t*24);u=np.unique(b);T=np.array([t[b==k].mean() for k in u]);Y=np.array([np.median(y[b==k]) for k in u]);m=(f(T,0)<.2)|(f(T,.3682)<.15)|(abs(T-4388.675)<.2);M=np.array([np.median(Y[(abs(T-x)<.9)&~m]) if ((abs(T-x)<.9)&~m).sum()>5 else np.nan for x in T]);z=100*(Y/M-1)
    for a,v in zip(T,z):
        if v==v and v>-1.9 and v<.8: S.append(f'<circle cx="{20+(a-4318)*13:.1f}" cy="{95-v*70:.1f}" r="1.6" fill="{"#c2410c" if abs(a-4388.675)<.13 else "#2a78d6"}"/>')
for n in range(105,111):
    x=20+(T0+n*P-4318)*13
    if 20<x<960: tx(x,238,'main','#888','middle')
    x=20+(T0+(n+.3682)*P-4318)*13
    if 20<x<960: tx(x,238,'second','#888','middle')
tx(20+(4388.675-4318)*13,200,'?','#c2410c','middle',700)
for j,(nm,c,sc,col) in enumerate((('main eclipse (15.7% deep)',T0+110*P,11,'#2a78d6'),('second eclipse',T0+110.3682*P,110,'#2a78d6'),('the lone dip, 1.1%, 5 hours',4388.675,110,'#c2410c'))):
    x0=20+j*325;t,y,ex=L[111];t,z=level(t,y,c);tx(x0,285,nm,'#111',w=700)
    for a,v in zip(t,z): S.append(f'<circle cx="{x0+145+(a-c)*260:.1f}" cy="{330-v*sc:.1f}" r="1.8" fill="{col}" fill-opacity=".65"/>')
    for h in(-12,-6,0,6,12): tx(x0+145+h/24*260,512,f'{h:+d} h' if h else '0','#888','middle')
S.append('</svg>');open(H+'r611.svg','w').write('\n'.join(S))
