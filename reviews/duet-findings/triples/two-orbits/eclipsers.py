"""The two-orbit stars whose inner pair eclipses, one row a star, with what its clock says of Gaia's second orbit -> eclipsers.csv, eclipsers-output.txt
WAVE: folds at Gaia's period that are a tide's or a spot's wave and no eclipse, set aside by eye.   python3 reviews/duet-findings/triples/two-orbits/eclipsers.py   (from the repository root)"""
import numpy as np,pandas as pd,clocks as C,partners as R
WAVE=[186848920,441492130,278818119,298808701,457217028,140912613,431518745,190821745,312151800,66131146,280965566,302756150,101227550,259592256,256749610,429206462,424886328,150388753,142072032,137143669,1689953,265126416,434479378,78850579,80130762,13205944,300901488,25828001,238720619,452534554,45921837,451728083,101102301,975565,385251525,178823687,115404077,320835949,148515754,31927353,107858073,407113316,195425374,417543305,138294841,437952405,44309656,252132473,454586140,354923727,456303421,284883911,319185391,429910180,154817111,320131980,255567700,99709515,50194275,271163096,325781594,193880097,257005623,71568790,233689243,103347835,42388562,51997280,169417419,219883680,233853398]
if __name__=='__main__':
    x=C.pairs().set_index('tic');s=R.stars();w=pd.read_csv(C.H+'weigh.csv').set_index('tic');c=pd.read_csv('catalogue/systems-table.csv',dtype=str);c['tic']=pd.to_numeric(c.tic);c=c.drop_duplicates('tic').set_index('tic')
    e=x[~x.index.isin(WAVE)];o=s.loc[e.index,['source_id','solution_type','ra','dec','g','period','period2','period2_error','eccentricity2','semi_amplitude_primary','semi_amplitude_primary2','m1','m2','m3','significance']].copy();o['row']=c.row_id.reindex(o.index);o['P']=e.P;o['T0']=e['T0'];o['depth']=e.d;o['hours']=e['T'];o['depth2']=e.B_d;o['eclipses']=e['same']
    o=o.join(w[['n','swing','due','straight','asis_0','flat','flat_50','tilt','share','share_fit']]);k=(o.n-3).clip(lower=1);o['explained']=1-(o.flat-k).clip(lower=0)/(o.straight-k)
    def verdict(r):
        if not r.due>4: return 'not judged'
        if r.straight-r.flat>15 and r.flat_50-r.flat>10 and r.explained>.5: return 'follows'
        if r.straight<3*max(r.n,5) and r.asis_0-r.straight>100 and r.swing>15 and r.straight<=r.flat: return 'steady'
        return 'open'
    o['clock']=o.apply(verdict,axis=1);o=o.sort_values('P');o.round(6).to_csv(C.H+'eclipsers.csv');L=[];say=lambda *a:(print(*a),L.append(' '.join(map(str,a))))
    say(len(s),'stars with a TIC number;',len(pd.read_parquet(C.W+'best.parquet')),'searched;',len(x),'fold on Gaia\'s inner period,',len(x)-len(o),'of them waves;',len(o),'eclipse:',o.solution_type.value_counts().to_dict());say('in the catalogue already:',o.row.notna().sum(),'; new to it:',o.row.isna().sum(),'; brighter than G 10:',int((o.row.isna()&(o.g<10)).sum()))
    q=o[o.period2.notna()];d=(q.P/q.period-1);say('eclipse period over Gaia\'s: median',round(d.median()*1e6,1),'ppm')
    say('clocks against the second orbit:',q.clock.value_counts().to_dict())
    say('follow:\n'+q[q.clock=='follows'].sort_values('period2')[['g','row','P','period2','n','swing','straight','flat','flat_50','explained','m3']].round(2).to_string());say('steady where Gaia asks for a swing:\n'+q[q.clock=='steady'].sort_values('period2')[['g','row','P','period2','eccentricity2','significance','n','swing','straight','asis_0','flat','tilt']].round(2).to_string());say('open:\n'+q[q.clock=='open'].sort_values('period2')[['g','row','P','period2','n','swing','straight','flat','flat_50','tilt']].round(2).to_string())
    # do the two orbits share a plane?  the pairs that eclipse are edge-on; if the wide orbits are too, their mass functions run higher than those of like stars that don't eclipse
    a=s[s.period2.notna()&(s.period2>60)&(s.period2/s.period>8)].copy();a['f2']=1.0361e-7*a.semi_amplitude_primary2**3*a.period2*(1-a.eccentricity2**2)**1.5;b=a[~a.index.isin(x.index)&a.index.isin(pd.read_parquet(C.W+'best.parquet').index)];z=[]
    for t,r in a[a.index.isin(o.index)].iterrows():
        m=b[(abs(np.log(b.period/r.period))<.3)&(abs(np.log(b.period2/r.period2))<.4)&(abs(b.m1-r.m1)<.3)&(b.solution_type==r.solution_type)]
        if len(m)>=4: z.append(((m.f2<r.f2).mean(),np.log(r.f2/m.f2.median()),r.period))
    z=np.array(z);say(f'mass function of the wide orbit among {len(z)} eclipsing pairs against like stars that do not eclipse: mean rank {z[:,0].mean():.3f} +- {.2887/len(z)**.5:.3f} (0.5 if unrelated), median ratio {np.exp(np.median(z[:,1])):.2f}')
    open(C.H+'eclipsers-output.txt','w').write('\n'.join(L)+'\n')
