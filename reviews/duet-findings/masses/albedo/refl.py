"""Light curve of a star lit by its companion: each surface element at T^4 = T2^4 + A T1^4 (R1/a)^2 cos z, seen in the TESS band.
Surface brightness against temperature from the Pecaut & Mamajek dwarf sequence (Ic band; the table ships in the pip package MeanStars). A is the bolometric albedo.
Imported by the scripts here."""
import os,re,importlib.util,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));B=os.path.join(H,'..','')
def eem():
    R=[]
    for l in open(os.path.join(os.path.dirname(importlib.util.find_spec('MeanStars').origin),'EEM_dwarf_UBVIJHK_colors_Teff.txt')):
        p=l.split()
        if len(p)>30 and re.match(r'^[OBAFGKM]\d',p[0]) and p[0].endswith('V'):
            try: R.append((float(p[1]),float(p[6]),float(p[7])-float(p[17]),float(p[30])))
            except ValueError: pass
    a=np.array(R);a=a[np.argsort(a[:,0])];return a
a=eem();a=a[(a[:,0]>2400)&(a[:,0]<32000)];lT=np.log(a[:,0]);lS=-.921*(a[:,2]+5*np.log10(a[:,1]))
sb=lambda T:np.exp(np.interp(np.log(T),lT,lS))
j=a[a[:,3]<1.6];j=j[np.argsort(j[:,3])];T2of=lambda m:np.interp(m,j[:,3],j[:,0])
# hemisphere grid
n=60;mu=(np.arange(n)+.5)/n;ph=(np.arange(72)+.5)/72*2*np.pi;MU,PH=np.meshgrid(mu,ph,indexing='ij')
X=MU;Y=np.sqrt(1-MU**2)*np.cos(PH);W=MU*(1-.5*(1-MU))/(1-.5/3)*2/n/72/1. # sum W*1=~1 mean disc
W=W/W.sum()
def curve(T1,aR,T2,k,A,nph=24):
    """companion light/host light vs phase 0 (companion in front)"""
    out=[]
    for f in np.arange(nph)/nph:
        th=2*np.pi*(f-.5) # angle from full
        c=np.clip(X*np.cos(th)+Y*np.sin(th),0,1);T=(T2**4+A*T1**4/aR**2*c)**.25
        out.append((sb(T)*W).sum())
    return k*k*np.array(out)/sb(T1)
def c1(T1,aR,T2,k,A):
    y=curve(T1,aR,T2,k,A);f=np.arange(len(y))/len(y);return 2*np.mean(y*np.cos(2*np.pi*f))*1e6,y
if __name__=='__main__':
    for T in(2800,3000,3200,3500,3850,4500,6000): print(T,sb(T)/sb(6000),(np.log(sb(T*1.03))-np.log(sb(T/1.03)))/2/np.log(1.03))
    print(c1(6300,6,3300,.2,1)[0],c1(6300,6,3300,.2,.5)[0])
