"""DESI DR1's velocities of the catalogue's own stars, set on their eclipse clocks: K of the star seen, against Gaia's where Gaia has one, and the companion's mass.
The clock is infrared/neo-clock.csv's; e, omega and which star is behind at the tabled eclipse from masses/inverted/sides.csv where Gaia has an orbit, else a round orbit; Gaia's mean velocity counts as one more point, good to 0.35 K.
After epochs.py.  Run from the repository root:  python3 reviews/duet-findings/spectra/catalogue.py > reviews/duet-findings/spectra/catalogue-output.txt"""
import numpy as np,pandas as pd,os,sys
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H);from orbit import shape
E=pd.read_parquet(os.path.expanduser('~/.cache/duet-desi/epochs-cal.parquet'));c=pd.read_csv(H+'../../../catalogue/systems-table.csv');m=E.merge(c[['row_id','tic','gaia_dr3_source_id','primary_depth_ppt','secondary_depth_ppt']],left_on='source_id',right_on='gaia_dr3_source_id');m=m[(m.vrad_err<2)&(m.fiberstatus==0)&m.vcal.notna()]
n=pd.read_csv(H+'../infrared/neo-clock.csv').drop_duplicates('row_id').set_index('row_id')[['P','T0']];s=pd.read_csv(H+'../masses/inverted/sides.csv').drop_duplicates('row_id').set_index('row_id');out=[]
for r,q in m.groupby('row_id'):
    q=q.sort_values('t');d=dict(row_id=r,tic=q.tic.iloc[0],visits=len(q),btjd=' '.join('%.2f'%x for x in q.t),velocity=' '.join('%.1f'%x for x in q.vcal),teff=q.teff.mean(),logg=q.logg.mean(),feh=q.feh.mean(),gaia_mean_rv=q.radial_velocity.iloc[0])
    if r in n.index:
        P,t0=n.loc[r];e=w=0.;Kg=np.nan;side=''
        if r in s.index:
            e,w,Kg,side,ee=s.loc[r,['e','w','K1','side','e_err']]
            if not np.isfinite(w) or e<2*ee: e=w=0.
        a=(-1 if side=='B' else 1)*np.pi/2-np.radians(w);A=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(a/2));x=shape(q.t,P,t0-P*(A-e*np.sin(A))/2/np.pi,e,w);x=np.asarray(x);v=q.vcal.values;se=np.hypot(q.zerr.values,1.3);g=d['gaia_mean_rv'];K=30.
        for _ in range(40):
            M=np.c_[np.ones(len(v)),x]/se[:,None];b=v/se
            if np.isfinite(g): z=np.hypot(.35*abs(K),2);M=np.r_[M,[[1/z,0]]];b=np.r_[b,g/z]
            C=np.linalg.pinv(M.T@M);y=C@M.T@b;K=y[1]
        ch=((M@y-b)**2).sum();M1=np.interp(d['teff'],[3950,4600,5000,5300,5700,6000,6250,6500],[.62,.72,.8,.88,.98,1.08,1.18,1.3]);f=1.0361e-7*abs(K)**3*P*(1-e*e)**1.5;M2=.5
        for _ in range(90): M2=(f*(M1+M2)**2)**(1/3)
        ok=len(q)>1 and C[1,1]**.5<4 and ch<6 and abs(K)>3*C[1,1]**.5;d.update(period=P,phases=' '.join('%.2f'%z for z in((q.t.values-t0)/P)%1),e_used=e,K=K,K_error=C[1,1]**.5,chi2=ch,K_gaia=Kg,M1_from_teff=M1,M2=M2 if ok else np.nan)
    out.append(d)
O=pd.DataFrame(out);O.round(3).to_csv(H+'catalogue-velocities.csv',index=False);print(len(O),'rows of the catalogue have DESI velocities,',O.visits.sum(),'in all')
k=O[(O.K_error<4)&(O.visits>1)];g=k[k.K_gaia.notna()];print('\nweighed by both:');print(g[['row_id','period','e_used','K','K_error','K_gaia','chi2']].round(2).to_string(index=False));print('median ratio DESI/Gaia %.2f'%(g.K/g.K_gaia).median())
x=k[k.K_gaia.isna()];print('\nno K from Gaia in this repository:');print(x[['row_id','period','e_used','visits','K','K_error','chi2','M1_from_teff','M2']].round(2).to_string(index=False))
print('\npoor in metals:');print(O[O.feh<-.75][['row_id','teff','logg','feh','gaia_mean_rv','velocity']].round(2).to_string(index=False))
