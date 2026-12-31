"""Raw light of one star of rows.py's list, sector by sector, to a picture (red: the known main eclipse's dates).   python3 look.py TIC out.png [sector ... | t1:t2 ...] (needs PIL)"""
import sys
from PIL import Image,ImageDraw
def draw(rows,out,W=1300,HH=130):
    im=Image.new('RGB',(W,HH*len(rows)+4),'white');d=ImageDraw.Draw(im)
    for k,(lab,t,y,marks) in enumerate(rows):
        a,b=t[0],t[-1];lo,hi=y.min(),y.max();hi+=.05*(hi-lo)+1e-4;lo-=.05*(hi-lo);X=lambda x:70+(W-80)*(x-a)/(b-a);Y=lambda v:k*HH+8+(HH-16)*(hi-v)/(hi-lo)
        d.rectangle([70,k*HH+6,W-8,(k+1)*HH-6],outline='#bbb')
        for m in marks:
            if a<m<b: d.line([X(m),k*HH+6,X(m),(k+1)*HH-6],fill='red')
        for u,v in zip(t,y): d.ellipse([X(u)-1.3,Y(v)-1.3,X(u)+1.3,Y(v)+1.3],fill='black')
        d.text((2,k*HH+8),lab,fill='black');d.text((2,k*HH+HH-40),'%.0f-%.0f'%(a,b),fill='black');d.text((2,k*HH+HH-24),'%.1f ppt'%(1e3*(hi-lo)),fill='blue')
    im.save(out)
if __name__=='__main__':
    from passes import *
    r='T'+sys.argv[1];S=series(r);P,T0=q.Puse[r],q['T0'][r];K=sys.argv[3:];R=[]
    for s in sorted(S):
        t,y,ok=S[s]
        if K and not any(':' in x for x in K) and str(s) not in K: continue
        t,y=t[ok],y[ok];w=[tuple(map(float,x.split(':'))) for x in K if ':' in x]
        if w: i=np.any([(t>a)&(t<b) for a,b in w],0);t,y=t[i],y[i]
        if len(t)>9: R.append(('s%d'%s,t,y,[T0+n*P for n in range(int((t[0]-T0)/P)-1,int((t[-1]-T0)/P)+2)]))
    draw(R,sys.argv[2])
