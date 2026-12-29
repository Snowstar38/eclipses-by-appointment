"""The 2,586 stars of Gaia DR4 whose velocities hold two orbits (SB1SB1, SB2SB1) or an orbit and a drift (SB1TrendSB1, SB2TrendSB1) -> sample.pkl, sample.parquet, stars.csv in $EDGE and $GP.
Needs the house's sb1sb1.csv and sb1-multi-siblings.csv in $TWO.   python3 reviews/duet-findings/triples/two-orbits/sample.py, then ../../faint-giants/pairs/tic.py, then this again, ../../edge-on/fetch.py and search.py"""
import os,numpy as np,pandas as pd
W=os.path.expanduser(os.environ['EDGE']);os.makedirs(W,exist_ok=True);T=os.environ['TWO']+'/'
d=pd.concat([pd.read_csv(T+f,dtype={'source_id':str}) for f in('sb1sb1.csv','sb1-multi-siblings.csv')],ignore_index=True);d=d.rename(columns=dict(phot_g_mean_mag='g'));d=d[d.ra.notna()]
MG=d.g+5*np.log10(d.parallax.clip(lower=.05))-10;c=d.bp_rp.fillna(1.).clip(-.2,3.5);Te=np.interp(c,[-.2,0,.4,.6,.82,1.1,1.5,2,2.6,3.5],[13000,9700,7000,6300,5770,5000,4200,3700,3300,2900]);BC=np.interp(c,[-.2,0,.8,1.1,1.5,2,2.6,3.5],[-.9,-.1,.07,-.05,-.3,-.7,-1.3,-2.2])
d['R']=np.sqrt(10**((4.74-MG-BC)/2.5))*(5772/Te)**2;d['M']=np.where((MG>3)|(c<.6),np.interp(MG,[-1,1,2.5,3.5,4.7,6,7.5,9,11],[3.5,2.2,1.6,1.3,1,.8,.65,.5,.3]),1.3)
P=d.period;a=4.208*P**(2/3)*(1.5*d.M)**(1/3);d.loc[~(d.R>0),'R']=2.;d['aR']=a/d.R;d['dur']=(P/np.pi*(d.R*1.35)/a*24).fillna(6).clip(1,60);d['sP']=np.maximum(d.period_error,2e-6*P)
d.to_pickle(W+'sample.pkl');d.drop(columns=['ra','dec']).to_parquet(W+'sample.parquet');
if os.path.exists(W+'tic.csv'):
    t=pd.read_csv(W+'tic.csv',dtype={'source_id':str});t=t[['source_id','tic','Tmag','rad','Teff']].merge(d[['source_id','ra','dec']],on='source_id');t.to_csv(W+'tic.csv',index=False)   # second run: adds the places
print(len(d),d.source_id.nunique(),d.groupby('solution_type').size().to_dict(),d[['g','R','M','aR','dur','period']].describe().round(2))
