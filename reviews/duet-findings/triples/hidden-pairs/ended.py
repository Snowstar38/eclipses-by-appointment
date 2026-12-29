"""Eclipses of tight triples that end or grow, read at the same clock in every TESS sector from the full-frame cubes.
python3 ended.py say      depths from ended-light.npz (light in 10-minute bins) and the lost electrons a second, by sector -> ended.csv
python3 ended.py figure   ended.png
python3 ended.py fetch    cuts the light again from the cubes (../compact/psf.py) and writes ended-light.npz
The light is one star profile and a level fitted to 5 x 5 pixels; "lost" is the plain sum of the 3 x 3 pixels round the star less the darkest third of the cut-out, out of eclipse less in eclipse, so a wrong scale or a neighbour's light cannot hide an eclipse there."""
import os,sys,numpy as np,pandas as pd
D=os.path.dirname(os.path.abspath(__file__))+'/'
# row, TIC, ra, dec, period, epoch (BTJD), phase of the second eclipse, length in hours, outer period
S=[('R9427',384628841,255.63266548,-78.50975208,10.6639595,1671.38774,.518,4.2,221.2),('R9547',375356349,152.11534733,-43.92801464,13.3825383,2289.39931,.5617,5.25,224.7),
   ('R9113',284501194,110.4540317,-41.30219352,6.7566284,2206.44519,None,2.97,131.0),('R7310',366256144,None,None,16.6490041,2355.07828,.5311,4.32,381.3),
   ('R5722',142413020,None,None,16.3525295,2630.38197,.493,6.3,134.6),('R5754',339166307,None,None,18.7885746,2357.95727,.490,8.55,399.0)]
def sectors(Z,tic): return sorted(int(k.split('_')[1]) for k in Z if k.startswith(f'{tic}_') and k.endswith('_t'))
def near(t,P,T0,f): return ((t-T0)/P-f+.5)%1*P-.5*P
def one(t,y,s):
    """depth (in units of y) at each foretold passage of the sector, deepest within 5% of a turn (0.6 d at most), and the same search at quiet phases"""
    P,T0,f=s[4],s[5],s[6];w=min(max(s[7],2.),9.)/48*.8;sp=min(.05*P,.6)
    def deep(c):
        b=[];G=np.arange(c-sp,c+sp+1e-9,w/3)
        for x in G:
            k=abs(t-x)<w*.5;l=(t<x-1.6*w)&(t>x-4.5*w);q=(t>x+1.6*w)&(t<x+4.5*w)
            if k.sum()<3 or l.sum()<4 or q.sum()<4: continue
            b.append(((np.median(y[l])+np.median(y[q]))/2-np.median(y[k]),k))
        return max(b,key=lambda z:z[0]) if len(b)>=.7*len(G) else None
    O={}
    for nm,ph in(('main',0.),('second',f)):
        if ph is None: continue
        z=[deep(T0+(n+ph)*P) for n in np.arange(np.ceil((t[0]-T0)/P-ph),(t[-1]-T0)/P-ph)];z=[a for a in z if a]
        if z: O[nm]=(len(z),np.median([a[0] for a in z]))
    q=[deep(x) for x in np.arange(t[0]+1,t[-1]-1,.9) if min(abs(near(x,P,T0,p)) for p in([0.] if f is None else [0.,f]))>sp+.8];q=[a[0] for a in q if a]
    return O,(np.percentile(q,90) if len(q)>2 else np.nan)
def table():
    Z=dict(np.load(D+'ended-light.npz'));R=[]
    for s in S:
        for n in sectors(Z,s[1]):
            t,y,e=(Z[f'{s[1]}_{n}_{k}'].astype(float) for k in'tye');g=np.isfinite(t*y*e);t,y,e=t[g],y[g],e[g];O,q=one(t,y,s);L,ql=one(t,e,s)
            for nm in O: R.append((s[0],s[1],nm,n,round(2014.94+t.mean()/365.25,1),O[nm][0],100*O[nm][1],100*q,L[nm][1] if nm in L else np.nan,ql))
    return pd.DataFrame(R,columns='row tic eclipse sector year passages depth_pct quiet90_pct lost_e_s quiet90_e_s'.split()).round(2)
