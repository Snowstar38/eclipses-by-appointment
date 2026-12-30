"""wanted-periods.csv (ZTF, NEOWISE, SPHEREx, TESS) beside the house's periods for the same stars from ASAS-SN, ZTF and Gaia photometry (reviews/2026-12-30-second-dates/periods.csv): two searches made apart.  R4754 is left out: the house took its value from here.
python3 reviews/duet-findings/spherex/wanted_check.py > reviews/duet-findings/spherex/wanted-check-output.txt"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';a=pd.read_csv(H+'wanted-periods.csv');b=pd.read_csv(H+'../../2026-12-30-second-dates/periods.csv');w=pd.read_csv(H+'wanted.csv').set_index('row_id');k=a.row_id=='R5051';a.loc[k,['period_d','period_err_d']]=w.loc['R5051',['P','P_err']].values   # this folder's own value, before ASAS-SN's
m=a[a.row_id!='R4754'].merge(b,left_on='row_id',right_on='review_id',suffixes=('','_house'))
m['diff']=m.period_d-m.period_d_house;m['sig']=m['diff']/np.hypot(m.period_err_d,m.period_err_d_house);m['gaia_off']=m.gaia_dr4_period_d-m.period_d_house;m['late_2027_h']=m['diff']*np.round((4400-m.t0_btjd)/m.period_d)*24
print(m[['row_id','period_d','period_err_d','period_d_house','period_err_d_house','diff','sig','gaia_off','late_2027_h','status','decision']].round(5).to_string(index=False))
print(f"{len(m)} stars in both; {(m.sig.abs()<3).sum()} agree within 3 joint errors; middle difference {m['diff'].abs().median():.5f} d, against {m.gaia_off.abs().median():.4f} d for Gaia's own periods")
print('only here:',' '.join(a.row_id[~a.row_id.isin(b.review_id)]));print('only there:',' '.join(b.review_id[~b.review_id.isin(a.row_id)]))
