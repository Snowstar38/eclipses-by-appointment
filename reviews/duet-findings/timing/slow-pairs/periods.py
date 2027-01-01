"""R7339's and R2710's periods: which whole fractions of the spacing of their eclipses leave none missing from watched light.   python3 periods.py > periods-output.txt (light in ~/.cache/slow)"""
import glob,numpy as np,pandas as pd,eclipses as E
d=pd.read_csv(E.H+'eclipses.csv')
for r,P1,M in(('R7339',56.4112,[1651.1592,2384.5059,3117.8515,3851.1995,4189.6699]),('R2710',31.5597,d[(d.row=='R2710')&(d.kind==0)&(d.lap%2==0)&(d.depth_ppt>12)].mid.tolist())):
    a=E.q.loc[r];T=[];M=np.array(M)
    for f in glob.glob(E.C+'lc*/*.npz'):
        Z=np.load(f)
        if r in Z.files: y=E.D.light(Z[r].astype(float),Z[r+'|xy'])[0];t=Z['t'];t=t+E.lk.delay(t,a.ra_deg,a.dec_deg)-E.lk.delay(t,*Z['cr']);T.append((int(f.split('/')[-1].split('-')[0]),t,y/np.median(y)))
    T.sort(key=lambda x:x[0]);print(r,'tabled',a.Puse,'d; sectors',[s for s,_,_ in T]);full=None
    for k in range(1,7):
        n=np.round((M-M[0])/(P1/k));P,c=np.polyfit(n,M,1);res=M-(P*n+c);D=[]
        for s,t,y in T:
            for j in range(int((t[0]-c)/P)-1,int((t[-1]-c)/P)+2):
                x=c+j*P;i=abs(t-x)<.04;o=(abs(t-x)>.25)&(abs(t-x)<.7)
                if i.sum()>=3 and o.sum()>=12: D.append((s,x,1e3*(np.median(y[o])-np.median(y[i]))))
        D=np.array(D);top=np.median([v for _,x,v in D if abs(M-x).min()<.05]);miss=D[D[:,2]<.4*top]
        print('  %.5f d: left over %.1f min rms, %d eclipses there, %d dates with nothing'%(P,np.std(res)*1440,(D[:,2]>=.4*top).sum(),len(miss)),[f's{int(s)} {x:.2f}' for s,x,_ in miss[:4]])
