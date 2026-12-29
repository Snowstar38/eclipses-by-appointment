"""Light travel round a shared orbit for the double pairs of second-sets.csv: both pairs on one orbit, swings K1 and K2 free, at most 6 Msun by Kepler's law, each kind of eclipse with a straight clock of its own; every length from 40 to 4,000 days.
python3 mutual.py R8795 ... > mutual-output.txt   (1 min on 4 processes)
python3 mutual.py at   >> mutual-output.txt   Gaia's own period and eccentricity for R8795 and R8789"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd;from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';D=pd.read_csv(H+'second-sets.csv')
MMAX=6.
def setup(row):
    d=D[(D.row==row)].copy();n=d.groupby('kind').sector.transform('size');d=d[(n>2)&(d.err<.008)];e=1440*np.hypot(d.err,1.2/1440);y=1440*(d.btjd-d.btjd.groupby(d.kind).transform('mean'));K=sorted(d.kind.unique());B=[]
    for k in K:
        m=(d.kind==k).values;u=d.turn-d.turn[m].mean();P=np.polyfit(d.turn[m],d.btjd[m],1)[0];B+=[m*1.,m*u/100.];y=y-m*u*P*1440
    return d.btjd.values,(d.kind.str[0]=='1').values,y.values,e.values,np.array(B).T,K
def shape(t,P,e,w,T):
    M=2*np.pi*((t-T)/P%1);E=M+e*np.sin(M)
    for _ in range(12): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    v=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return (1-e*e)/(1+e*np.cos(v))*np.sin(v+w)
def fit(S,P,e,w,T):
    t,one,y,s,B,_=S;f=shape(t,P,e,w,T);A=np.c_[B,f*one,f*~one]/s[:,None];p=np.linalg.lstsq(A,y/s,rcond=None)[0];return ((y/s-A@p)**2).sum(),p[-2],p[-1]
def scan(a):
    row,P=a;S=setup(row);b={}
    for e in(0,.2,.4,.6):
        for w in(np.arange(0,2*np.pi,.7) if e else (0,)):
            for T in np.arange(0,P,P/(36 if e else 40)):
                c,k,l=fit(S,P,e,w,T);g='opposite' if k*l<0 else 'same'
                if ((abs(k)+abs(l))/8.317 if k*l<0 else max(abs(k),abs(l))/8.317)**3/(P/365.25)**2>MMAX: continue        # what the swings weigh: four stars together (opposite); same way, a body beyond
                for q in(g,g+' round') if e==0 else (g,):
                    if c<b.get(q,(1e9,))[0]: b[q]=(c,k,l,e,w,T)
    return P,b
if sys.argv[1:]==['at']:
    for row,P,E in(('R8795',2094.8,(0,.2,.4,.6)),('R8789',1005.763,(.259,))):
        S=setup(row);b=min((fit(S,P,e,w,T)+(e,) for e in E for w in np.arange(0,6.28,.2) for T in np.arange(0,P,12)),key=lambda z:z[0]);print(f"\n{row} on Gaia's {P} d: chi2 {b[0]:.0f}, swings {b[1]:+.0f} {b[2]:+.0f} min, e {b[3]}")
    sys.exit()
if __name__=='__main__':
    for row in sys.argv[1:] or ['R8795','R8979','R8998','R8789']:
        S=setup(row);t,one,y,s,B,K=S;c0=(((y/s)-(B/s[:,None])@np.linalg.lstsq(B/s[:,None],y/s,rcond=None)[0])**2).sum();G=np.exp(np.arange(np.log(40),np.log(4000),.006))
        with Pool(4) as p: R=p.map(scan,[(row,P) for P in G],chunksize=16)
        print(f'\n{row}: kinds {K}, {len(t)} times, straight clocks chi2 {c0:.0f} for {len(t)-2*len(K)}')
        for q in('opposite round','opposite','same round','same'):
            Z=sorted((b[q][0],P,*b[q][1:]) for P,b in R if q in b);O=[]
            for z in Z:
                if all(abs(np.log(z[1]/o[1]))>.03 for o in O): O.append(z)
                if len(O)==7: break
            print(f'  {q:15s} '+' | '.join(f'chi2 {z[0]:.0f} at {z[1]:.0f} d, swings {z[2]:+.0f} {z[3]:+.0f} min'+(f', {((abs(z[2])+abs(z[3]))/8.317)**3/(z[1]/365.25)**2:.1f} Msun' if q[:3]=='opp' else '')+(f', e {z[4]}' if z[4] else '') for z in O))
