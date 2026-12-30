"""R2958: three stars of one age.  masses/blended-lines/fit.py's two-star fit of both eclipses, Gaia's brightness, colour and parallax, with the third light made a real star on the same tracks: free, and held near the mass that the clock gives.
python3 stars.py -> stars-output.txt (1 min, network)"""
import os,sys,re,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';M=H+'../../masses/blended-lines/';L=[]
from scipy.optimize import least_squares
ns={'__file__':M+'fit.py','__name__':'fit'};sys.argv=['fit.py'];exec(open(M+'fit.py').read(),ns);IF=ns['IF'];IF.setup();r='R2958';z=ns['q'].loc[r];pred=ns['predict'];d=ns['prepare'](r);MG=z.G+5*np.log10((z.parallax+.03)/100);lo,hi=ns['lo'].copy(),ns['hi'].copy()
pl=lambda T:1/np.expm1(1.4387769e-2/IF.LAM/T)
def third(p,m3):
    R,B,T=zip(*[IF.star(x,p[2],np.log10(.014)+p[3]) for x in(p[0],p[1],m3)]);l=[a*a*pl(t) for a,t in zip(R,T)];g=[10**(-.4*(4.74-2.5*np.log10(a)-IF.bc(t))) for a,t in zip(B,T)];return l[2]/sum(l),g[2]/sum(g),T[2],R[2]
def three(q,full=True):
    p=q.copy();p[8],g,_,_=third(q,q[8]);O=pred(p,d,full);o=O[0] if full else O;o['MG']+=2.5*np.log10(1-g);o['s'],o['g']=p[8],g;return O
def res(q,m3):
    try:
        O,Y=three(q);AG=.08*np.exp(q[7]);v=[(d['F'][w][1]-Y[w])/d['F'][w][2] for w in(0,1)];e=[(O['MG']-MG+AG)/.06,(O['T']-IF.Tcol(z.bp_rp-AG/1.9,min(q[3],0)*1.2))/130.,q[7]/.8,q[3]/.25,q[9]/.03,q[10]/.03,q[11]/.05,q[12]/.1,q[13]/.02,q[14]/.02,(((O['ph']-d['c']/d['P']+.5)%1)-.5)/2e-4,np.hypot(q[5],q[6])/.1]+([(q[8]-m3)/.045] if m3 else []);v=np.concatenate(v+[np.array(e)]);return np.where(np.isfinite(v),v,30.)
    except Exception: return np.full(sum(len(d['F'][w][0]) for w in(0,1))+12+bool(m3),30.)
lo[8],hi[8]=.2,1.55;S=np.array([.05,.05,.5,.1,.005,.01,.02,.3,.05,.02,.03,.05,.05,.003,.003])
for nm,m3 in(('third star free',0),('third star held near 0.88 +- 0.045',.88),('hardly a third star (0.3 +- 0.045)',.3)):
    B=None
    for a in((1.13,.88,5,.95),(1.2,.9,4,.6),(1.05,.85,7,1.),(1.3,1.0,3,.4)): o=least_squares(res,[*a[:3],0,.02,0,0,0,a[3],0,0,0,0,0,0],bounds=(lo,hi),x_scale=S,diff_step=1e-3,max_nfev=40,args=(m3,));B=o if B is None or o.cost<B.cost else B
    p=B.x;O=three(p,False);C=np.sqrt(np.diag(np.linalg.pinv(B.jac.T@B.jac)));_,_,T,R=third(p,p[8]);f=212.91*d['P']**(-1/3)/(p[0]+p[1])**(2/3);L.append(f"{nm}: chi2 {2*B.cost:.0f}; pair {p[0]:.3f} +- {C[0]:.3f} and {p[1]:.3f} +- {C[1]:.3f} suns ({O['R1']:.2f}, {O['R2']:.2f} suns wide; {O['T1']:.0f}, {O['T2']:.0f} K), third {p[8]:.3f} +- {C[8]:.3f} ({R:.2f}; {T:.0f} K) with {O['s']:.3f} of TESS's light and {O['g']:.3f} of Gaia's; {p[2]:.1f} Gyr, [M/H] {p[3]:+.2f}, tilt {np.degrees(np.arccos(p[4])):.2f}; bright star's true K1 {p[1]*f:.1f} km/s, Gaia {z.K1:.1f}");print(L[-1],flush=True)
open(H+'stars-output.txt','w').write('\n'.join(L)+'\n')
