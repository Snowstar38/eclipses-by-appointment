"""What the passages and Kepler's law say of the weights in R5081.   python3 weigh.py > weigh-output.txt
draws.csv: 400 draws of a chain round the best fit (its wave of light on the floor, not on the pair; the fits agree)."""
import os,numpy as np;H=os.path.dirname(os.path.abspath(__file__))+'/';d=np.genfromtxt(H+'draws.csv',delimiter=',',names=True)
P2,P3=1.2427532,(np.median(d['tc2026'])-np.median(d['tc2018']))/15;RS=.0046505;G=2.9591220828559e-4;KMS=1731.46;s=lambda x,n=2:f'{np.median(x):.{n}f} +- {np.std(x):.{n}f}'
print(f'wide period {P3:.3f} d; pair behind next',end=' ')
import datetime as D
for n in(1,2,3): print((D.datetime(1970,1,1)+D.timedelta(days=2457000+np.median(d['tc2026'])+n*P3-2440587.5)).strftime('%Y-%m-%d %H:%M'),end=' UT; ')
print('\nin radii of the bright star: speed',s(d['v']),'a day; nearest',s(d['b']),'; pair apart',s(d['a']),'; its stars',s(d['ra'],3),s(d['rb'],3),'; light',s(100*d['fa']),s(100*d['fb']),'%; speed over separation',s(d['v']/d['a']))
print('if the bright star is R1 Suns wide, each star of the pair weighs and measures:')
for R1 in(3.,3.25,3.5,3.75,4.,4.5): m=G and 4*np.pi**2*(np.median(d['a'])*R1*RS)**3/(G*P2**2)/2;print(f'  R1 {R1:.2f}: {m:.2f} Msun, {np.median(d["ra"]+d["rb"])/2*R1:.2f} Rsun')
print("the passage's speed asks (whole weight)^(1/3) x (1 + e cos nu)/sqrt(1-e^2) =",round(float(np.median(d['v'])*3.5*RS/((P3/2/np.pi)**(2/3)*G**(1/3)*2*np.pi/P3)),2),'at R1 3.5; the last factor for some orbits:')
for e,w in((.633,221.4),(.633,250),(.633,270),(.70,240),(.75,240)):
    nu=np.radians(270-w);c=(1+e*np.cos(nu))/np.sqrt(1-e*e);x=np.median(d['v'])*3.5*RS/((P3/2/np.pi)**(2/3)*G**(1/3)*2*np.pi/P3);Mt=(x/c)**3;A=(G*Mt*P3**2/4/np.pi**2)**(1/3);print(f'  e {e} omega {w}: factor {c:.2f}, whole weight {Mt:.1f} Msun, bright star {Mt-1.4:.1f}, its velocity swing K1 {1.4/Mt*2*np.pi/P3*A/np.sqrt(1-e*e)*KMS:.0f} km/s (Gaia 25)')
