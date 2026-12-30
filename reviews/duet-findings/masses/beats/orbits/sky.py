"""Three giants and the vibrating stars they hide, weighed without the beats: Gaia DR4's velocities size the giant's orbit, its sky orbit (the middle of the light) is smaller by the hidden star's share, and the total eclipses give that share.
a0 = a1 - b (a1 + a2), b the hidden star's share of the G light, from TESS's share and the two surfaces (black bodies through both bands; the giant at 4,800 +- 150 K).  Then the same with the beats' swing put in.
python3 sky.py -> sky-output.txt (needs orbits.json; DR4 rows from Earthshine, 30 December)"""
import json,os,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';O=json.load(open(H+'orbits.json'));N=200000;rg=np.random.default_rng(1);AU=1.495978707e8;LS=499.005
#       P        K1     err   e      a0 mas   err      parallax err
D={'29510249':(59.67025,39.176,.342,.006,.100547,.008695,1.28453,.00743),'378925584':(145.86897,31.501,.395,.2215,.095813,.009937,1.00721,.00989),'12347181':(107.5778,32.737,.694,.0177,.118805,.011313,.698533,.00883)}
lam=np.linspace(330,1120,160);G=np.interp(lam,[330,400,450,500,600,650,700,750,800,850,900,950,1000,1050],[0,.35,.55,.66,.72,.70,.68,.62,.5,.4,.28,.17,.08,0],right=0);T=np.interp(lam,[580,600,650,700,750,800,850,900,950,1000,1050,1110],[0,.35,.56,.6,.61,.62,.61,.57,.48,.35,.18,0],left=0,right=0)
tg=np.linspace(2500,20000,1751);S=lam[None]**-4/np.expm1(1.4387769e7/lam[None]/tg[:,None]);fG,fT=(S*G).sum(1),(S*T).sum(1);p=lambda v,f='%.2f':(f+' ('+f+' to '+f+')')%tuple(np.nanpercentile(v,[50,16,84]));L=[]
def wm(v,w): i=np.argsort(v);c=np.cumsum(w[i]);c/=c[-1];return '%.2f (%.2f to %.2f)'%tuple(np.interp([.5,.16,.84],c,v[i]))
for t,(P,K,eK,e,a0,ea,px,epx) in D.items():
    o=O[t];rA,rB,ci,l=np.array(o['ecl'])[rg.integers(0,len(o['ecl']),N)][:,:4].T;l=l*(1+rg.normal(0,.02,N));T1=rg.normal(4800,150,N);s=np.sqrt(1-ci*ci);a1=rg.normal(K,eK,N)*P*86400*np.sqrt(1-e*e)/2/np.pi/AU/s;a=rg.normal(a0,ea,N)/rg.normal(px,epx,N)
    J=l/(1-l)*(rA/rB)**2;T2=np.interp(J*np.interp(T1,tg,fT),fT,tg);b=1/(1+(rA/rB)**2*np.interp(T1,tg,fG)/np.interp(T2,tg,fG));a2=(a1-a)/b-a1;k=a2>.02;A=a1+a2;M=A**3/(P/365.25)**2;m1,m2=M*a2/A,M*a1/A
    eb=max(o['err'],o['jk']);w=np.where(k,np.exp(-.5*((a2*s*LS-abs(o['a']))/eb)**2),0)
    L+=[f'TIC {t}: hidden star {p(b[k])} of the G light, {p(T2,"%.0f")} K; its swing from the sky orbit {p((a2*s*LS)[k],"%.0f")} s, from the beats {abs(o["a"]):.0f} +- {eb:.0f}',f'  without the beats: giant {p(m1[k])}, vibrating star {p(m2[k])} suns',f'  with them: giant {wm(m1,w)}, vibrating star {wm(m2,w)} suns; radii {wm(A*rA*215.032,w)} and {wm(A*rB*215.032,w)}']
print('\n'.join(L));open(H+'sky-output.txt','w').write('\n'.join(L)+'\n')
