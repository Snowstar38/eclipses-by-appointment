"""Check every retained clock against independent local polynomial event fits to the staged curves."""
from screen import *
from collections import defaultdict
import functools

# Remove the failed segments and clearly identified excursions recorded by the second-look reviewers.
bad={
 '1989681813':[27,67], '207581780':[99,100,101,102], '1340608':[99],
 '300394159':[99,100], '10666171':[25], '139675071':[33], '258340407':[26,53]
}
cuts={
 '88846309':[(3217.6,3217.9)], '156878282':[(3509.86,3510.06)],
 '30684040':[(3856.5,3857.3),(3869.4,3870.4)],
 '32445737':[(3856.5,3857.4)],
 '138054549':[(3611.1,3612.5),(3624.2,3625.6)],
 '327350030':[(3611.1,3612.5),(3624.2,3625.6)]
}
profiles={
 # Primary T14 in hours, flat fraction. Followed by optional secondary phase, T14, flat fraction.
 '88846309':(5,.05),'301891357':(6.6,.48,.372,6.5,.52),
 '67300566':(1.3,.05),'97987137':(5.5,.55),
 '156878282':(4.8,.65,.282,4.6,.60),
 '372102262':(23.52,.786,.394,23.52,.786),
 '30684040':(2.5,.05,.5025,2.5,.05),
 '259151170':(4,.25,.298,4,.35),
 '258976854':(4,.05,.603,3.2,.35),
 '44410350':(13,.77,.418,22,.76),
 '359321688':(1.8,.05),'1340608':(2.4,.05),
 '152086766':(2.2,.05,.500,2.2,.05),'239208882':(4,.15,.3466,3.8,.18),
 '456771841':(6.4,.1,.501,6,.15),
 '32445737':(8,.56),'1989681813':(8.5,.39,.5185,8.6,.64),
 '300394159':(13.8,.6),'2211590':(3.,.08),
 '235043865':(1.2,.05,.504,1.2,.05),
 '90640204':(14.4,.5,.4575,15.,.5),
 '64925609':(10,.20),'250297978':(4,.12,.5171,4,.14),
 '191851104':(12,.05),'43112423':(9,.10),
 '91775881':(8.6,.74,.5,8.6,.7)
}
def curve(t):
    with np.load(A/'curves'/(Q[t]['batch']+'.npz')) as z:
        u,y,s=[z[t+'_'+k].astype(float) for k in 'tfs']
    keep=np.isfinite(u+y)&~np.isin(s,bad.get(t,[]))
    for a,b in cuts.get(t,[]):keep&=(u<a)|(u>b)
    if t=='152086766':
        keep&=abs(wrap((u-3193.14769)/6.3322008))*6.3322008>.15
    u,y,s=u[keep],y[keep],s[keep]
    if t=='90640204':
        # Follow the batch 07 diagnosis and remove the 0.567366 d contaminant sector by sector.
        phase=(u-4067.60076)/17.3547384
        outside=(np.minimum(abs(wrap(phase)),abs(wrap(phase-.4575)))*17.3547384>.5)
        a=2*np.pi*u[:,None]/.567366*np.arange(1,9)
        design=np.column_stack((np.ones(len(u)),np.sin(a),np.cos(a)))
        for sector in np.unique(s):
            inside=s==sector
            fit=inside&outside
            coef=np.linalg.lstsq(design[fit],y[fit],rcond=None)[0]
            y[inside]-=design[inside,1:]@coef[1:]
    if t=='1340608':
        h=np.loadtxt(HERE/'ffi-1340608.csv',delimiter=',',skiprows=1)
        u=np.r_[u,h[:,0]];y=np.r_[y,h[:,1]/np.median(h[:,1])];s=np.r_[s,np.full(len(h),99)]
    return u,y,s

