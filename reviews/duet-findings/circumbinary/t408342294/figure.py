"""python3 figure.py -> t408342294.svg: the four dips with the planets' model, and where the bright star was moving."""
from full import *
J_=json.load(open(H+'full.json'));p=np.array(J_['p']);p[19]=0;q,b,mb=unpack(p);m_,inn_,R_,L2_,u_=bodies(q);M=np.r_[m_,0.];s_=state(M,inn_,[(b[0],np.hypot(b[1],b[2]),np.arctan2(b[2],b[1]),np.arccos(b[3]),b[4],b[5])])
S_=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 560" font-family="sans-serif" font-size="13"><rect width="1000" height="560" fill="#fff"/>'];tx=lambda x,y,s,c='#333',a='start',w=400,z=13:S_.append(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{a}" font-weight="{w}" font-size="{z}">{s}</text>')
tx(20,26,'Four dips that neither star makes','#111',w=700,z=17);tx(20,46,'TIC 408342294, magnitude 8.3, 84 parsecs. TESS full-frame images, 10-minute steps. Light lost, parts per thousand','#666')
D_=((43,2474.74,'2021 September 17','star at right angles: 4.4 h',0),(59,2914.96,'2022 December 1','star moving along with it: 7 h',0),(70,3231.0,'2023 October 13','star moving against it: 2.6 h',0),(59,2928.253,'2022 December 14','a second, larger body',1))
Y=lambda v:165-v*76
for j,(s,c,d,note,k) in enumerate(D_):
    t,y,cc,bg,xy,_=light(s,10.);x0=20+j*245;i=(abs(t-c)<.36);o=i&(abs(t-c)>.18);z=1e3*(y[i]/np.polyval(np.polyfit(t[o]-c,y[o],1),t[i]-c)-1);X=lambda u:x0+112+(u-c)*290;col='#2a78d6' if not k else '#c2410c'
    tx(x0,78,d,'#111',w=700);tx(x0,96,note,'#666')
    for a,v in zip(t[i],z): S_.append(f'<circle cx="{X(a):.1f}" cy="{Y(v):.1f}" r="2" fill="{col}" fill-opacity=".55"/>')
    T_=np.arange(c-.35,c+.35,.004)
    if not k: f=1e3*(light_of(M,s_,T_,np.full(len(T_),1/144.),np.r_[R_,b[6]*R_[0]],L2_,u_)-1);f=np.where(f<-6,np.nan,f)
    else:
        z0,O,n,sg,(tt_,yy_,xs,B)=one(59,c,1);g=O[O[:,0].argmin()];v1=star1(T_);f=-1e3*lost(np.hypot((-g[2]*(T_-g[1])-(v1-np.interp(g[1],T_,v1)))/R[0],g[3]),g[4])/(1+L2)
    S_.append('<path fill="none" stroke="#111" stroke-width="1.6" d="M'+' L'.join(f'{X(a):.1f} {Y(v):.1f}' for a,v in zip(T_,f) if v==v)+'"/>')
    for h in(-6,0,6): tx(X(c+h/24),500,f'{h:+d} h' if h else '0','#888','middle')
for v in(0,-1,-2,-3,-4): tx(990,Y(v)+4,f'{v}'.replace('-','−'),'#888','end')
tx(20,535,'Black: one planet of 6.5 Earth radii on a 64.5-day orbit round both stars, under gravity (first three); a dark disc of 7.6 Earth radii (last).','#666')
tx(20,552,'HD 29037. Both planets were shown first, as candidates, by J. A. Orosz in a talk of January 2025; this is an independent recovery.','#666')
S_.append('</svg>');open(H+'t408342294.svg','w').write('\n'.join(S_))
