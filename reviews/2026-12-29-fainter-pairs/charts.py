"""One panel sheet per system, drawn from the files beside this script: host-stars.csv, curves/folds.csv.gz, curves/clock-points.csv, curves/clock-curves.csv.gz.
Left: all sectors folded on the eclipse period. Top right: the eclipse in up to six sectors. Bottom right: the eclipse clock, minutes early or late, with the swing Gaia's orbit predicts.
    python charts.py [tic ...]"""
import sys,numpy as np,pandas as pd,matplotlib; from pathlib import Path; from types import SimpleNamespace; from concurrent.futures import ProcessPoolExecutor
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H=Path(__file__).resolve().parent; BG,INK,DIM,MINT,GOLD,GRID="#0a1f30","#f5f7f1","#b4cad6","#66e2cf","#ffc16a","#284458"
plt.rcParams.update({"font.family":["DejaVu Sans"],"font.size":10,"text.color":INK,"axes.facecolor":BG,"figure.facecolor":BG,"axes.edgecolor":GRID,"axes.labelcolor":DIM,"xtick.color":DIM,"ytick.color":DIM})
def style(a,title):
    a.set_title(title,loc="left",fontsize=10.5,color=INK,weight="bold"); a.grid(color=GRID,lw=.6); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]
def draw(x):
    r,F,T,C=x; f=plt.figure(figsize=(11,5.6)); g=f.add_gridspec(2,2,width_ratios=(1.35,1),left=.07,right=.985,top=.84,bottom=.13,hspace=.62,wspace=.17); a=f.add_subplot(g[:,0]); b=f.add_subplot(g[0,1]); c=f.add_subplot(g[1,1])
    f.text(.02,.93,f"{r.review_id}   TIC {r.tic}",fontsize=16,weight="bold"); f.text(.985,.93,f"{r.tier.upper()}  ·  {float(r.period_days):.5g}-day pair, "+(f"{float(r.dr4_period_days):.4g}-day Gaia orbit" if r.dr4_period_days else "wide companion of unknown period"),fontsize=11,color=MINT,ha="right",weight="bold")
    o=F[F["view"]=="orbit"]; a.plot(o.x,o.flux_change_ppt,"-",color=MINT,lw=1.2); a.plot(o.x,o.flux_change_ppt,".",color=MINT,ms=4); a.set_xlim(-.25,.75); a.set_xlabel("Phase of the eclipse period"); a.set_ylabel("Flux change (ppt)"); style(a,"All sectors folded, slow changes removed")
    e=F[F["view"]=="eclipse"]; S=sorted(set(e.sector)); d=max(float(r.depth_ppt),1e-3)
    for i,s in enumerate(S): q=e[e.sector==s]; b.plot(q.x,q.flux_change_ppt-.35*d*i,".-",color=MINT if i%2==0 else GOLD,ms=4,lw=.8); b.text(1.0,q.flux_change_ppt.iloc[-3:].median()-.35*d*i,f"S{s} ",transform=b.get_yaxis_transform(),ha="right",va="bottom",fontsize=7.5,color=DIM)
    b.set_xlabel("Hours from mid-eclipse",labelpad=1); style(b,"The eclipse, sector by sector"+(" (shifted)" if len(S)>1 else ""))
    if T is not None and len(T):
        k=float(r.clock_swing_ratio) if r.clock_swing_ratio else 0
        if r.clock in("moves","fits"): c.plot(C.btjd,k*C.predicted_shift_min,color=GOLD,lw=1.2); t=f"Eclipse clock (min): Gaia's orbit times {k:.2f}"
        elif r.clock=="bends": k=1; c.plot(C.btjd,C.predicted_shift_min,color=GOLD,lw=1.2); t="Eclipse clock (min); line: a steady pull"
        elif r.clock=="no orbit": C=pd.DataFrame(dict(btjd=[T.btjd.min(),T.btjd.max()],predicted_shift_min=[0.,0.])); c.axhline(0,color=DIM,lw=.8,ls="--"); t="Eclipse clock (min); Gaia gives no orbit"
        else: c.plot(C.btjd,C.predicted_shift_min,color=DIM,lw=.8,ls="--"); t="Eclipse clock (min); dashed: Gaia's orbit"
        c.errorbar(T.btjd,T.shift_min,T.err_min,fmt="o",ms=4,color=MINT,lw=1); lo,hi=(T.shift_min-T.err_min).min(),(T.shift_min+T.err_min).max(); p=C.predicted_shift_min*(k if r.clock in("moves","fits") else 1); lo,hi=min(np.percentile(T.shift_min-T.err_min,3),p.min()),max(np.percentile(T.shift_min+T.err_min,97),p.max()); m=.12*(hi-lo)+.2; c.set_ylim(lo-m,hi+m); c.set_xlabel("BTJD"); style(c,t)
    else: c.text(.5,.5,"Too few eclipses to time",transform=c.transAxes,ha="center",color=DIM); c.set_xticks([]); c.set_yticks([]); style(c,"Eclipse clock")
    f.text(.02,.025,f"TESS photometry ({r.light_curves}, 30-minute bins)",fontsize=8.5,color=DIM); f.savefig(H/"reports"/f"{r.tic}.png",dpi=80); plt.close(f)
def jobs(only=()):
    rd=lambda p,**k:pd.read_csv(H/p,**k); R=pd.read_csv(H/"host-stars.csv",dtype=str,keep_default_na=False); G=[dict(list(rd("curves/"+p,dtype={"tic":str}).groupby("tic"))) for p in("folds.csv.gz","clock-points.csv","clock-curves.csv.gz")]
    return [(SimpleNamespace(**r._asdict()),G[0][r.tic],G[1].get(r.tic),G[2].get(r.tic)) for r in R.itertuples() if not only or r.tic in only]
if __name__=="__main__":
    (H/"reports").mkdir(exist_ok=True); J=jobs(set(sys.argv[1:]))
    with ProcessPoolExecutor(10) as ex: list(ex.map(draw,J,chunksize=4))
    print("charts",len(J))
