"""Gaia DR4's e and omega put on the eclipses' frame, for the rows of turning.csv where DR3 gives no e sin w.  dr4-orbits.csv: the house's DR4 two-body rows (one line per solution) with corr(e, omega) added.
Which star the deeper eclipse hides comes from DR4's periastron time carried to TESS on the eclipse period ('A' Gaia's primary, 'B' the other star); e sin w is then corrected with the e cos w that the
interval between the eclipses measures.  Writes dr4-frame.csv, which turning.py reads (P and phase in turning.csv do not depend on it).
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/dr4_frame.py > reviews/duet-findings/timing/orbits-turning/dr4-frame-output.txt"""
from turning import *
g=pd.read_csv(H+'dr4-orbits.csv',low_memory=False);g=g[(g.matches_eclipse.astype(str)=='True')&g.eccentricity_error.gt(0)&g.arg_periastron_error.gt(0)];g['rho']=g.corr_e_omega.fillna(0.)
print(g.solution_type.value_counts().to_string())
g['rank']=g.solution_type.map({'SB2':0,'SB1':1,'AstroSpectroSB1':2,'EclipsingSpectroSB1':3,'Orbital':4}).fillna(9)
o=pd.read_csv(H+'turning.csv').set_index('row_id');S1=pd.read_csv(H+'stars.csv').set_index('row_id').T0;S2=pd.read_csv(H+'../light-travel/sample.csv').drop_duplicates('row_id').set_index('row_id').T0;T0=pd.concat([S1,S2]);T0=T0[~T0.index.duplicated()]
R=[]
for r in g.sort_values('rank').drop_duplicates('row_id').itertuples():
    if r.row_id not in o.index: continue
    x=o.loc[r.row_id];e,w=r.eccentricity,np.radians(r.arg_periastron);se,sw=r.eccentricity_error,np.radians(r.arg_periastron_error)
    J=np.array([[np.cos(w),-e*np.sin(w)],[np.sin(w),e*np.cos(w)]]);V=J@np.array([[se**2,r.rho*se*sw],[r.rho*se*sw,sw**2]])@J.T
    ec,es=e*np.cos(w),e*np.sin(w)
    # time of the primary (star 1 behind, nu=pi/2-w) against the deep eclipse; 
    dA=((936.875+r.t_periastron+M(np.pi/2-w,e)/2/np.pi*x.P-T0[r.row_id])/x.P+.5)%1-.5;dB=((936.875+r.t_periastron+M(-np.pi/2-w,e)/2/np.pi*x.P-T0[r.row_id])/x.P+.5)%1-.5
    R.append(dict(row_id=r.row_id,type=r.solution_type,e4=e,e4_e=se,w4=r.arg_periastron,ec4=ec,ec4_e=V[0,0]**.5,es4=es,es4_e=V[1,1]**.5,cov=V[0,1],dA=dA,dB=dB,per=r.period_error/x.P*3000/x.P))
R=pd.DataFrame(R).set_index('row_id');R=R.join(o[['P','phase','es','es_len','slope','slope_e','pred','n','span','d_pri','d_sec']])
R['side']=np.where((R.dA.abs()<.08)&(R.dB.abs()>.15),'A',np.where((R.dB.abs()<.08)&(R.dA.abs()>.15),'B','?'))
s=np.where(R.side=='B',-1,1);R['es4s']=R.es4*s;R['ec4s']=R.ec4*s;R['covs']=R['cov']
R['ec_ecl']=[solve(p,x) for p,x in zip(R.phase,R.es4s)];R['zc']=(R.ec4s-R.ec_ecl)/np.hypot(R.ec4_e,.002)
R['esc']=R.es4s-R['cov']/(R.ec4_e**2+1e-6)*(R.ec4s-R.ec_ecl);R['esc_e']=np.sqrt((R.es4_e**2-R['cov']**2/(R.ec4_e**2+1e-6)).clip(lower=0))
R.round(6).to_csv(H+'dr4-frame.csv',lineterminator='\n')
if __name__=='__main__':
    print(R.side.value_counts().to_string(),'\nzc: rms(clip5)',R.zc[(R.side!='?')&(R.zc.abs()<5)].std(),'n>5',(R.zc.abs()>5).sum());print(R.loc['R2368'].to_string())
    q=R[(R.side!='?')&(R.esc_e<.05)&(R.esc.abs()>.05)&(R.slope_e<.4)];print(len(q),'new useful rows');print(q[['type','P','e4','e4_e','esc','esc_e','es_len','ec_ecl','zc','slope','slope_e','pred','side']].round(3).to_string())
