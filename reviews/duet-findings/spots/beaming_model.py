"""h of turning_light.py: the lean that a uniform brightness gradient g across a limb-darkened star (I = 1 - g x, in stellar radii) gives an eclipse, over g U, U = sqrt((1+k)^2 - b^2) the path's half length.
Fitted as turning_light.py fits (template, shift and lean free).  Run from the repository root:  python3 reviews/duet-findings/spots/beaming_model.py > reviews/duet-findings/spots/beaming-model-output.txt   (5 s)"""
from model import *
print('  k   '+'  '.join('b %.1f'%b for b in(0,.2,.4,.6,.8,1.)))
for k in(.2,.4,.6,.8,1.,1.25,1.6):
    o=[]
    for b in(0,.2,.4,.6,.8,1.):
        U=np.sqrt((1+k)**2-b*b);u=np.linspace(-1.02,1.02,121);M=np.array([(x-v*U)**2+(y-b)**2<k*k for v in u]).astype('f4');T=M@L0/L0.sum();d=T.max();T/=d;Q=M@(L0*(1+x))/L0.sum()/d;E=np.c_[T,np.gradient(T,u),T*u];c=np.linalg.lstsq(E,Q,rcond=None)[0];o.append(c[2]/c[0]/U)
    print('%.2f  '%k+'  '.join('%5.2f'%v for v in o))
