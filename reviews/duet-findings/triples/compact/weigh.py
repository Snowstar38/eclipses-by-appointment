"""Masses of a compact triple from light: with m3 over the pair's mass given (by the eclipse clock), the pair's mass, its mass ratio, the impact parameter and one star's evolution (up to 3 mag above the main sequence) are fitted to Gaia's
photocentre orbit and parallax, absolute G, BP - RP, G - Ks and the eclipses' two depths and length, with single dwarfs of Pecaut and Mamajek's table (infrared/hidden_star.py).  Depths 8%, lengths 5%, G 0.15 mag, colours 0.05-0.06, photocentre 5% or its error.
Run from the repository root:  python3 reviews/duet-findings/triples/compact/weigh.py R4142=.75 R4141=.78 ...   (needs MeanStars; photometry in infrared/hidden-star-phot.csv)"""
import sys,os;D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D+'../../infrared');from hidden_star import mag,A,X;import numpy as np,pandas as pd,math;from scipy.optimize import least_squares
o=pd.read_csv(D+'rows.csv').set_index('row_id');h=pd.read_csv(D+'../../infrared/hidden-star-phot.csv').set_index('row_id')
SHAPE=dict(R4140=(.042,.011,1.89),R4141=(.058,.056,1.50),R4142=(.057,.053,2.80),R4143=(.085,.068,2.62),R4144=(.022,.020,2.32),R4146=(.043,.037,2.60),R4149=(.123,.093,3.38),R4151=(.147,.144,6.80),R4160=(.090,.009,3.58),R4683=(.0095,.002,3.97))          # depths of both eclipses, length in hours (events/)
def star(m,ev): 
    return {b:10**(-.4*(mag(b,m)-ev)) for b in('G','T','K')}|{'bp':10**(-.4*(mag('T',m)+mag('bprp',m)-ev)),'R':float(np.exp(np.interp(math.log(m),X,np.log(A['R'])))*10**(.2*ev))}
def model(p,r,q3,on,P1):
    M,q,ev,b=p;m=[M/(1+q),M*q/(1+q),q3*M];S=[star(k,ev if i==on else 0) for i,k in enumerate(m)];L=lambda b_:[s[b_] for s in S];t=sum(m);a2=(t*(o.P2[r]/365.25)**2)**(1/3);g=L('G');out={}
    out['a0']=a2*abs(m[2]/t-g[2]/sum(g))*o.parallax[r];out['side']=np.sign(m[2]/t-g[2]/sum(g));out['L3']=g[2]/sum(g);out['MG']=-2.5*math.log10(sum(g));out['col']=-2.5*math.log10(sum(L('bp'))/sum(L('T')));out['GK']=out['MG']+2.5*math.log10(sum(L('K')))
    a1=(M*(P1/365.25)**2)**(1/3)*215.03;T=L('T');r1,r2=S[0]['R'],S[1]['R'];b_=b*(r1+r2)
    x=np.linspace(-1,1,81);X_,Y_=np.meshgrid(x,x);d2=X_**2+Y_**2<=1;cov=lambda ra,rb:((X_*ra-b_)**2+(Y_*ra)**2<rb**2)[d2].mean()
    out['dp']=T[0]*cov(r1,r2)/sum(T);out['ds']=T[1]*cov(r2,r1)/sum(T);out['T']=P1/math.pi*(r1+r2)/a1*math.sqrt(max(1-b*b,.01))*24;out['m']=m;out['R']=[r1,r2,S[2]['R']];return out
def weigh(r,q3,verb=False):
    P1=o.P1[r];dp,ds,T=SHAPE[r]
    x=o.loc[r];p=h.loc[r];E=p.ebv if p.ebv==p.ebv else .05;ob=dict(a0=(x.a0,max(x.ea0,.05*x.a0)),MG=(p.GAIAmag+5*math.log10(x.parallax/100)-2.5*E,.15),col=(p.gaiabp-p.gaiarp-1.3*E,.05),GK=(p.GAIAmag-p.Kmag-2.2*E,.06),dp=(dp,.08*dp),ds=(ds,.08*ds) if ds else (.2*dp,5),T=(T,.05*T));Z=[]
    if not ds: ob.pop('ds')
    for on in(0,2):
        for M0 in(1.,1.7,2.4,3.):
            for q0 in(.95,.7):
                f=lambda u:[(lambda w:[(w[k]-v)/e for k,(v,e) in ob.items()])(model(u,r,q3,on,P1)),][0]+[u[2]/1.]
                try: k=least_squares(f,[M0,q0,.2,.3],bounds=([.3,.15,0,0],[5,1,3,1]),diff_step=.02,x_scale=[.2,.1,.3,.2])
                except Exception as ex: continue
                Z.append((2*k.cost,on,k.x))
    Z.sort(key=lambda z:z[0]);c,on,u=Z[0];w=model(u,r,q3,on,P1)
    if verb: print(f"{r} chi2 {c:.1f} (other star evolved {min([z[0] for z in Z if z[1]!=on] or [np.nan]):.1f}) masses {w['m'][0]:.2f} {w['m'][1]:.2f} {w['m'][2]:.2f} radii {w['R'][0]:.2f} {w['R'][1]:.2f} {w['R'][2]:.2f} L3 {w['L3']:.2f} side {w['side']:+.0f} evolved star {on+1} by {u[2]:.2f} b {u[3]:.2f} | "+' '.join(f'{k} {v:.3f}/{w[k]:.3f}' for k,(v,e) in ob.items()))
    return c,on,u,w
if __name__=='__main__':
    for a in sys.argv[1:]: r,q=a.split('=');weigh(r,float(q),True)
