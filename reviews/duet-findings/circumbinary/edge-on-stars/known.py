"""Which of the 107 new eclipsers other lists already hold: the house's screen of December 31, 2026 (VSX's own search, Prsa+2022, IJspeert+2021/2024, Kostov+2025; Earthshine) written into new-eclipsers.csv as the column known_as.   python3 known.py > known-output.txt"""
import os,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/'
E={176828796:'eclipsing: TZ For, 75.6675 d',357358259:'eclipsing: ZZ Boo, 4.9918 d',373693175:'planet: HAT-P-36 b, 1.327 d',178010808:'eclipsing: ASASSN-V J073305.27-042320.4, 0.8257 d',322717016:'eclipsing: NSVS 2291070, 3.6808 d',347470755:'eclipsing: Gaia DR3, 1.7742 d',4735737:'eclipsing, suspected: NSV 5489',126843446:'eclipsing: IJspeert+2024',452860649:'eclipsing: IJspeert+2024',159208074:'eclipsing: IJspeert+2024',378583954:'eclipsing: IJspeert+2024'}
for k,v in((1037076578,'VAR'),(255342505,'VAR'),(266735957,'ROT'),(294690473,'ROT'),(331702240,'ROT'),(47383216,'ROT'),(66493187,'ROT'),(393495956,'RS'),(434692078,'YSO')): E[k]='variable of another kind: '+v
d=pd.read_csv(H+'new-eclipsers.csv');d['known_as']=d.tic.map(E);
for t,P,T,n,e in((452860649,65.9533,2870.8045,'2027-02-17 04:25',.01),(448200955,27.33205,1619.7433,'2027-01-02 02:42',.002)): d['next_utc']=d.next_utc.astype(object);d.loc[d.tic==t,['period','epoch_btjd','next_utc','next_err_d']]=[P,T,n,e]      # their own slow eclipses; the quick ones are a neighbour's (triples/two-pairs/t452860649, t448200955.py)
d.loc[d.tic==178010808,['period','epoch_btjd','next_utc','next_err_d']]=[68.982,1512.687,'2027-01-04 12:00',.9]      # triples/t178010808
for r in pd.read_csv(H+'repeats.csv').drop_duplicates('tic').itertuples(): d.loc[d.tic==r.tic,['period','epoch_btjd','next_utc','next_err_d']]=[r.period,r.epoch,r.next_utc,max(.02,round(20*r.period_error,2))]      # repeats.py
d.to_csv(H+'new-eclipsers.csv',index=False)
g=d.known_as.fillna('in no list').str.split(':').str[0].str.split(',').str[0];print(pd.crosstab(d.kind,g).to_string());assert d.known_as.notna().sum()==len(E)==20
q=d[(d.kind=="Gaia's orbit")&d.known_as.isna()].sort_values('g');print('brightest on Gaia\'s dates and in no list:',[(int(a),b,c) for a,b,c in zip(q.tic[:6],q.g[:6],q.gaia_period[:6])])
