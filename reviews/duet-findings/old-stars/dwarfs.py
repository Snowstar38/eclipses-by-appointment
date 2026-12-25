"""The red dwarfs circling three old, metal-poor stars (R092, R3173, R367): the host's mass and age from its mean density (masses/companions, eclipses alone), brightness and colour on the tracks,
then the dwarf's mass from Gaia's K1 and its radius from its surface gravity (K1 and the eclipses, no host needed), against the solar-metallicity zero-age line used in masses/companions/relation.py.
Run from the repository root:  python3 reviews/duet-findings/old-stars/dwarfs.py > reviews/duet-findings/old-stars/dwarfs-output.txt   (writes dwarfs.csv; 20 s)"""
import os,numpy as np,pandas as pd,isofit as S;S.setup();H=S.H;C=pd.read_csv(os.path.join(H,'..','masses','companions','companions.csv')).set_index('row_id');A=pd.read_csv(os.path.join(H,'systems.csv')).set_index('row_id');g=np.random.default_rng(1);out=[]
RM=np.array([[.08,.0971],[.1,.1206],[.11,.1311],[.15,.1744],[.2,.2165],[.25,.2505],[.3,.2894],[.35,.3259],[.4,.3666],[.5,.4568],[.6,.5503],[.7,.6327],[.8,.7144]]);N=400000
for r in('R092','R3173','R367'):
    c,a=C.loc[r],A.loc[r];fe=np.nanmean([a.template_feh,a.gspphot_mh]);mh0=fe+.2*min(1,-fe);M=g.uniform(.7,1.3,N);t=g.uniform(.5,13.8,N);mh=g.normal(mh0,.3,N).clip(-1.5,.19);z=np.log10(.014)+mh;R,L,T=(10**i(np.column_stack([z,M,t])) for i in S.I)
    MG=4.74-2.5*np.log10(L)-S.bc(T);seen=a.G+5*np.log10(a.parallax_mas/100)-a.A_G;e=np.hypot(.05+.4*a.A_G,2.17*a.parallax_err/a.parallax_mas);rho=10**c.lrho/1.41
    for l,w in(('[M/H] from Gaia, %.2f +- 0.3'%mh0,1.),('solar [M/H]',0.)):
        x=((M/R**3/rho-1)/.06)**2+((MG-seen)/e)**2+((T-S.Tcol(a.bp_rp-a.A_G/1.9,fe))/130)**2*w
        if not w: x+=(mh/.07)**2-((mh-mh0)/.3)**2
        p=np.exp(-.5*np.where(np.isfinite(x),x,1e9)+.5*np.nanmin(x));k=g.choice(N,4000,p=p/p.sum());M1=M[k];f=1.0361e-7*(a.K1_gaia*(1+g.normal(0,.015,4000)))**3*c.P*(1-a_e**2)**1.5 if (a_e:={'R092':.042,'R3173':.035,'R367':.024}[r]) else 0
        m=np.full(4000,.4)
        for _ in range(60): m=(f*(M1+m)**2)**(1/3)
        R2=np.sqrt(6.6743e-8*m*1.98841e33/10**(c.lg+g.normal(0,c.lg_err,4000)))/6.957e10;q=R2/np.interp(m,RM[:,0],RM[:,1])-1;s=lambda v,d=3:f'{np.median(v):.{d}f} +- {np.std(v):.{d}f}'
        print(f'{r}, {l}: host {s(M1)} Msun, {s(t[k],1)} Gyr, {(t[k]>8).mean():.2f} over 8 Gyr{', least chi2 %.1f'%np.nanmin(x) if w else ''}; dwarf {s(m)} Msun, {s(R2)} Rsun, {100*np.median(q):+.1f} +- {100*np.std(q):.1f}% off the solar line')
        out.append(dict(row_id=r,metallicity='Gaia' if w else 'solar',M1=np.median(M1).round(3),M1_err=np.std(M1).round(3),age=np.median(t[k]).round(1),age_err=np.std(t[k]).round(1),M2=np.median(m).round(3),M2_err=np.std(m).round(3),R2=np.median(R2).round(3),R2_err=np.std(R2).round(3),off_line=np.median(q).round(3),off_err=np.std(q).round(3)))
pd.DataFrame(out).to_csv(os.path.join(H,'dwarfs.csv'),index=False,lineterminator='\n')
D=C[C.good&(C.dR.abs()<.25)].join(pd.read_csv(os.path.join(H,'kinematics.csv')).dropna(subset=['row_id']).set_index('row_id').tdd,how='inner');med=lambda x:(np.median(x),np.std([np.median(g.choice(x,len(x))) for _ in range(500)]),len(x));print('all weighed companions, radius off the solar line (hosts taken as solar):');[print('  %s: %+.3f +- %.3f (%d)'%(l,*med(D.dR[k].values))) for l,k in(('thin disc, tdd < 0.02',D.tdd<.02),('0.02-0.1',D.tdd.between(.02,.1)),('0.1-0.5',D.tdd.between(.1,.5)),('over 0.5',D.tdd>.5))]
