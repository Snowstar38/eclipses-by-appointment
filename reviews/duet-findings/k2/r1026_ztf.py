"""R1026's three-star orbit, fitted to K2 (2015), TESS (2025) and Gaia, against ZTF's 818 points of 2018-2024, which it has not seen; beside it the best straight clock ZTF itself can choose.
Run from the repository root:  python3 reviews/duet-findings/k2/r1026_ztf.py > reviews/duet-findings/k2/r1026-ztf-output.txt   (r1026-ztf.csv is ZTF DR23's light at the star, through ztf/ztf_lc.py)"""
import os,sys,json,numpy as np
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import r1026 as Q
S=Q.S;A=S.A;Z=np.loadtxt(D+'/r1026-ztf.csv',delimiter=',',skiprows=1);t=Z[:,2];Q.prep(True,True);f=D+'/r1026-solution.json';j=json.load(open(f));W=[(j['chi2'],j['x'])]+[(o['chi2'],o['x']) for o in j['others'][:3:2]]
y=np.zeros(len(t));s=np.zeros(len(t));S.FWD=max(S.FWD,t.max()-A.T0R+30)
def norm(out):
    for o in np.unique(Z[:,0]):
        k=Z[:,0]==o;b=k&out
        for i in np.where(k)[0]: w=b&(np.abs(t-t[i])<40);y[i]=10**(-.4*(Z[i,3]-np.median(Z[w if w.sum()>7 else b,3])))
        s[k]=max(1.4826*np.median(np.abs(y[b]-np.median(y[b]))),.008)
c=lambda r:np.minimum(r*r,25).sum()
for q,x in W:
    x=np.array(x);F=S.flux(x,t);norm(F>.9995);k=F<.996;a=((1-F[k])*(1-y[k])/s[k]**2).sum()/((1-F[k])**2/s[k]**2).sum();e=((1-F[k])**2/s[k]**2).sum()**-.5
    print('orbit (chi2 %.0f): %d of %d points fall in eclipses it foretells, scatter %.3f; size of those eclipses over the model %.2f +- %.2f; chi2 of all points %.0f with the orbit at that size, %.0f with no eclipse'%(q,k.sum(),len(t),np.median(s),a,e,c((y-1-a*(F-1))/s),c((y-1)/s)))
    E=S.seasons(x,t.min()-5,t.max()+5,9);tc=np.array([o[1] for o in E]);kd=np.array([o[0] for o in E]);T=2.24/24;D1,D2=.088,.052          # the times alone: eclipses of the depth and length K2 and TESS saw, at the orbit's moments
    tr=lambda dt:np.clip((T/2-np.abs(dt))/(T/2*.8),0,1)
    def at(tt):
        m=np.zeros(len(tt))
        for g,d in((1,D1),(-1,D2)): c0=np.sort(tc[kd==g]);j=np.clip(np.searchsorted(c0,tt),1,len(c0)-1);m+=d*tr(np.minimum(np.abs(tt-c0[j]),np.abs(tt-c0[j-1])))
        return m
    norm(at(t)<.0005);m=at(t);k=m>.004;a=(m[k]*(1-y[k])/s[k]**2).sum()/(m[k]**2/s[k]**2).sum();e=(m[k]**2/s[k]**2).sum()**-.5
    print('  eclipses as K2 and TESS saw them, at the times the orbit foretells: %d points inside, size %.2f +- %.2f; chi2 %.0f against %.0f with none'%(k.sum(),a,e,c((y-1+m)/s),c((y-1)/s)))
    print('  the same moved by: '+', '.join('%+.0f min %.0f'%(h*1440,c((y-1+at(t-h))/s)) for h in(-.1,-.05,-.03,-.015,.015,.03,.05,.1)))
    B=[]
    for P in np.arange(3.2360,3.2450,.00002):
        for T0 in np.arange(0,P,.012): m2=D1*tr((t-T0+P/2)%P-P/2)+D2*tr((t-T0-.497*P+P/2)%P-P/2);B.append((c((y-1+m2)/s),P,T0))
    B.sort();print('  best straight clock of all periods and phases, chosen on ZTF itself: P %.5f, chi2 %.0f'%(B[0][1],B[0][0]))
    for i in np.where(k)[0]: j=np.abs(tc-t[i]).argmin();print('  %.4f %s %s  %+d  %+4.0f min from mid-eclipse  seen %.3f +- %.3f  foretold %.3f'%(t[i],S.iso(t[i])[:10],'gri'[int(Z[i,1])],kd[j],(t[i]-tc[j])*1440,y[i],s[i],1-m[i]))
