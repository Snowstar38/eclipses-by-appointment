"""R1863 and R003, the two lobe-filling pairs whose clocks bend (clocks.csv): a steady period change, or a third body's light travel? A line plus a parabola, a line plus a circular orbit (P3 stepped 300-6,000 d) and
a line plus an eccentric one (e to 0.8), each with the errors as they stand and the 0.5-min floor; sector shifts with errors under 4 min. The mass function follows from the half-amplitude.
Run from the repository root:  python3 reviews/duet-findings/masses/donors/clock_shapes.py > reviews/duet-findings/masses/donors/clock-shapes-output.txt"""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));z=pd.read_csv(os.path.join(H,'clocks.csv'));z=z[z.err_min<4]
def ch(A,y,e): c=np.linalg.lstsq(A/e[:,None],y/e,rcond=None)[0];return float((((y-A@c)/e)**2).sum()),c
for r,m12 in(('R1863',2.4),('R003',2.3)):
    q=z[z.row_id==r];t=q.btjd.values;y=q.shift_min.values;e=np.hypot(q.err_min,.5).values;u=(t-t.mean())/1000;L=np.column_stack([np.ones(len(t)),u]);a=ch(L,y,e)[0];b=ch(np.column_stack([L,u*u]),y,e)[0];n=len(t)
    print(f'{r}: {n} sectors, BTJD {t.min():.0f}-{t.max():.0f}; line chi2 {a:.1f} for {n-2}, parabola {b:.1f} for {n-3}');G=[];ell=[]
    for P in np.r_[np.arange(300,2000,20),np.arange(2000,6001,100)]:
        w=2*np.pi*t/P;c2,c=ch(np.column_stack([L,np.sin(w),np.cos(w)]),y,e);G.append((P,c2,np.hypot(*c[2:])))
        best=(1e9,)
        for ec in(.2,.4,.6,.75):
            for p in np.arange(0,1,.04):
                M=w-2*np.pi*p;E=M+ec*np.sin(M)
                for _ in range(12): E=E-(E-ec*np.sin(E)-M)/(1-ec*np.cos(E))
                x=ch(np.column_stack([L,np.cos(E)-ec,np.sqrt(1-ec*ec)*np.sin(E)]),y,e)
                if x[0]<best[0]: best=(x[0],ec,p,float(np.hypot(*x[1][2:])))
        ell.append((P,)+best)
    G=np.array(G);i=G[:,1].argmin();sc=max(1,G[i,1]/(n-5));ok=G[G[:,1]<G[i,1]+4*sc];fm=lambda A,P:(A/8.3168)**3/(P/365.25)**2
    m3=lambda f:next(m for m in np.arange(.02,50,.01) if m**3/(m+m12)**2>=f)
    print(f'  circular: best P3 {G[i,0]:.0f} d chi2 {G[i,1]:.1f} for {n-5}, half-amplitude {G[i,2]:.1f} min, f(m) {fm(G[i,2],G[i,0]):.4f}, m3 sin i at least {m3(fm(G[i,2],G[i,0])):.2f} Msun for a {m12} Msun pair; within 4 (scaled): {ok[:,0].min():.0f}-{ok[:,0].max():.0f} d')
    print('  best chi2 by range of P3: '+'; '.join(f'{lo}-{hi} d {G[(G[:,0]>=lo)&(G[:,0]<=hi),1].min():.1f}' for lo,hi in((300,800),(800,1200),(1200,1600),(1600,2200),(2200,3000),(3000,6000))))
    j=min(ell,key=lambda x:x[1]);print(f'  eccentric: best P3 {j[0]:.0f} d e {j[2]} chi2 {j[1]:.1f} for {n-7}, a sin i {j[4]:.1f} min')
