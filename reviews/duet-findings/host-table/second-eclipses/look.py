"""Both eclipses of every row folded, one small picture each, to judge by eye.   python3 look.py out.png [first last]; with "kept" in place of the numbers, the rows of second-eclipses.csv"""
from find import *;from PIL import Image,ImageDraw
def folded(a):
    r,P,ph=a;b=q.loc[r];E=pd.read_csv(C+'timed.csv');E=E[E.row==r];S=series(r);O=[]
    for k in(1,2):
        for z in E[(E.kind==k)&(E.e<.03)].sort_values('ppt').itertuples():
            t,y,ok=S[z.s];i=ok&(abs(t-z.t)<1.3);j=i&(abs(t-z.t)>.7*z.h/24+.05)
            if j.sum()<15: continue
            c=np.polyfit(t[j]-z.t,y[j],1);O.append((k,z.s,t[i]-z.t,y[i]/np.polyval(c,t[i]-z.t)))
    return r,O
if __name__=='__main__':
    d=pd.read_csv(C+'solve.csv').sort_values('row',key=lambda v:v.str.extract(r'(\d+)')[0].astype(int));a,b=(int(x) for x in sys.argv[2:4]) if len(sys.argv)>3 else (0,99)
    if sys.argv[2:]==['kept']: d=d[d.row.isin(pd.read_csv(os.path.dirname(os.path.abspath(__file__))+'/second-eclipses.csv').row_id)]
    L=[(x.row,x.P,x.phase) for x in d.itertuples()][a:b]
    with Pool(4) as p: R=p.map(folded,L)
    W,H,n=300,120,7;im=Image.new('RGB',(W*n,(H+8)*((len(R)+n-1)//n)),'white');dr=ImageDraw.Draw(im)
    for i,(r,O) in enumerate(R):
        x0,y0=W*(i%n)+3,(H+8)*(i//n)
        for k in(1,2):
            X0=x0+(k-1)*147;dr.rectangle([X0,y0,X0+144,y0+H],outline=(190,190,190));z=[o for o in O if o[0]==k]
            if not z: continue
            f=np.concatenate([o[3] for o in z]);lo,hi=np.nanpercentile(f,[.5,99.5]);pad=.08*(hi-lo)
            for c,o in enumerate(z):
                col=[(20,20,20),(200,90,20),(20,110,200),(30,150,60),(150,40,150)][c%5]
                for u,v in zip(o[2],o[3]):
                    Y=y0+H-(v-lo+pad)/(hi-lo+2*pad)*H
                    if y0<Y<y0+H: dr.ellipse([X0+(u+1.3)/2.6*144-1,Y-1,X0+(u+1.3)/2.6*144+1,Y+1],fill=col)
            dr.text((X0+2,y0+1),f'{r} {"main" if k==1 else "second"} {1e3*(hi-lo):.0f} n{len(z)}',fill=(0,0,170))
    im.save(sys.argv[1])