def fit(x,y,h,flat,order=2,margin=.34,free=False):
    # x is hours from an expected center. All fits use local relative units in ppt.
    cad=float(np.median(np.diff(x)))
    y=(1-y/np.median(y))*1000
    c=np.arange(order+1)
    trend=(x[:,None]/h)**c
    U=np.linalg.qr(trend,mode='reduced')[0]
    res=y-U@(U.T@y)
    ref=np.linspace(-margin*h,margin*h,79)
    durations=np.array([h]) if not free else np.linspace(.68*h,1.35*h,17)
    def templates(hh):
        return np.clip((.5*hh-np.abs(x[None,:]-ref[:,None]))/(.5*hh*(1-flat)),0,1)
    best=None
    for hh in durations:
        m=templates(hh)
        m-=m@U@U.T
        norm=np.maximum((m*m).sum(axis=1),1e-12)
        dep=m@res/norm
        chi=np.sum((res[None,:]-dep[:,None]*m)**2,axis=1)
        ix=int(np.argmin(chi))
        if best is None or chi[ix]<best[0]:best=(chi[ix],dep,chi,ix,hh,norm)
    val,dep,chi,j,hh,norm=best
    rms=math.sqrt(val/max(1,len(y)-order-3))
    err=rms/np.sqrt(norm)
    depth=dep[j]
    edge=j in (0,len(ref)-1)
    dt=ref[j]; et=h
    if not edge:
        a,b,c=chi[j-1:j+2]
        q=a-2*b+c
        if q>1e-18:
            dt+=.5*(a-c)/q*(ref[1]-ref[0])
            et=math.sqrt(2*rms*rms/q)*(ref[1]-ref[0])
    return dict(shift_h=dt,time_error_min=max(.5,et*60),depth_ppt=depth,depth_err_ppt=err[j],width_h=hh,
                fixed_depth=dep[len(ref)//2],fixed_err=err[len(ref)//2],edge=edge,cadence_min=60*cad)

def check(t):
    b=base(t)
    T,P,h=b['T0'],b['P'],b['T14_h']
    if t=='90640204':T,P=4067.60076,17.3547384
    a=Z[t];m=M[t]
    flat=max(.05,1-a['fin']) if b['source']=='staged' else m.get('fin',.2)
    sec=b['secondary_phase']
    sec0=(m.get('secondary') or {}) if b['source']=='second-look' else (a.get('secondary_fit') or {})
    h,f,sp,h2,f2=profiles.get(t,(h,flat,sec,sec0.get('T14_h',h),.3)) if len(profiles.get(t,()))!=2 else (*profiles[t],None,h,.3)
    alt=alternative(t)
    if alt:
        sp,h2,f2=alt['phase'],alt['T14_h'],alt.get('fin',.3)
    u,y,s=curve(t)
    out=[]
    for k,ph,h0,f0 in [('primary',0.,h,f),('secondary',sp,h2,f2)]:
        if ph is None:continue
        for n in np.unique(np.rint((u-T)/P-ph).astype(int)):
            tc=T+(n+ph)*P
            x=(u-tc)*24
            win=min(.22*P*24,2.1*h0)
            use=abs(x)<win
            if use.sum()<10:continue
            sec=int(np.bincount(s[use].astype(int)).argmax())
            h1=h0
            if t=='1340608':h1={62:1.8,89:2.4,99:3.0}.get(sec,h1)
            z=x[use];r=y[use]
            cad=float(np.median(np.diff(z)))
            left=sum(z<-.52*h1);right=sum(z>.52*h1)
            core=sum(abs(z)<.5*h1)
            if core<max(2,.35*h1/cad) or left+right<6:continue
            partial=(min(left,right)<2 or core<.65*h1/cad)
            order=1 if partial or t=='1340608' else 2
            if partial and t=='1340608':order=0
            q=fit(z,r,h1,f0,order,free=(t=='1340608'))
            snr=q['depth_ppt']/max(q['depth_err_ppt'],1e-10)
            covered=not partial
            accept=(snr>=3 and not q['edge'] and q['time_error_min']<12*h1 and covered)
            out.append(dict(tic=t,kind=k,n=n,sector=sec,btjd=tc+q['shift_h']/24,snr=snr,good=int(accept),partial=int(partial),**q))
    return out

if __name__=='__main__':
    rows=[]
    for i,t in enumerate(targets):
        here=check(t)
        e={(t,k):[r for r in here if r['kind']==k] for k in ('primary','secondary')}
        for k in ('primary','secondary'):
            accepted=select(t,e,k)
            for r in e[t,k]:
                r.update(used_for_clock=int(r in accepted and t in redo and (k=='primary' or t in small)))
        rows.extend(here)
        if i%50==0:print(i,len(rows),flush=True)
    write('events.csv',rows)
