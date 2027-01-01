"""The five slow pairs of long.csv with both eclipses, weighed: shapes from the eclipses (pairfit-output.txt), the giant's speed from DR4 (long-gaia-orbits.csv, pulled by Fable 5.1).   python3 five.py
The small star's surface gravity needs no model of either star.  If it is a dwarf's, the dwarfs' mass-radius relation (Eker et al. 2018, as in gpair.py) weighs both; if not, the giant's weight is given for a range of partners."""
import os,re,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';G=2942.2;rng=np.random.default_rng(2);V=pd.read_csv(H+'long-gaia-orbits.csv').drop_duplicates('star').set_index('star')
def msr(M): return .438*M*M+.479*M+.075
for L in open(H+'pairfit-output.txt'):
    m=re.match(r'(\d+) .*P ([\d.]+)\+-.*e cos w (\S+?)\+-(\S+) e sin w (\S+?)\+-(\S+) \| r1 (\S+) r2 (\S+) k (\S+?)\+-(\S+) sum (\S+?)\+-(\S+) \| i (\S+) ',L);T=int(m[1]);P,ec,_,es,ees,r1,r2,k,ek,rs,ers,inc=[float(x) for x in m.groups()[1:]];v=V.loc[T];n=6000
    K=rng.normal(v.K1,v.K1_err,n);k=rng.normal(k,max(ek,.005*k),n);rs=rng.normal(rs,max(ers,.003*rs),n);e=np.hypot(ec,rng.normal(es,ees,n));r1=rs/(1+k);r2=r1*k;si=np.sin(np.radians(inc));KR=K*86400/695700.
    g2=2*np.pi/P*KR*np.sqrt(1-e*e)/r2**2/si;lg=np.log10(g2*695700e5/86400**2);a1=KR*P*np.sqrt(1-e*e)/2/np.pi/si;f=a1**3*4*np.pi**2/G/P**2
    print('TIC %d  P %.3f  K1 %.2f +- %.2f  mass function %.3f  e %.3f (Gaia %.3f +- %.3f)  partner log g %.2f +- %.2f'%(T,P,v.K1,v.K1_err,np.median(f),np.median(e),v.e,v.e_err,np.median(lg),lg.std()))
    Q=[]
    if np.median(lg)>4.15:
        M=np.linspace(.2,1.8,1601);gm=G*M/msr(M)**2;i=np.abs(gm[None]-g2[:1500,None]).argmin(1);Q.append(('dwarf partner',M[i],f[:1500],r1[:1500],r2[:1500]))
    else: Q+=[('partner of %.1f'%q,np.full(1500,q),f[:1500],r1[:1500],r2[:1500]) for q in(1.,1.3,1.6,2.,2.5)]
    for nm,m2,ff,a,b in Q:
        m1=np.sqrt(m2**3/ff)-m2;A=(G*(m1+m2)*P*P/4/np.pi**2)**(1/3);s=lambda z:'%.2f +- %.2f'%(np.median(z),z.std());print('    %-15s M2 %s  R2 %s | giant M1 %s  R1 %s  log g %s'%(nm,s(m2),s(A*b),s(m1),s(A*a),s(np.log10(m1/(A*a)**2)+4.438)))
