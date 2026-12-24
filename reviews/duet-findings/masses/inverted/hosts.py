"""The hosts of the rows sorted by sides.py: place in the Gaia colour-magnitude diagram, companion mass from K1, and what each side's eclipses are.
Reads sides.csv, fold.csv, the Gaia DR3 rows held in this folder and its neighbours; writes hosts.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/inverted/hosts.py > reviews/duet-findings/masses/inverted/hosts-output.txt"""
import os,numpy as np,pandas as pd
from scipy.optimize import brentq
from scipy.stats import fisher_exact
pd.set_option('display.width',250,'display.max_rows',500);H=os.path.dirname(os.path.abspath(__file__));F=os.path.join(H,'..','..');RT=os.path.join(F,'..','..')
D=pd.read_csv(os.path.join(H,'sides.csv')).merge(pd.read_csv(os.path.join(H,'fold.csv')),on='row_id',how='left')
C=pd.read_csv(os.path.join(RT,'catalogue','systems-table.csv')).set_index('row_id')
L=['masses/inverted/gaia-dr3.csv','masses/companions/gaia-dr3.csv','long-orbits/gaia-dr3-rows.csv','triples/k1-gaia-dr3.csv','masses/pulsators/gaia-hosts.csv']
g=pd.concat([pd.read_csv(os.path.join(F,f)) for f in L]).groupby('source_id').first()
s=D.row_id.map(C.gaia_dr3_source_id).astype('int64')
for a,b in dict(plx='parallax',ple='parallax_error',Gm='phot_g_mean_mag',bp='phot_bp_mean_mag',rp='phot_rp_mean_mag',Teff='teff_gspphot',logg='logg_gspphot',AG='ag_gspphot',Ebr='ebpminrp_gspphot',Tt='rv_template_teff',ruwe='ruwe').items(): D[a]=s.map(g[b]) if b in g else np.nan
D=D[D.plx>0].copy();D['MG']=D.Gm+5*np.log10(D.plx/100)-D.AG.fillna(0);c=D.bp-D.rp-D.Ebr.fillna(0);D['col']=c
T=D.Teff.fillna(D.Tt).fillna(5040/(.4929+.5092*c-.0353*c*c));D['T']=T;x=T-5772;bc=.06+6.731e-5*x-6.647e-8*x**2+2.859e-11*x**3-7.197e-15*x**4
D['R1']=np.sqrt(10**(-.4*(D.MG+bc-4.74)))*(5772/T)**2
# zero-age-to-mean main sequence M_G(colour), Pecaut & Mamajek's dwarf table (v2022)
ms=np.array([(-.12,-.1),(.0,1.0),(.2,1.8),(.4,2.5),(.6,3.35),(.7,3.95),(.784,4.4),(.823,4.6),(.9,5.0),(1.0,5.5),(1.14,6.05),(1.35,6.8),(1.6,7.4),(1.84,8.2),(2.2,9.3)])
D['above']=np.interp(c,ms[:,0],ms[:,1])-D.MG      # magnitudes over the main sequence
k=pd.read_csv(os.path.join(F,'triples','k1-test.csv')).set_index('row_id');D['K1']=D.K1.fillna(D.row_id.map(k.gaia_K1_kms));D['fm']=1.0361e-7*(1-D.e**2)**1.5*D.K1**3*D.P
D['cls']=np.where(D.R1>4,'giant',np.where(D.above>1.0,'evolved','dwarf'))
print('Side of the tabled eclipse by period');print(pd.crosstab(pd.cut(D.P,[0,4,8,16,32,64,1000]),D.side))
q=D[D.side!='?']
print('\nShare with the velocity star in front, by host and period (n)')
for a,b in((0,8),(8,16),(16,32),(32,64),(64,1000)):
    print(f'  {a}-{b} d: '+', '.join(f"{z} {(w.side=='B').sum()}/{len(w)}" for z,w in q[(q.P>a)&(q.P<=b)].groupby('cls')))
