"""The triply eclipsing triples before TESS: the three-star solutions fitted to 2018-2026 light against NEOWISE's exposures of 2013-2024 (epochs.csv.gz), nothing refitted.
The model's light is split into the third star's crossings (those that a pair alone would not make) and the pair's own eclipses.
Run from the repository root:  python3 reviews/duet-findings/infrared/third_star_past.py   > reviews/duet-findings/infrared/third-star-past-output.txt   (needs numba, rebound)"""
import os,sys,json,math,numpy as np,pandas as pd;D=os.path.dirname(os.path.abspath(__file__));T_=os.path.join(D,'..','triples');sys.path.insert(0,T_);sys.argv=sys.argv[:1]
import a73_photodyn as A
E=pd.read_csv(D+'/epochs.csv.gz')
def light(r):
    e=E[E.row_id==r];w=[]
    for k in('w1','w2'): m=e[k+'mpro']-e[k+'mpro'].median();s=np.hypot(e[k+'sigmpro'],.008);w.append((m,1/s**2))
    W=sum(v.fillna(0) for _,v in w);y=sum((m*v).fillna(0) for m,v in w)/W;k=(W>0).values;return e.btjd.values[k],(1-10**(-.4*y)).values[k],(1/np.sqrt(W)).values[k]
def three(x,t,T0,h,sup=False):
    A.T0R=T0;p,v,m=A.state(x,sup);b=max(T0-t.min(),0)+20;f=max(t.max()-T0,0)+20;K=(*A.track(p,v,m,h,int(f/h)),*A.track(p,v,m,-h,int(b/h)));L=np.array([1-x[17]-x[18],x[17],x[18]]);R=np.array(x[14:17])*A.RS
    g=lambda R:1-A.light(t,K[0],K[1],T0,h,K[2],K[3],R,L)
    return g(R),g(np.array([R[0],R[1],1e-9]))
def show(r,t,y,s,m,p):
    c=np.maximum(m-p,0);o=(m<5e-4);q=np.median(y[o]);n=1.4826*np.median(np.abs(y[o]-q));y=y-q;print(f'{r}: {len(t)} exposures, BTJD {t.min():.0f} to {t.max():.0f}, scatter {1e3*n:.0f} ppt')
    for nm,z,k in(("the pair's own eclipses",m,(p>.004)&(c<1e-3)),("the third star's crossings",m,c>.004)):
        if not k.sum(): print('   none in',nm);continue
        w=1/np.hypot(s[k],n)**2;a=np.sum(w*z[k]*y[k])/np.sum(w*z[k]**2);print(f'   {nm}: {k.sum()} exposures, depth over the model\'s {a:.2f} +- {np.sum(w*z[k]**2)**-.5:.2f}; chi2 {np.sum(w*(y[k]-z[k])**2):.0f}, with no dip {np.sum(w*y[k]**2):.0f}')
    k=(p>.004)&(t<1310)
    if k.sum()>3: w=1/np.hypot(s[k],n)**2;print(f'   before TESS (to BTJD 1310): {k.sum()} exposures, {np.sum(w*m[k]*y[k])/np.sum(w*m[k]**2):.2f} +- {np.sum(w*m[k]**2)**-.5:.2f} of the model; '+'; '.join('%.0f: model '%t[g].mean()+' '.join('%.0f'%(1e3*a) for a in m[g])+' seen '+' '.join('%.0f'%(1e3*a) for a in y[g]) for g in np.split(np.flatnonzero(k),np.flatnonzero(np.diff(t[k])>3)+1)))
    k=c>.004;g=np.cumsum(np.r_[True,np.diff(t)>1.5])
    for v in np.unique(g[k]):
        i=(g==v)&(m>.002)|((g==v)&k);j=g==v;print(f'     BTJD {t[j].min():.2f}-{t[j].max():.2f}: model '+' '.join('%.0f'%(1e3*a) for a in m[j])+' | seen '+' '.join('%.0f'%(1e3*a) for a in y[j]))
def main():
    for r,f,T0,h in(('A73','a73-photodyn-rv.json',3453.5,.5),('R4612','r4612-solution.json',2220.,8.67365/16),('R4726','r4726-light.json',3140.,6.97/16)):
        q=json.load(open(os.path.join(T_,f)));x,sup=(q['x'],False) if isinstance(q,dict) else q;t,y,s=light(r);show(r,t,y,s,*three(np.array(x),t,T0,h,sup))
    import r2964_ground as G
    r='R2964';t,y,s=light(r);x=json.load(open(os.path.join(T_,'r2964-ground.json')))[0][0];X=-G.model(x,t);P=((t-G.M.T0)/G.M.P0+.5)%1-.5;p=np.where(np.abs(P*G.M.P0)<.1,.06,0.);show(r,t,y,s,np.maximum(X,p),p)
if __name__=='__main__': main()