if __name__=='__main__':
    m=sys.argv[1]
    if m=='fetch':
        sys.path.insert(0,D+'../compact');import psf;O={}
        B=D+'../../../';H=pd.concat([pd.read_csv(f'{B}{x}/host-stars.csv',low_memory=False) for x in('2026-12-29-fainter-pairs','2026-12-28-more-hidden-pairs','2026-12-28-hidden-pairs')]).drop_duplicates('tic').set_index('tic')
        from tess_stars2px import tess_stars2px_function_entry as tp
        for s in S:
            ra,de=float(H.ra_deg[s[1]]),float(H.dec_deg[s[1]])
            for n in sorted(set(int(k) for k in tp(s[1],ra,de)[3] if 0<k<112)):
                try: t,y=psf.star(str(s[1]),n,ra,de,10)
                except Exception as x: print(s[0],n,repr(x)[:80]);continue
                z=psf.frames(str(s[1]),n,ra,de);c=z['c'].astype(float);ok=((z['q'].astype(int)&~4096)==0)&np.isfinite(c).all((0,1))&np.isfinite(z['t']);x0,y0=int(round(float(z['x']))),int(round(float(z['y'])));md=np.median(c[:,:,ok],2);a=(c[y0-1:y0+2,x0-1:x0+2].sum((0,1))-9*np.median(c[md<=np.percentile(md,33)],0))[ok];tt=z['t'][ok]
                e=np.interp(t,tt,a) if np.median(np.diff(tt))*1440>8 else np.array([a[abs(tt-u)<10/2880.].mean() if (abs(tt-u)<10/2880.).any() else np.nan for u in t])
                O.update({f'{s[1]}_{n}_t':t,f'{s[1]}_{n}_y':y.astype('f4'),f'{s[1]}_{n}_e':e.astype('f4')});print(s[0],n,len(t),flush=True)
        np.savez_compressed(D+'ended-light.npz',**O)
    if m=='say':
        Q=table();Q.to_csv(D+'ended.csv',index=False)
        for (r,e),g in Q.groupby(['row','eclipse'],sort=False):
            print(f'{r} {e}: '+'  '.join(f's{x.sector} {x.year}: {x.depth_pct:.1f}% (quiet {x.quiet90_pct:.1f}), {x.lost_e_s:.0f} e/s (quiet {x.quiet90_e_s:.0f})' for x in g.itertuples()))
    if m=='figure':
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        Z=dict(np.load(D+'ended-light.npz'));fig,A=plt.subplots(2,3,figsize=(15,11))
        for a,s in zip(A.flat,S):
            u=sectors(Z,s[1]);step={'R9427':.3,'R5722':.2,'R9547':.12,'R5754':.16}.get(s[0],.06)
            for i,n in enumerate(u):
                t,y=Z[f'{s[1]}_{n}_t'],Z[f'{s[1]}_{n}_y'].astype(float);f=s[6] or .5;h=near(t,s[4],s[5],0.);
                for c,col,off in((0.,'#2a6f97',0.),(f,'#c8553d',2.6)):
                    x=near(t,s[4],s[5],c);nn=np.round((t-s[5])/s[4]-c)
                    for k in np.unique(nn[abs(x)<1]):
                        j=(nn==k)&(abs(x)<1.);v=j&(abs(x)>s[7]/48*1.4)
                        if v.sum()<20: continue
                        b=np.polyfit(x[v],y[v],1);a.plot(x[j]+off,y[j]/np.polyval(b,x[j])-i*step,'.',ms=2.,color=col)
                a.text(3.75,1-i*step,f'{2014.94+t.mean()/365.25:.1f}',va='center',fontsize=9)
            a.set_ylim(1-len(u)*step,1+step*.6);a.set_xlim(-1.1,4.5);a.set_yticks([]);a.set_xticks([0,2.6]);a.set_xticklabels(['main eclipse','second eclipse' if s[6] else 'half a turn later']);a.set_title(f'{s[0]}: pair {s[4]:.2f} d, third star {s[8]:.0f} d',fontsize=11)
        fig.suptitle('Each row is one TESS sector, on one clock; each panel spans two days about each eclipse',fontsize=11);fig.tight_layout();fig.savefig(D+'ended.png',dpi=85)
