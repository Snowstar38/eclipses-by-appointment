"""Every sector's light with the pair's own eclipses cut -> survey.png.   python3 survey.py"""
from lcs import *;from look import draw
R=[]
for s in S:
    t,y,c,bg,xy,_=light(s,30.);ok,z=flat(t,y/np.median(y));ok&=bg<np.median(bg)+8*1.48*np.median(abs(bg-np.median(bg)))+.01*np.median(y);ok&=abs(z-1)<.006;print(s,len(t),'noise ppt %.2f'%(1e3*1.48*np.median(abs(np.diff(z[ok])))/2**.5),xy);R.append(('s%d'%s,t[ok],z[ok],[]))
draw(R,sys.argv[1] if len(sys.argv)>1 else os.path.expanduser('~/survey.png'),1500,150)
