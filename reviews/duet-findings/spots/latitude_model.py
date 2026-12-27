"""How much deeper an eclipse should be when its star is brighter or fainter by a spot wave, for spots kept to belts of latitude.  D = light lost over the star's light at the time.  If the companion's path is clean, the
same light is lost from a dimmer star and D grows as the star fades (d ln D / d ln F = -1); if the spots lie in its path, D shrinks with them (positive).  Same stars, turning and companions as model.py.
Prints d ln D / d ln F by belt, companion size k and impact parameter b.   Run from the repository root:  python3 reviews/duet-findings/spots/latitude_model.py > reviews/duet-findings/spots/latitude-model-output.txt   (30 s)"""
from model import *
def turning(n,lo,hi,seed=5,m=8):
    rng=np.random.default_rng(seed);O=[]
    for i in range(n):
        q=rng.integers(1,7);la=np.arcsin(rng.uniform(np.sin(np.radians(lo)),np.sin(np.radians(hi)),q))*rng.choice([-1,1],q);l=rng.uniform(0,2*np.pi,q);ra=np.radians(rng.uniform(5,20,q)/2);co=rng.uniform(.2,.8,q);p=rng.uniform(0,2*np.pi)
        for j in range(m):
            Z=np.ones(len(x),'f4')
            for a,g_,r,c in zip(la,l+p+2*np.pi*j/m,ra,co): Z=np.where(np.cos(a)*np.sin(g_)*x+np.sin(a)*y+np.cos(a)*np.cos(g_)*mu>np.cos(r),1-c,Z)
            O.append(Z*L0)
    return np.array(O).reshape(n,m,-1)
KB=[(k,b) for k in(.15,.3,.5) for b in(.1,.3,.5,.7)];BELT=((0,60),(0,15),(15,30),(30,45),(45,60),(60,85))
def table_():
    R={}
    for lo,hi in BELT:
        B=turning(110,lo,hi);F=B.sum(2)
        for k,b in KB:
            U=np.sqrt(max((1+k)**2-b*b,0));M=np.mean([(x-v*U)**2+(y-b)**2<k*k for v in np.linspace(-.5,.5,15)],0).astype('f4');D=np.log((B@M)/F);f=np.log(F);D=D-D.mean(1)[:,None];f=f-f.mean(1)[:,None];R[(lo,hi),(k,b)]=(D*f).sum()/(f*f).sum()
    return R
if __name__=='__main__':
    R=table_();print('belt (deg)  '+'  '.join('k%.2f b%.1f'%kb for kb in KB))
    for l in BELT: print('%3d-%-3d     '%l+'  '.join('%9.2f'%R[l,kb] for kb in KB))
