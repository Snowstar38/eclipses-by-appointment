"""Own quick refit: high-pass with a short running median, box search near the Gaia period, per-event local-baseline depths."""
import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b03')
import lc, numpy as np, json, csv
from numpy.lib.stride_tricks import sliding_window_view

def hipass(t,f,s,g,win_d):
    y=np.full(len(f),np.nan)
    cad=np.median(np.diff(t))
    k=int(round(win_d/cad))|1
    for sid in np.unique(s*100+g):
        i=np.where(s*100+g==sid)[0]
        if len(i)<k+2: 
            y[i]=f[i]/np.median(f[i])-1; continue
        h=k//2
        x=f[i]; pad=np.concatenate([x[h:0:-1],x,x[-2:-h-2:-1]])
        y[i]=x/np.median(sliding_window_view(pad,k),axis=1)-1
    return y

def box(t,y,periods,durs):
    sig=lc.mad(y); best=(-1,)
    n=len(y); tot=y.sum()
    for P in periods:
        nb=int(np.clip(round(P/(durs[0]/4)),40,6000))
        idx=((t/P)%1*nb).astype(int)%nb
        sm=np.bincount(idx,y,nb); c=np.bincount(idx,minlength=nb).astype(float)
        cs=np.concatenate([[0],np.cumsum(np.tile(sm,2))]); cc=np.concatenate([[0],np.cumsum(np.tile(c,2))])
        for d in durs:
            w=max(1,int(round(d/P*nb)))
            S=cs[w:w+nb]-cs[:nb]; C=cc[w:w+nb]-cc[:nb]
            ok=(C>=3)
            with np.errstate(all='ignore'):
                dep=(tot-S)/(n-C)-S/C; snr=dep/(sig*np.sqrt(1/C+1/(n-C)))
            snr[~ok]=-1
            j=int(np.argmax(snr))
            if snr[j]>best[0]: best=(float(snr[j]),float(P),float(((j+w/2)/nb)%1*P),d,float(dep[j]))
    return best

def orbit_row(tic):
    with open(lc.ROOT/'orbits'/'orbit-inputs.csv',encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if r['tic']==tic: return r

def SLmod():
    import importlib.util
    sys.argv=['x', str(lc.ROOT), '/home/user/work/agent_out/b03']
    spec=importlib.util.spec_from_file_location('second_look','/home/user/work/scripts/second_look.py')
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def tie(tic, P, T0, depth, T14_d, fin=0.3, win_d=0.5, sectors=None, clip=0.08, sec_phase=None, verbose=True):
    SL=SLmod()
    t,f,s,g=lc.load(tic)
    if sectors is not None:
        m=np.isin(s,sectors); t,f,s,g=t[m],f[m],s[m],g[m]
    # mask eclipses when high-passing
    ph=lc.wrap((t-T0)/P)*P
    mask=np.abs(ph)<0.75*T14_d
    if sec_phase is not None:
        mask|=np.abs(lc.wrap((t-T0)/P-sec_phase)*P)<0.75*T14_d
    seg=s*100+g
    cad=np.median(np.diff(t)); k=int(round(win_d/cad))|1
    y=f/SL.running_median(f,seg,k,mask)-1
    ok=np.abs(y)<clip
    t,y,s=t[ok],y[ok],s[ok]
    sig=lc.mad(y[np.abs(lc.wrap((t-T0)/P)*P)>T14_d])
    ev=SL.time_events(t,y,s,sig,P,T0,depth,T14_d,fin)
    lf=SL.linfit(ev)
    orow=orbit_row(tic)
    out=dict(sig_ppt=sig*1e3, n_cov=len(ev), n_good=sum(e['good'] for e in ev))
    if verbose:
        print(tic,'sig %.2f ppt; covered %d good %d'%(sig*1e3,len(ev),out['n_good']))
        for e in ev:
            print('   n=%4d s%3d tc=%.4f et=%.1fmin amp=%.2f+-%.2f good=%s'%(e['n'],e['sector'],e['tc'],(e['et'] or np.nan)*1440,e['amp'],e['eamp'],e['good']))
    if lf:
        Pn=lf['P']; T0n=lf['T0']+round((np.median(t)-lf['T0'])/Pn)*Pn
        oc=SL.orbit_check(orow,Pn,T0n,lf['eT'])
        Pg=float(orow['period']); ePg=float(orow['period_error'])
        out.update(P=Pn,eP=lf['eP'],T0=T0n,rms_min=lf['rms_min'],chi2=lf['chi2'],dof=lf['dof'],nsec=lf['nsec'],dP_sigma=(Pn-Pg)/np.hypot(ePg,lf['eP']),orbit=oc)
        if verbose:
            print('   line P=%.7f+-%.7f T0=%.5f rms %.2f min chi2/dof %.1f/%d nsec %d'%(Pn,lf['eP'],T0n,lf['rms_min'],lf['chi2'],lf['dof'],lf['nsec']))
            print('   dP %.2f sigma; conj %s dphi %+.4f (err %.4f, z %.2f); other %+.4f; Gaia pred secondary %.3f+-%.3f; e=%.3f w=%.0f'%(out['dP_sigma'],oc['conj'],oc['dphi'],oc['sig_phase'],oc['z_phase'],oc['other_dphi'],oc['pred_sec'],oc['sig_sec'],oc['e'],oc['omega_deg']))
    # fold S/N of depth
    ph=lc.wrap((t-out.get('T0',T0))/out.get('P',P))*out.get('P',P)
    inn=np.abs(ph)<0.3*T14_d; outm=(np.abs(ph)>T14_d)&(np.abs(ph)<4*T14_d)
    d=np.median(y[outm])-np.mean(y[inn]); out['fold_depth_ppt']=d*1e3; out['fold_snr']=d/(sig/np.sqrt(inn.sum()))
    if verbose: print('   fold core depth %.2f ppt S/N %.0f (n_in %d)'%(d*1e3,out['fold_snr'],inn.sum()))
    return out, (t,y,s)
