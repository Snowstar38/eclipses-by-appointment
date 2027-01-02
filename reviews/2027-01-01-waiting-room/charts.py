"""One chart per system from host-stars.csv and curves/windows.csv.gz beside this script: all eclipses folded (left) and up to seven of them one by one (right).
    python charts.py [tic ...]"""
import sys,numpy as np,pandas as pd,matplotlib; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H=Path(__file__).resolve().parent; BG,INK,DIM,MINT,GOLD,GRID="#0a1f30","#f5f7f1","#b4cad6","#66e2cf","#ffc16a","#284458"
plt.rcParams.update({"font.family":["DejaVu Sans"],"font.size":10,"text.color":INK,"axes.facecolor":BG,"figure.facecolor":BG,"axes.edgecolor":GRID,"axes.labelcolor":DIM,"xtick.color":DIM,"ytick.color":DIM})
def draw(x):
    r,w=x; f,(a,b)=plt.subplots(1,2,figsize=(11,5.2),gridspec_kw=dict(left=.07,right=.985,top=.82,bottom=.14,wspace=.16)); d=float(r.depth_ppt); T=float(r.duration_h)
    f.text(.02,.925,f"{r.review_id}   TIC {r.tic}",fontsize=16,weight="bold"); f.text(.985,.925,f"{r.tier.upper()}  ·  every {float(r.period_days):.5g} days, {T:.3g} hours long",fontsize=11,color=MINT,ha="right",weight="bold")
    for p,t in((a,"All covered eclipses together"),(b,"One by one (shifted)")): p.set_title(t,loc="left",fontsize=10.5,weight="bold"); p.grid(color=GRID,lw=.6); p.tick_params(length=0); [s.set_visible(False) for s in p.spines.values()]; p.set_xlabel("Hours from mid-eclipse")
    G=[(k,g.sort_values("hours")) for k,g in w.groupby(["cycle","sector"])]; q=[(g.flux_change_ppt[abs(g.hours)>.6*T].std() if (abs(g.hours)>.6*T).sum()>3 else 9e9,len(g)) for _,g in G]; best=sorted(range(len(G)),key=lambda i:q[i][0]/np.sqrt(q[i][1]))[:7]; lim=max(3*min(v[0] for v in q),.5*d)
    for i,(_,g) in enumerate(G):
        if q[i][0]<=lim: a.plot(g.hours,g.flux_change_ppt,".",color=MINT,ms=3,alpha=.5)
    u=pd.concat([G[i][1] for i in range(len(G)) if q[i][0]<=lim]); e=np.linspace(u.hours.min(),u.hours.max(),41); m=u[["hours","flux_change_ppt"]].groupby(pd.cut(u.hours,e),observed=True).median(); a.plot(m.hours,m.flux_change_ppt,color=GOLD,lw=1.6); lo,hi=np.percentile(u.flux_change_ppt,[.5,99.5]); s=.12*(hi-lo); a.set_ylim(min(lo,-1.1*d)-s,hi+s); a.set_ylabel("Flux change (ppt)")
    q2=[np.percentile(G[i][1].flux_change_ppt,[1,99]) for i in best]; st=max(.9*d,.55*np.median([h-l for l,h in q2]))
    for j,i in enumerate(sorted(best)): (k,sec),g=G[i]; l,h=np.percentile(g.flux_change_ppt,[1,99]); b.plot(g.hours,g.flux_change_ppt.clip(min(l-d,-1.5*d),h+d)-st*j,".-",color=MINT if j%2==0 else GOLD,ms=3.5,lw=.7); b.text(.995,-st*j+.12*st,f"sector {sec}",transform=b.get_yaxis_transform(),ha="right",va="bottom",fontsize=7.5,color=DIM)
    f.text(.02,.02,"TESS photometry (QLP, or raw pixels where QLP has none), "+("slow wave removed with a smooth curve" if (w.baseline=="curve").any() else "straight baseline"),fontsize=8.5,color=DIM); f.savefig(H/"reports"/f"{r.tic}.png",dpi=80); plt.close(f)
if __name__=="__main__":
    (H/"reports").mkdir(exist_ok=True); R=pd.read_csv(H/"host-stars.csv",dtype=str,keep_default_na=False); W=dict(list(pd.read_csv(H/"curves/windows.csv.gz",dtype={"tic":str}).groupby("tic"))); J=[(r,W[r.tic]) for r in R.itertuples(index=False,name=None) for r in [pd.Series(r,index=R.columns)] if not sys.argv[1:] or r.tic in sys.argv[1:]]
    with ProcessPoolExecutor(6) as ex: list(ex.map(draw,J,chunksize=4))
    print("charts",len(J))
