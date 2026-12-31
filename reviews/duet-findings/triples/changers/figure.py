"""Main-eclipse depths by sector against the best three-star reading -> changers.svg, changers.png.  python3 figure.py ROW ..."""
import os,sys,json,numpy as np,fit3 as F
from multiprocessing import Pool
SOLS=json.load(open(F.H+'solutions.json'))
W_,H_,NC=250,150,5
def panel(row):
    c,f,x=SOLS[row][0];x=np.array(x);s=F.S(row,f);m,R,L,o=s.allpass(x,F.T_(2016.5),F.T_(2036));d=100*s.dep(R,L,o);y=F.Y(o[:,0]);P=[]
    for w,col in((o[:,2]<0,'#2a78d6'),(o[:,2]>=0,'#eb6834')):
        a,b=y[w],d[w]
        if len(a)>240: k=len(a)//240+1;a,b=a[::k],b[::k]
        P.append((a,b,col))
    ob=s.ob;return row,s.P,x[12],P,F.Y(ob[:,0]),100*ob[:,2],ob[:,4],ob[:,2]>3*ob[:,3]
def svg(Q):
    nr=(len(Q)+NC-1)//NC;w,h=NC*W_+20,nr*H_+54;S=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Helvetica,Arial,sans-serif"><rect width="{w}" height="{h}" fill="#fcfcfb"/>','<circle cx="22" cy="20" r="4" fill="#2a78d6"/><text x="32" y="24" font-size="12" fill="#0b0b0b">main eclipse, TESS (line: three stars under gravity)</text><circle cx="342" cy="20" r="4" fill="#eb6834"/><text x="352" y="24" font-size="12" fill="#0b0b0b">second eclipse</text><text x="470" y="24" font-size="12" fill="#52514e">light lost, % of the star\'s; hollow: none seen at the expected phase; shaded: still to come</text>']
    for i,(row,P1,P3,P,t,dp,k,seen) in enumerate(Q):
        X0,Y0=10+(i%NC)*W_+30,40+(i//NC)*H_+18;pw,ph=W_-44,H_-46;top=1.12*max(dp.max(),max(np.max(b[(a>2018.5)&(a<2030)],initial=0) for a,b,_ in P));fx=lambda v:X0+(v-2017)/18*pw;fy=lambda v:Y0+ph-np.clip(v/top,0,1.04)*ph
        S.append(f'<rect x="{fx(2027):.1f}" y="{Y0}" width="{fx(2035)-fx(2027):.1f}" height="{ph}" fill="#f0efec"/><text x="{X0}" y="{Y0-5}" font-size="11.5" fill="#0b0b0b">{row}: {P1:.2f} d in {P3:.0f} d</text>')
        st=next(v for v in(.2,.5,1,2,5,10,20,50) if top/v<4.2)
        for g in np.arange(0,top,st): S.append(f'<path d="M{X0} {fy(g):.1f}H{X0+pw}" stroke="#e1e0d9" stroke-width=".6"/><text x="{X0-4}" y="{fy(g)+3:.1f}" font-size="9" text-anchor="end" fill="#52514e">{g:g}</text>')
        for yr in(2020,2025,2030): S.append(f'<text x="{fx(yr):.1f}" y="{Y0+ph+12}" font-size="9" text-anchor="middle" fill="#52514e">{yr}</text>')
        for a,b,c in P:
            j=(a>=2017)&(a<=2035)
            if j.any(): S.append(f'<path fill="none" stroke="{c}" stroke-width="1.5" d="M'+' L'.join(f'{fx(u):.1f} {fy(v):.1f}' for u,v in zip(a[j],b[j]))+'"/>')
        for u,v,q,b in zip(t,dp,k,seen):
            c="#2a78d6" if q==0 else "#eb6834";S.append(f'<circle cx="{fx(u):.1f}" cy="{fy(v):.1f}" r="2.9" fill="{c if b else "#fcfcfb"}" stroke="{"#fcfcfb" if b else c}" stroke-width="{.7 if b else 1.2}"/>')
    return '\n'.join(S+['</svg>'])
if __name__=='__main__':
    with Pool(4) as p: Q=p.map(panel,sys.argv[1:],chunksize=1)
    open(F.H+'changers.svg','w').write(svg(Q))
    # the same drawing as a PNG, with Pillow
    import re,xml.etree.ElementTree as E;from PIL import Image,ImageDraw,ImageFont;z=2;r=E.parse(F.H+'changers.svg').getroot();w,h=map(int,r.get('viewBox').split()[2:]);I=Image.new('RGB',(w*z,h*z),'#fcfcfb');d=ImageDraw.Draw(I);fp=next((p for p in('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if os.path.exists(p)),None);v=lambda e,k,o=0:float(e.get(k,o))*z
    for e in r:
        t=e.tag.split('}')[1]
        if t=='rect': d.rectangle([v(e,'x'),v(e,'y'),v(e,'x')+v(e,'width'),v(e,'y')+v(e,'height')],fill=e.get('fill'))
        elif t=='circle': q=v(e,'r');d.ellipse([v(e,'cx')-q,v(e,'cy')-q,v(e,'cx')+q,v(e,'cy')+q],fill=e.get('fill'),outline=e.get('stroke'))
        elif t=='text': d.text((v(e,'x'),v(e,'y')),e.text,fill=e.get('fill'),font=ImageFont.truetype(fp,int(v(e,'font-size'))),anchor={'end':'rs','middle':'ms'}.get(e.get('text-anchor'),'ls'))
        elif t=='path':
            p=e.get('d');m=re.match(r'M([\d.]+) ([\d.]+)H([\d.]+)$',p);c=[(float(m[1])*z,float(m[2])*z),(float(m[3])*z,float(m[2])*z)] if m else [tuple(float(u)*z for u in s.split()) for s in p[1:].split(' L')]
            d.line(c,fill=e.get('stroke'),width=max(1,round(v(e,'stroke-width'))),joint='curve')
    I.save(F.H+'changers.png')
