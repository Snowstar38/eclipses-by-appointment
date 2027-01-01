"""Ninety-minute means of a star's light round a day, two apertures, with the drifts its CCD shares taken out, and where the extra light sits.   python3 view.py TIC BTJD HOURS"""
import sys,os,json,numpy as np;import scan as A
def view(tic,tc,hrs,show=1):
    r='Q%d'%int(tic)
    for c in(A.C,A.LC):
        for p,b in(('plan.json','lc/'),('plan1.json','lc1/')):
            if not os.path.exists(c+p): continue
            for j in json.load(open(c+p)):
                if j[0]!=r: continue
                f=c+b+'%d-%d-%d.npz'%tuple(j[3:6])
                if not os.path.exists(f): continue
                Z=np.load(f);t=Z['t']
                if r not in Z.files or not t[0]<tc<t[-1]: continue
                Cv={}
                for k in Z.files:
                    if '|' in k or k in('t','cr'): continue
                    a,b2,bg,g=A.L.light(Z[k].astype(float),Z[k+'|xy']);m=np.median(a)
                    if m>60: Cv[k]=(a/m,b2/np.median(b2),bg/m,m,g)
                P,sh,ok=A.L.drifts(t,Cv,4);a,b2,bg,m,g=Cv[r];q=A.pd.read_csv(A.C+'stars.csv').set_index('row_id').loc[r];ts=t+float(A.DD.lk.delay(np.array([t.mean()]),q.ra_deg,q.dec_deg)[0]-A.DD.lk.delay(np.array([t.mean()]),*Z['cr'])[0])
                X=np.c_[np.ones(len(t)),P.T];L=lambda y:y-X[:,1:]@np.linalg.lstsq(X[ok],y[ok],rcond=None)[0][1:];a1,b1=L(a),L(b2);xy=Z[r+'|xy'];h=hrs/48;i=(abs(ts-tc)<.8*h)&ok;o=(abs(ts-tc)>1.2*h)&(abs(ts-tc)<1.2*h+.8)&ok
                D=g[:,:,i].mean(2)-g[:,:,o].mean(2);s=np.sqrt(g[:,:,o].var(2)*(1/i.sum()+1/o.sum()));yy,xx=np.mgrid[:7,:7];w=np.hypot(xx-xy[0],yy-xy[1])<1.9;E=np.clip(D,0,None)*w
                print(f'{r} {j[3]}-{j[4]}-{j[5]} P {q.period:.1f} e {q.eccentricity:.2f} m2 {q.m2_dark} R1 {q.R1:.2f} due {q.amp*1e3:.1f} ppt {q.dur:.0f} h | T {20.44-2.5*np.log10(m):.1f}; extra {D[w].sum()/g[:,:,o].mean(2)[w].sum()*1e3:.2f} ppt, its centre off the star {np.hypot((E*xx).sum()/E.sum()-xy[0],(E*yy).sum()/E.sum()-xy[1]):.2f} px')
                if show: print('   ',' '.join('%.1f'%(1e3*(np.median(a1[k])-np.median(a1[o]))) if k.any() else '.' for k in(abs(ts-tc-n/16-1/32)<1/32 for n in range(-36,36))))
if __name__=='__main__': view(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]))
