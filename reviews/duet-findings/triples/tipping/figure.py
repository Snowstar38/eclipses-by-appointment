"""tipping.svg: depth of both eclipses by year, seen and by the best reading.   python3 figure.py"""
import json,numpy as np,stars as A
ALL=json.load(open(A.HERE+'solutions.json'));N={127662305:'R5695 (TIC 127662305), gone by about 2032',34040424:'TIC 34040424, gone by 2031',219205407:'TOI-946, gone about 2037',336750115:'TIC 336750115, began 2021',120602501:'TOI-1366, began about 2012',317868165:'TIC 317868165, ending now',304275486:'TIC 304275486, growing',260200526:'TIC 260200526, two eclipses trade depth'}
W,Hh=1000,250;o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh*len(N)+40}" font-family="Helvetica,Arial,sans-serif" font-size="15" fill="#2b2b2b"><rect width="100%" height="100%" fill="#fff"/>'];X=lambda y:70+(y-2017)/23*(W-100)
for j,(t,nm) in enumerate(N.items()):
    s=A.s=A.S(t);x=np.array(ALL[str(t)][0][1]);PA=A.path(x,2012,2045);m=s.model(x)[0];top=1.12*max(1e3*d[(A.Y(a)>2017)&(A.Y(a)<2040)].max() for a,d in PA);y0=Hh*j+45;Z=lambda v:y0+170*(1-v/top);o.append(f'<text x="70" y="{y0-12}" font-weight="bold">{nm}</text>')
    for v in range(2018,2041,2): o.append(f'<line x1="{X(v):.0f}" x2="{X(v):.0f}" y1="{y0}" y2="{y0+170}" stroke="#eee"/><text x="{X(v):.0f}" y="{y0+188}" text-anchor="middle" font-size="12" fill="#777">{v}</text>')
    st=min([1,2,5,10,20,50],key=lambda q:abs(top/q-3.5))
    for v in np.arange(0,top,st): o.append(f'<line x1="70" x2="{W-30}" y1="{Z(v):.1f}" y2="{Z(v):.1f}" stroke="#ddd"/><text x="62" y="{Z(v)+4:.1f}" text-anchor="end" font-size="12" fill="#777">{v/10:g}%</text>')
    for i,c in ((0,'#2a78d6'),(1,'#eb6834')):
        a,d=PA[i];k=(A.Y(a)>2017)&(A.Y(a)<2040);o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" points="'+' '.join(f'{X(u):.1f},{Z(1e3*v):.1f}' for u,v in zip(A.Y(a[k]),d[k]))+'"/>')
        for w in range(s.nw):
            q,Q=s.X[w]
            if int(s.k[q[0]])!=i: continue
            mm=1-m[q]
            if mm.max()<5e-4: 
                if t in(336750115,317868165): o.append(f'<circle cx="{X(A.Y(s.t[q].mean())):.1f}" cy="{Z(0):.1f}" r="4.5" fill="#fff" stroke="{c}" stroke-width="2"/>')
                continue
            pr=lambda v:v-Q@(Q.T@v);u,v=pr((1-s.y[q])/s.e[q]),pr(mm/s.e[q]);o.append(f'<circle cx="{X(A.Y(s.t[q].mean())):.1f}" cy="{Z(1e3*mm.max()*(u@v)/(v@v)):.1f}" r="4.5" fill="{c}" stroke="#fff"/>')
o.append(f'<text x="70" y="{Hh*len(N)+28}" font-size="13" fill="#555">Points: eclipses in TESS (open: none seen). Lines: three stars under gravity. Blue: the star Gaia follows is hidden; orange: its partner is.</text></svg>');open(A.HERE+'tipping.svg','w').write('\n'.join(o))
