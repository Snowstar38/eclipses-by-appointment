"""Which of shapes.csv stand, the check against Gaia, and the blind test: the second eclipse cut out, its phase foretold from the tide's shape alone -> passed.csv, passed-output.txt (1 min)"""
import shapes as K,numpy as np,pandas as pd,sys
from multiprocessing import Pool
d=pd.read_csv(K.H+'shapes.csv');F=pd.read_csv(K.H+'folds.csv.gz');v=lambda e,w:e*np.exp(1j*np.radians(w))
d['halves']=abs(v(d.e1,d.w1)-v(d.e2,d.w2)).round(2);d['gain']=((1-d.share_round)/(1-d.share)).round(1)
ok=(d.share>.84)&(d.gain>2.5)&(d.halves<.1)&d.e.between(.1,.8)&(d.tide_ppt>1)&(d.beam.abs()<3)&(d.refl.abs()<5);p=d[ok].copy()
def blind(r):
    a=F[F.row==r];x,y=a.x.values,a.y.values;m=a.fit.values;hw=.03;s=np.full(len(x),.3+.03*np.ptp(m));res=y-m;q=p.set_index('row').loc[r]
    # the seen second eclipse: deepest narrow dip below a running median of 31 bins, off the main eclipse
    o=np.argsort(x);X,Y=x[o],y[o];run=np.array([np.median(Y[max(0,i-15):i+16]) for i in range(len(Y))]);n=1.48*np.median(abs(Y-run));z=run-Y;j=np.argmax(np.where(abs(X)>.12,z,-9));P=q.second
    b=None
    if q.second_ppt>5*.15 and q.second_ppt>.25*q.tide_ppt:
        c=np.abs((X-P+.5)%1-.5)<.035;ph=(X[c]*np.clip((m[o]-Y)[c]+q.second_ppt*0+z[c]*0,0,None)).sum() if 0 else X[c][np.argmax(z[c])]
        c2=np.abs((X-ph+.5)%1-.5)<.035;ph=np.sum(X[c2]*np.clip(z[c2],0,None))/np.sum(np.clip(z[c2],0,None))
        keep=np.abs((x-ph+.5)%1-.5)>.04;f=K.fit(x[keep],y[keep],s[keep],1e-9);b=(round(ph,3),round(f[4],3),round(f[1],2),f[2])
    # white-ish error: residual scatter as noise, moves of e and w that raise chi2 by its value per 8 bins
    sd=np.std(res);g=[]
    for e in np.clip(q.e+np.arange(-.12,.121,.02),0,.85):
        for w in q.w+np.arange(-40,41,5): V,_=K.cols(x,e,np.radians(w),q.hw if 'hw' in q else .02);g.append((K.solve(V,y,np.full(len(x),sd))[0]/8,e,w))
    g=np.array(g);k=g[:,0]<g[:,0].min()+1;return r,round(np.ptp(g[k,1])/2+.01),round(np.ptp(g[k,1])/2+.01,2),round(np.ptp(g[k,2])/2+2),b
if __name__=='__main__':
    with Pool(4) as P: B=P.map(blind,p.row)
    for r,_,e,w,b in B:
        i=p.index[p.row==r][0];p.loc[i,'de']=e;p.loc[i,'dw']=w
        if b: p.loc[i,['seen','foretold','e_blind','w_blind']]=b
    g=p.gaia_e.notna()&(p.gaia_e>0);flip=[min((abs(v(a,b)-v(c,D+k)),k) for k in(0,180))[1] for a,b,c,D in zip(p.e,p.w,p.gaia_e.fillna(0),p.gaia_w.fillna(0))];p['gaia_w_same_star']=np.where(g,(p.gaia_w+flip)%360,np.nan)
    p.to_csv(K.H+'passed.csv',index=False);f=open(K.H+'passed-output.txt','w')
    c=['row','P','G','share','share_round','gain','halves','e','de','w','dw','tide_ppt','second','second_ppt','seen','foretold','gaia_e','gaia_w_same_star'];t=p[c].to_string(index=False)
    for o in(sys.stdout,f): print(len(d),'stars fitted,',len(p),'stand\n'+t,file=o)
