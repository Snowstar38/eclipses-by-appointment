import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
def run(tic,P=None,T0=None,T14h=None,win=None,sectors=None,clip=None,secph=None,harm=0,nbins=24,show_events=True):
    A=json.load(open(f'/home/user/work/fits/{tic}.json'))
    P=P or A['P']; T0=T0 or A['T0']; T14=(T14h or A['T14_h'])/24
    t,f,s,g=load(tic); seg=s*100+g
    if sectors is not None:
        m=np.isin(s,sectors); t,f,s,seg=t[m],f[m],s[m],seg[m]
    if clip is not None:
        m=(f>clip[0])&(f<clip[1]); print('clip removes',(~m).sum()); t,f,s,seg=t[m],f[m],s[m],seg[m]
    ph=wrap((t-T0)/P); mask=np.abs(ph)*P<0.8*T14
    if secph is not None: mask|=np.abs(wrap(ph-secph))*P<0.8*T14
    win=win or float(np.clip(4*T14,0.5,2.5))
    y=f/runmed(t,f,seg,win,mask)-1
    if harm:
        cols=[np.ones_like(t)]
        for k in range(1,harm+1): cols+=[np.cos(2*np.pi*k*ph),np.sin(2*np.pi*k*ph)]
        Am=np.vstack(cols).T; c,*_=np.linalg.lstsq(Am[~mask],y[~mask],rcond=None); y=y-Am@c
    sig=mad(y[~mask]); print(f'TIC {tic} P={P} T0={T0} T14={T14*24:.2f}h win={win:.2f}d sig={sig*1e3:.2f} ppt n={len(t)} sectors {np.unique(s)}')
    hw=2.5*T14
    tx,ty=template(t,y,P,T0,hw,nb=40)
    print(' fold hours:ppt',' '.join('%.1f:%.1f'%(a*24,b*1e3) for a,b in zip(tx,ty)))
    for s_ in np.unique(s):
        m=s==s_; x,pv=template(t[m],y[m],P,T0,hw,nb=20)
        print('  s%d'%s_,' '.join('%.1f'%(b*1e3) for b in pv))
    ty=ty-np.median(ty[np.abs(tx)>1.2*T14]) if (np.abs(tx)>1.2*T14).any() else ty
    # smooth template lightly
    n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
    ev=[]
    for n in range(n0,n1+1):
        tn=T0+n*P; inn=(np.abs(t-tn)<T14/2).sum(); out=((np.abs(t-tn)>T14/2)&(np.abs(t-tn)<hw)).sum()
        mmw=np.abs(t-tn)<hw
        if mmw.sum()<6: continue
        cad=np.median(np.diff(t[mmw]))
        if inn*cad<0.5*T14 or out<5: continue
        r=time_event(t,y,tn,tx,ty,hw,max(0.5*T14,30/1440),step=1/1440)
        if r is None: continue
        mm=np.abs(t-tn)<hw
        tm=np.interp(t[mm]-tn-r['dt'],tx,ty,left=0,right=0); 
        eamp=r.get('rms',sig)/math.sqrt((tm**2).sum()) if (tm**2).sum()>0 else np.nan
        ev.append((n,int(np.bincount(s[mm]).argmax()),tn+r['dt'],r['et'],r['amp'],eamp,r['edge']))
    if show_events:
        for e in ev: print('  ev n=%d s%d tc=%.4f dt=%+.1f+-%.1f min amp=%.2f+-%.2f %s'%(e[0],e[1],e[2],(e[2]-T0-e[0]*P)*1440,(e[3] if e[3]==e[3] else np.nan)*1440,e[4],e[5],'EDGE' if e[6] else ''))
    good=[e for e in ev if not e[6] and e[3]==e[3] and e[4]>0.4 and e[4]/e[5]>4]
    print(' events covered %d, good %d in sectors %s'%(len(ev),len(good),sorted({e[1] for e in good})))
    out=dict(P=P,T0=T0,y=y,t=t,s=s,good=good)
    if len(good)>=2:
        ns=np.array([e[0] for e in good],float); tc=np.array([e[2] for e in good]); et=np.hypot(np.array([e[3] for e in good]),20/86400); w=1/et**2
        Am=np.vstack([np.ones_like(ns),ns]).T; cov=np.linalg.inv(Am.T@(Am*w[:,None])); c=cov@(Am.T@(w*tc)); res=(tc-Am@c)*1440
        chi2=(w*(res/1440)**2).sum(); dof=len(ns)-2
        print(' line: T0=%.5f P=%.7f+-%.7f rms=%.2f min chi2/dof=%.1f/%d'%(c[0],c[1],math.sqrt(cov[1,1])*max(1,math.sqrt(chi2/max(dof,1))),np.sqrt(np.mean(res**2)),chi2,dof))
        out.update(P=c[1],T0=c[0])
        Pg,e,om,Tp,cj=conj(tic); o=orbit(tic)
        for lab,Tc in cj.items(): print('   offset from Gaia conj %s: %+.4f cycles'%(lab,wrap((c[0]-Tc)/c[1]-0) if False else wrap(((c[0]+round((Tc-c[0])/c[1])*c[1])-Tc)/Pg)), end=';')
        print(' dP=%.2f sigma (Gaia eP %.6f)'%((c[1]-Pg)/math.hypot(float(o['period_error']),math.sqrt(cov[1,1])),float(o['period_error'])))
        # fold S/N
        ph=wrap((t-c[0])/c[1])*c[1]; inn=np.abs(ph)<0.3*T14; oo=(np.abs(ph)>T14)&(np.abs(ph)<3*T14)
        d=np.median(y[oo])-np.mean(y[inn]); print(' core depth %.2f ppt, fold S/N %.1f'%(d*1e3,d/(sig/math.sqrt(inn.sum()))))
    # full orbit fold
    ph=((t-out['T0'])/out['P'])%1; prof,c=binfold(ph,y*1e3,100); print(' full orbit 100 bins:',pr(prof))
    return out
if __name__=='__main__':
    tic=sys.argv[1]; kw={}
    for a in sys.argv[2:]:
        k,v=a.split('='); kw[k]=eval(v)
    run(tic,**kw)