print('\nShare by magnitudes above the main sequence, circular orbits (e under 0.05 or 2 sigma)')
u=q[(q.e<.05)|(q.e<2*q.e_err)]
for a,b in((-9,0),(0,.5),(.5,.75),(.75,1.),(1,1.5),(1.5,2.5),(2.5,9)): w=u[(u.above>a)&(u.above<=b)];print(f'  {a:+.2f} to {b:+.2f}: {(w.side=="B").sum()}/{len(w)}')
B=D[D.side=='B'].copy();B['only']=(B.d_oth<3*B.null)&(B.d_oth<.25*B.d_tab)&(B.cover>.9)&(B.n_oth>=1)&(B.z>6);B['flip']=(B.d_oth-B.d_tab>3*np.hypot(B.null,B.null))&(B.d_oth>1.1*B.d_tab)&(B.n_oth>1)
t_=B[C.secondary_depth_ppt.reindex(B.row_id).isna().values&(B.n_oth>1)];ct=[[float(a) for a in str(q).split()] if q==q else [] for q in t_.ctl]      # no tabled second eclipse
ok=[len(v)==4 and z>6 and z>2*max(v) for z,v in zip(t_.z_oth,ct)];fa=[(v[i]>6)&(v[i]>2*max(v[:i]+v[i+1:])) for v in ct if len(v)==4 for i in range(4)]
print(f"\n{sum(ok)} of {len(ok)} side-B rows with no tabled second eclipse show one over 6 null scatters and twice the largest of the same search in 4 empty windows of the star; an empty window passes against the other three in {sum(fa)} of {len(fa)}: "+' '.join(f'{a} ({d:.1f} ppt)' for a,d,k in zip(t_.row_id,t_.d_oth,ok) if k))
o=B[B.only];z=o.esw/o.esw_err;print(f"{len(o)} rows eclipse only with the velocity star in front; Gaia's e sin w is negative (the stars closer at that conjunction) in {(o.esw<0).sum()}, by over 2 sigma in {(z<-2).sum()}; the others: "+', '.join(f'{a} {b:+.3f} +- {c:.3f} ({d}, {e:.0f} Rsun)' for a,b,c,d,e in zip(o.row_id[o.esw>=0],o.esw[o.esw>=0],o.esw_err[o.esw>=0],o.cls[o.esw>=0],o.R1[o.esw>=0])))
print(f"\n{len(B)} rows on side B; {B.flip.sum()} are deeper at the other conjunction in the QLP folds; {B.only.sum()} show no eclipse there (under 3 times the null scatter and a quarter of the tabled depth)")
D=D.merge(B[['row_id','only','flip']],on='row_id',how='left');D.round(4).to_csv(os.path.join(H,'hosts.csv'),index=False)
from scipy.optimize import least_squares
Z=np.load(os.path.join(H,'folds.npz'));print('\nOne-sided B rows: a trapezoid on each fold (flat = bottom over full length; a white dwarf going behind its host gives nearly 1), and the half-depth length over that of a central crossing')
W=[]
for r in B[B.only].itertuples():
    y=Z[r.row_id]*1e3;x=((np.arange(64)+.5)/64*2-1)*1.6;k=np.isfinite(y);x,y=x[k],y[k];dur=C.primary_duration_h.get(r.row_id);dur=float(dur) if dur==dur else 4.
    f=lambda p,x:p[0]+p[1]*x-p[2]*np.clip((p[3]/2-np.abs(x-p[4]))/np.maximum(p[5]*p[3]/2,1e-3),0,1);b=None
    for w in(.4,.8,1.2):
        for i in(.1,.5,.95):
            q=least_squares(lambda p:np.arctan((f(p,x)-y)/(3*np.median(np.abs(np.diff(y)))+.05)),[0,0,-np.min(y),w,0,i],bounds=([-20,-20,0,.1,-.4,.02],[20,20,1e3,3,.4,1]));b=q if b is None or q.cost<b.cost else b
    p=b.x;aR=4.2*(1.6*r.P**2/7.496)**(1/3);v=2*np.pi*aR/(r.P*24)*(1-r.esw)/np.sqrt(1-r.e**2);W.append((r.row_id,r.P,r.cls,r.e,p[2],p[3]*dur,1-p[5],p[3]*dur*(1-p[5]/2)/(2*r.R1/v)))
W=pd.DataFrame(W,columns=['row_id','P','cls','e','depth','T14_h','flat','over_central']);print(W.sort_values('flat',ascending=False).head(22).round(2).to_string(index=False));print('dwarf or evolved hosts with flat over 0.6:',', '.join(W.row_id[(W.flat>.6)&(W.cls!='giant')]) or 'none')
col=['row_id','tic','P','e','e_err','K1','fm','MG','col','above','T','R1','d_tab','null','n_tab','d_oth','n_oth','cls']
print('\nEclipse only with the velocity star in front, e under 0.25');print(B[B.only&(B.e<.25)][col].round(3).to_string())
print('\nSide B, near-circular, dwarf hosts, tabled eclipse deeper by 10% and 3 null scatters');v=B[(B.cls=='dwarf')&((B.e<.06)|(B.e<2*B.e_err))&(B.d_tab-B.d_oth>.1*B.d_tab)&(B.d_tab-B.d_oth>3*B.null)&(B.n_oth>1)];print(v[col].round(3).to_string())
