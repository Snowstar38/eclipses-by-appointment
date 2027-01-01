"""slow-pairs.svg: eclipses that leave a steady clock, each in TESS's light, laid on the line that the tabled period gives.   python3 figure.py (needs the light in ~/.cache/slow)"""
import numpy as np,pandas as pd,tilt as T,eclipses as E
e=pd.read_csv(T.H+'eclipses.csv');o=[];q=o.append;W,Hh=960,980;q(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" font-family="Helvetica,Arial,sans-serif" font-size="12.5" fill="#222"><rect width="{W}" height="{Hh}" fill="#fff"/>')
C=['#1f4e79','#3a8a5a','#c4472b','#8a5aa8','#b8860b','#444']
S=[('R4994',(0,1),.95,'R4994: an orbit of 322 days, tipped over'),('R983',(0,1),.75,'R983: 29 days'),('R974',(0,1),.42,'R974: 22 days'),('R4992',(0,1),.75,'R4992: 310 days')]
for a,(r,ks,h,title) in enumerate(S):
    x=e[(e.row==r)&(e.chi2<8)&(e.depth_ppt>6*e.depth_err)&(e.mid_err<.06)];L=T.light(r);P=x[x.kind==0];n=P.lap.values.astype(float);c=np.polyfit(n,P.mid.values,1)
    for b,k in enumerate(ks):
        g=x[x.kind==k].sort_values('mid');X0,Y0=60+460*b,60+235*a;X=lambda u:X0+200+u/h*200;ph=np.median(g.mid.values-np.polyval(c,g.lap.values));dp=max(g.depth_ppt)/1e3*1.12;Y=lambda v:Y0+8+(1-v)/dp*150
        if b==0: q(f'<text x="{X0}" y="{Y0-22}" font-size="15">{title}</text>')
        q(f'<text x="{X0}" y="{Y0-5}" fill="#555">{"main" if k==0 else "second"} eclipse</text><line x1="{X0}" x2="{X0+400}" y1="{Y0+172}" y2="{Y0+172}" stroke="#888"/>')
        for v in (-12,-6,0,6,12):
            if abs(v/24)<h: q(f'<text x="{X(v/24):.0f}" y="{Y0+187}" text-anchor="middle" fill="#555">{v:+d} h</text><line x1="{X(v/24):.1f}" x2="{X(v/24):.1f}" y1="{Y0}" y2="{Y0+172}" stroke="#eee"/>')
        for i,(_,z) in enumerate(g.iterrows()):
            w=L[(L.sector==z.sector)&(L.kind==k)&(L.lap==z.lap)]
            if not len(w): continue
            t=w.btjd.values;y=w.light.values;u=t-np.polyval(c,z.lap)-ph;f=abs(t-z.mid)>.9*z.width_h/24;y=y/np.polyval(np.polyfit(t[f]-z.mid,y[f],1),t-z.mid);m=abs(u)<h;col=C[i%6];q(f'<polyline fill="none" stroke="{col}" stroke-width="1.6" points="'+' '.join(f'{X(p):.1f},{Y(v):.1f}' for p,v in zip(u[m],y[m]))+'"/>');yr=2014.9356+z.mid/365.25;q(f'<text x="{X0+118+42*i}" y="{Y0-5}" fill="{col}">{yr:.1f}</text>')
q('</svg>');open(T.H+'slow-pairs.svg','w').write('\n'.join(o))
