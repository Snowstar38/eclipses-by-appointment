"""One panel sheet per system, drawn from the files beside this script: host-stars.csv, events/events.csv, events/windows.csv.gz, events/ztf.csv.gz.
Left: every measured eclipse, shifted vertically and aligned on the adopted period. Right: timing residuals, then ZTF photometry or eclipse depths.
    python charts.py [tic ...]"""
from types import SimpleNamespace
import sys,numpy as np,pandas as pd,matplotlib; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H=Path(__file__).resolve().parent; BG,INK,DIM,MINT,GOLD,GRID="#0a1f30","#f5f7f1","#b4cad6","#66e2cf","#ffc16a","#284458"
AVERAGED={"350091928","324457861","421895694","355365534"}
plt.rcParams.update({"font.family":["DejaVu Sans"],"font.size":10,"text.color":INK,"axes.facecolor":BG,"figure.facecolor":BG,"axes.edgecolor":GRID,"axes.labelcolor":DIM,"xtick.color":DIM,"ytick.color":DIM})
def style(a,title):
    a.set_title(title,loc="left",fontsize=11,color=INK,weight="bold"); a.grid(color=GRID,lw=.6); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]
def draw(x):
    r,E,W,Z=x; P,T0=float(r.period_days),float(r.epoch_btjd); D=float(r.duration_h) if r.duration_h else 48.; f=plt.figure(figsize=(12,6.8)); g=f.add_gridspec(2,2,width_ratios=(1.25,1),left=.07,right=.98,top=.86,bottom=.13,hspace=.42,wspace=.17); a=f.add_subplot(g[:,0]); b=f.add_subplot(g[0,1]); c=f.add_subplot(g[1,1])
    f.text(.02,.945,f"{r.review_id}   TIC {r.tic}",fontsize=17,weight="bold"); f.text(.98,.945,f"{r.tier.upper()}  ·  {P:.4f} days",fontsize=12,color=MINT,ha="right",weight="bold")
    if r.tic in AVERAGED:
        W=W.assign(h=24*(W.btjd-T0-W.cycle*P)); st=max(D/8,.48)
        def mean(ax,w,title):
            j=np.floor(w.h/st+.5); q=w.groupby(j).agg(h=("h","mean"),y=("flux","median"),s=("flux","std"),n=("flux","size")); q=q[(q.n>=.3*q.n.max())&(q.h.abs()<max(3*D,14))]
            ax.errorbar(q.h,1e3*(q.y-1),1.25e3*q.s/q.n**.5,fmt="o",ms=4.5,color=MINT,lw=1); style(ax,f"{title} ({w.groupby(['sector','cycle']).ngroups} eclipses)"); ax.set_xlabel("Hours from mid-eclipse")
        mean(a,W,"Average of all covered epochs"); a.set_ylabel("Flux change (ppt)"); mean(b,W[W.cycle%2==1],"Odd cycles"); mean(c,W[W.cycle%2==0],"Even cycles")
        f.text(.02,.03,"TESS photometry from QLP. Each epoch is divided by a cubic fitted outside the eclipse, then all are averaged. Bars show the error of each average.",fontsize=9,color=DIM); f.savefig(H/"reports"/f"{r.tic}.png",dpi=92); plt.close(f); return
    else:
        K=[]
        for (kind,s,n),w in W.groupby(["kind","sector","cycle"],sort=False): K.append((kind!="reference",w.btjd.median(),kind,s,n,w))
        K.sort(key=lambda k:k[:2]); K=K[:14]; off=0; 
        for _,_,kind,s,n,w in reversed(K):
            e=E[(E.kind==kind)&(E.sector==s)&(E.cycle==n)].iloc[0]; h=24*(w.btjd-float(e.predicted_btjd)); y=1e3*(w.flux-1); lo,hi=np.percentile(y,1),np.percentile(y,99); m=(y>lo-.6*(hi-lo))&(y<hi+.6*(hi-lo)); off+=-min(lo,0)+.12*(hi-lo)
            a.plot(h[m],y[m]+off,".",ms=4,color=MINT if kind=="reference" else GOLD); a.text(1.0,off,f"S{s}, cycle {n:+d} ",transform=a.get_yaxis_transform(),ha="right",va="bottom",fontsize=8.5,color=DIM); off+=max(hi,0)+.1*(hi-lo)
        a.set_ylabel("Flux change (ppt), shifted per eclipse"); style(a,"Measured eclipses"+(" (gold: the opposite eclipse)" if any(k[0] for k in K) else ""))
        x=a.get_xlim(); a.set_xlim(x[0],x[1]+.17*(x[1]-x[0]))
    a.set_xlabel("Hours from the time on the adopted period")
    u=E[E.used=="1"]; style(b,"Time minus the adopted period (hours)")
    for kind,co in(("reference",MINT),("other",GOLD)):
        v=u[u.kind==kind]
        if len(v): b.errorbar(v.btjd.astype(float),24*(v.btjd.astype(float)-v.predicted_btjd.astype(float)),24*v.err_d.astype(float),fmt="o",ms=6,color=co,lw=1.2)
    if len(u): y=24*(u.btjd.astype(float)-u.predicted_btjd.astype(float)).abs().max(); y=max(1.5*y,.5); b.set_ylim(-y,y)
    else: b.text(.5,.5,"No single eclipse is timed",transform=b.transAxes,ha="center",color=DIM)
    b.axhline(0,color=DIM,lw=.8); b.set_xlabel("BTJD"); b.margins(x=.15); b.ticklabel_format(useOffset=False,style="plain")
    if Z is not None and len(Z):
        h=24*((Z.btjd-T0+P/2)%P-P/2); L=max(3*D,30); m=h.abs()<L; k=(h.abs()<L)
        for ft,mk in(("zg","o"),("zr","s"),("zi","^")): q=k&(Z.filtercode==ft); c.plot(h[q],Z.dm[q],mk,ms=4,mfc="none" if ft!="zg" else GOLD,mec=GOLD,label=ft[1]+" band") if q.sum() else None
        lo,hi=np.nanpercentile(Z.dm[k],[.3,99.7]); c.set_ylim(hi+.3*(hi-lo),lo-.3*(hi-lo)); c.legend(frameon=False,labelcolor=DIM,fontsize=8.5,ncols=3,loc="lower right",borderpad=0); style(c,"ZTF magnitude change at the same phase"); c.set_xlabel("Hours from mid-eclipse")
    else:
        v=E[(E.snr.astype(float)>=4)&(E.depth_ppt.astype(float)<950)]; style(c,"Depth of each eclipse (ppt)")
        for kind,co in(("reference",MINT),("other",GOLD)): q=v[v.kind==kind]; c.plot(q.predicted_btjd.astype(float),q.depth_ppt.astype(float),"o",ms=6,color=co)
        c.set_ylim(0,max(1.35*v.depth_ppt.astype(float).max() if len(v) else 1,.5)); c.set_xlabel("BTJD"); c.margins(x=.15); c.ticklabel_format(useOffset=False,style="plain",axis="x")
    f.text(.02,.03,"TESS photometry from QLP, or from TESScut pixels where QLP has none. Each eclipse is divided by a straight line through its shoulders.",fontsize=9,color=DIM); f.savefig(H/"reports"/f"{r.tic}.png",dpi=92); plt.close(f)
def jobs(only=()):
    rd=lambda p,**k:pd.read_csv(H/p,keep_default_na=False,**k); R=rd("host-stars.csv",dtype=str); E=rd("events/events.csv",dtype=str).astype({"sector":int,"cycle":int}); W=pd.read_csv(H/"events/windows.csv.gz",dtype={"tic":str}); Z=pd.read_csv(H/"events/ztf.csv.gz",dtype={"tic":str})
    E,W,Z=(dict(list(q.groupby("tic"))) for q in(E,W,Z)); return [(SimpleNamespace(**r._asdict()),E[r.tic],W[r.tic],Z.get(r.tic)) for r in R.itertuples() if not only or r.tic in only]
if __name__=="__main__":
    J=jobs(set(sys.argv[1:]))
    with ProcessPoolExecutor(10) as ex: list(ex.map(draw,J,chunksize=4))
    print("charts",len(J))
