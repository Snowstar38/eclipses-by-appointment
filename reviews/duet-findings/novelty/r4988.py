"""R4988 is KIC 4054905: its eclipses in Kepler's light of 2009-2013 against the catalogue's clock.   python3 r4988.py > r4988-output.txt   (network; 18 files)"""
import os,sys,math,urllib.request,numpy as np
B='https://stpubdata.s3.amazonaws.com/kepler/public/lightcurves/0040/004054905/';H=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path.insert(0,H+'../masses/beats/giants/kepler')
import re
x=urllib.request.urlopen('https://stpubdata.s3.amazonaws.com/?list-type=2&prefix=kepler/public/lightcurves/0040/004054905/').read().decode();N=sorted(set(re.findall(r'kplr004054905-\d+_llc\.fits',x)))
from fetch import table
t=[];y=[]
for n in N:
    z=table(urllib.request.urlopen(B+n).read());ok=np.isfinite(z['TIME'])&np.isfinite(z['SAP_FLUX'])&((z['SAP_QUALITY']&~(1<<13|1<<7|1<<9))==0);f=z['SAP_FLUX'][ok].astype(float);t.append(z['TIME'][ok].astype(float)-2167);y.append(f/np.median(f))
t=np.concatenate(t);y=np.concatenate(y);P=274.71251;T0=2815.33154;E=[];M=[]
for n in range(-18,-12):
    c=T0+n*274.7296;g=abs(t-c)<9
    if g.sum()<200: continue
    x,f=t[g]-c,y[g];o=abs(x)>3.4
    for _ in range(3): p=np.polyfit(x[o],f[o],2);r=f-np.polyval(p,x);s=1.4826*np.median(abs(r[o]-np.median(r[o])));o=(abs(x)>3.4)&(abs(r)<4*s)
    h=f/np.polyval(p,x);fl=np.median(h[abs(x)<.8]);hf=(1+fl)/2
    def cross(lo,hi): k=(x>lo)&(x<hi)&(abs(h-hf)<.035);q=np.polyfit(x[k],h[k]-hf,1);return -q[1]/q[0]
    i,e=cross(-3.5,-1),cross(1,3.5);print('cycle %d: %.1f ppt, middle BTJD %.4f, %.2f h at half depth'%(n,(1-fl)*1e3,c+(i+e)/2,(e-i)*24));E.append(n);M.append(c+(i+e)/2)
E,M=np.array(E,float),np.array(M);q=np.polyfit(E,M,1);print('Kepler alone: P %.4f d, foretells BTJD %.3f for TESS 2815.332'%tuple(q));b=(T0-M.mean())/(0-E.mean());print('with that TESS eclipse: P %.4f d; table %.5f'%(b,P));print('cycle 6 (2027 Feb 27): %.1f h later than the table says'%(24*6*(b-P)))
