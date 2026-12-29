"""The stars that the reviews left out for want of a repeat and that second_looks_rows.py finds again, less those that already had a period: where the light goes missing, how many sectors show it, next dates.  -> second-looks-uncounted-new.csv
python3 reviews/duet-findings/edge-on/second_looks_uncounted_table.py > reviews/duet-findings/edge-on/second-looks-uncounted-new-output.txt   (after second_looks_rows.py uncounted)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'unseen',H];import warnings;warnings.filterwarnings('ignore')
from common import *;H=os.path.dirname(os.path.abspath(__file__))+'/';from datetime import datetime,timedelta
day=lambda t:(datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d %Hh')
BAD={133486339:'failed an earlier test',347514379:'scattered light',89588747:'shallow',397278580:'a 1.1365-d pair, whose eclipses fall on any beat',149860798:'two more dips fit no period'}
d=pd.read_csv(H+'second-looks-uncounted.csv')
tw=set(pd.read_csv(H+'../host-table/single-eclipse-refined.csv').tic)-set(BAD);d=d[d.P.notna()&d.known_P.isna()&~d.tic.isin(tw)].copy();g=pd.concat([pd.read_csv(H+f'../../{b}/excluded.csv',dtype={'gaia_dr4':str},low_memory=False)[['tic','gaia_dr4','outcome','earlier_flags','other_variable_listing']].assign(review=b) for b in('2026-12-23-long-appointments','2026-12-25-edge-on-appointments','2026-12-26-wide-appointments')]).drop_duplicates('tic');d=d.merge(g,on='tic',how='left')
import re;O=[]
for r in d.itertuples():
    m=re.match(r'sector (\d+), ([\d.]+)',str(r.new_images));px=np.nan
    if m:
        try: px=place(r.tic,int(m[1]),float(m[2]),r.length_h)
        except Exception: pass
    seen=2+(bool(m) and not r.where.endswith(m[1] if m else '~'));last=float(m[2]) if m else max(r.t0,r.t2);k=round((last-min(r.t0,r.t2))/r.P);P=(last-min(r.t0,r.t2))/k;c=last+np.ceil((4404.5-last)/P)*P
    O.append((r.tic,r.gaia_dr4,round(r.g,2),P,.08*r.length_h/24/k,last,r.depth,r.length_h,seen,k,r.gaia_period,r.gaia_period_error,px*21,r.outcome,r.earlier_flags,r.other_variable_listing,'left out: '+BAD[r.tic] if r.tic in BAD else 'propose',day(c),day(c+P)))
o=pd.DataFrame(O,columns='tic gaia_dr4 g P P_err epoch depth length_h eclipses laps gaia_period gaia_period_error offset_arcsec review_outcome earlier_flags other_listing verdict next then'.split()).sort_values('P');o.round(dict(P=5,P_err=5,epoch=4,depth=4,length_h=2,offset_arcsec=1)).to_csv(H+'second-looks-uncounted-new.csv',index=False,lineterminator='\n');q=o[o.verdict=='propose']
pd.set_option('display.width',250);print(len(q),'new periods,',round(q.P.min(),1),'to',round(q.P.max(),1),'d; over 100 d',(q.P>100).sum(),'; no earlier flag',q.earlier_flags.isna().sum(),'; lost light off the star (arcsec): median',q.offset_arcsec.median(),'largest',q.offset_arcsec.max(),'of',q.offset_arcsec.notna().sum());print(o.drop(columns=['gaia_dr4','other_listing']).round(3).to_string(index=False))
