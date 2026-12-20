import sys; sys.path.insert(0,'.')
from lib import *
def study(tic,P,T0,secph,hw,sectors_for_tmpl=None,win=1.0,dmax=0.03):
    t,f,s,g=load(tic); seg=s*100+g
    ph=wrap((t-T0)/P); mask=(np.abs(ph)*P<hw*0.6)|(np.abs(wrap(ph-secph))*P<hw*0.6)
    y=f/runmed(t,f,seg,win,mask)-1
    print('TIC',tic,'sig',mad(y[~mask])*1e3)
    res={}
    for lab,ph0 in (('prim',0.0),('sec',secph)):
        tx,ty=template(t,y,P,T0+ph0*P,hw,nb=50); ty=ty-np.median(ty[np.abs(tx)>0.7*hw])
        # symmetrise template to avoid bias
        tys=0.5*(ty+np.interp(-tx,tx,ty))
        n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
        out=[]
        for n in range(n0,n1+1):
            tn=T0+(n+ph0)*P; m=np.abs(t-tn)<hw
            if m.sum()<20: continue
            left=((t-tn>-hw*0.6)&(t-tn<0)).sum(); right=((t-tn<hw*0.6)&(t-tn>0)).sum()
            for nm,tt in (('own',ty),('sym',tys)):
                r=time_event(t,y,tn,tx,tt,hw,dmax,step=0.25/1440,order=1)
                if nm=='sym': out.append((n,int(np.bincount(s[m]).argmax()),r['dt']*1440,r['et']*1440,r['amp'],left,right))
        for o in out: print('  %s n=%d s%d dt=%+.2f+-%.2f min amp=%.3f (pts L%d R%d)'%(lab,*o))
        res[lab]=out
    # per-sector mean dt
    for lab in res:
        for s_ in sorted({o[1] for o in res[lab]}):
            v=[(o[2],max(o[3],0.2)) for o in res[lab] if o[1]==s_ and o[5]>5 and o[6]>5]
            if v:
                w=np.array([1/b**2 for a,b in v]); print('  %s s%d mean dt %+.2f +- %.2f min (n=%d)'%(lab,s_,np.sum(w*np.array([a for a,b in v]))/w.sum(),1/np.sqrt(w.sum()),len(v)))
    return res
if __name__=="__main__": study("450071468",16.8169155,4015.46091,0.6571,0.30)
