"""weights.svg: the giants against their hidden stars, and the hidden stars' weight against their light.   python3 figure.py (needs weights.csv)"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';d=pd.read_csv(H+'weights.csv',dtype={'gaia_dr4':str});d=d[d.status.str.startswith('weighed')&(d.ratio_err<.16)];two=d.status.str.contains('too dim');known='2966142798743567616'
INK,SUB,GRID,BL,OR='#191919','#666666','#e4e4e4','#257de0','#f47230';W,HT=1120,520;o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {HT}" font-family="system-ui,Segoe UI,Helvetica,Arial,sans-serif" font-size="13"><rect width="{W}" height="{HT}" fill="#ffffff"/>']
T=lambda x,y,s,a='start',c=INK,z=13,w=400:o.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" fill="{c}" font-size="{z}" font-weight="{w}">{s}</text>')
L=lambda x1,y1,x2,y2,c,w=1,ds='':o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" {ds}/>')
def panel(x0,xr,yr,xt,yt,xl,yl,title):
    X=lambda v:x0+(v-xr[0])/(xr[1]-xr[0])*430;Y=lambda v:460-(v-yr[0])/(yr[1]-yr[0])*370
    for v in xt: L(X(v),90,X(v),460,GRID);T(X(v),479,f'{v:g}','middle',SUB,12)
    for v in yt: L(x0,Y(v),x0+430,Y(v),GRID);T(x0-8,Y(v)+4,f'{v:g}','end',SUB,12)
    T(x0+215,503,xl,'middle',SUB);T(x0,80,yl,'start',SUB);T(x0,30,title,'start',INK,16,600);return X,Y
def pts(X,Y,x,ex,y,ey,c):
    for a,b,p,q,k in zip(x,ex,y,ey,c):
        L(X(a-b),Y(p),X(a+b),Y(p),k,1,'opacity="0.45"');L(X(a),Y(p-q),X(a),Y(p+q),k,1,'opacity="0.45"')
    for a,p,k in zip(x,y,c): o.append(f'<circle cx="{X(a):.1f}" cy="{Y(p):.1f}" r="5" fill="{k}" stroke="#ffffff" stroke-width="1.5"/>')
col=np.where(two,OR,BL)
X,Y=panel(70,(1,3.6),(1,3.6),[1,1.5,2,2.5,3,3.5],[1,1.5,2,2.5,3,3.5],'hidden star, in suns','giant, in suns','The giant is the heavier of the two')
o.append('<clipPath id="a"><rect x="70" y="90" width="430" height="370"/></clipPath><g clip-path="url(#a)">');L(X(1),Y(1),X(3.6),Y(3.6),SUB,1.5);pts(X,Y,d.hidden,d.hidden_err,d.giant,d.giant_err,col);o.append('</g>');T(X(3.24),Y(3.34),'equal weights','end',SUB,12);T(X(2.42),Y(1.2),'a pair, known to eclipse','start',INK,12);T(X(3.03)+6,Y(2.244)-8,'G 9.0: two stars','start',INK,12)
X,Y=panel(630,(1,3.6),(4,0),[1,1.5,2,2.5,3,3.5],[0,1,2,3,4],'hidden star, in suns','its light, as absolute magnitude (bright at the top)','What gives too little light is two stars')
L0=lambda m:(.39704170*m**5.5+8.527626*m**11)/(.00025546+m**3+5.432889*m**5+5.563579*m**7+.7886606*m**8+.00586685*m**9.5);m=np.linspace(1,3.6,90);z=4.72-2.5*np.log10(L0(m))
o.append('<clipPath id="b"><rect x="630" y="90" width="430" height="370"/></clipPath><g clip-path="url(#b)">');o.append('<polygon fill="#257de0" opacity="0.13" points="'+' '.join(f'{X(a):.1f},{Y(b):.1f}' for a,b in list(zip(m,z))+list(zip(m[::-1],z[::-1]-1.1)))+'"/>')
pts(X,Y,d.hidden,d.hidden_err,d.M_G_hidden,np.hypot(.25,1.086*d.light_share_err/d.light_share),col);o.append('</g>');T(X(1.12),Y(3.72),'one star, young to old','start',SUB,12);T(X(2.27)+10,Y(2.61)+20,'the known pair','start',INK,12);T(X(3.03)+6,Y(1.456)-8,'G 9.0: two stars','start',INK,12)
o.append('<circle cx="76" cy="52" r="5" fill="#257de0"/>');T(86,56.5,'one hidden star','start',SUB,12);o.append('<circle cx="196" cy="52" r="5" fill="#f47230"/>');T(206,56.5,'two hidden stars','start',SUB,12);o.append('</svg>');open(H+'weights.svg','w').write('\n'.join(o));print(len(d))
