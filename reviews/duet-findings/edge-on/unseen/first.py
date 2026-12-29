"""Stars that Gaia DR4 says should eclipse and that no TESS light to sector 98 shows eclipsing: read on Gaia's dates in the full-frame images of sectors 99-111.  The list of stars and dates (first-dates.csv) was written before a frame was opened.
python3 reviews/duet-findings/edge-on/unseen/first.py    (3 min)   -> first.csv, first-output.txt"""
from common import *
SEEN={151373528,370134617,300949637,449116077,166227231,111244026,309821779,303914165,187022552,96844936,13957664,19916511,380999422};BAD={(309821779,99),(309821779,100),(303914165,104),(151373528,110),(370134617,103),(96844936,104),(19916511,111)}   # read by eye; BAD: a sector where the star's brightest dip is scattered light or cut by a gap
KNOWN={370134617:'skydex (minimumnz), Chopard-Vilhem',449116077:'R3784',300949637:'R3847',309821779:'R3848',166227231:'long-appointments review, not counted',96844936:'A53',187022552:'R5461, for its pair; the crossing is new'}
if __name__=='__main__':
    o=pd.read_csv(F+'edge-on/outcomes.csv.gz',dtype={'source_id':str});m=o.merge(orbits(),on=['source_id','solution_type'],suffixes=('','_e'));m=m[(m.outcome=='none')&(m.solution_type!='OrbitalAlternative')&(m.pe>.25)&~m.catalogued&(m.cov1<.9)];T,Q=looks(m.tic,m.ra,m.dec);O=[];L=[];say=lambda *x:(print(*x),L.append(' '.join(map(str,x))))
    for y in m.itertuples():
        es=y.eccentricity*np.sin(np.deg2rad(y.arg_periastron))
        for c in 'ab':
            t0=getattr(y,f'conj_{c}_btjd');n0=int((4040-t0)/y.period)
            for n in range(n0,n0+int(360/y.period)+3):
                x=t0+n*y.period;g=np.hypot(width(y.significance)*y.period,n*y.period_error)
                for s in Q[T==y.tic]:
                    if s<NEW or s not in S: continue
                    p,q=S[s];ins=max(0,min(q,x+g)-max(p,x-g))/2/g
                    if ins>.4 and g<5: O.append((y.tic,y.source_id,c,int(s),x,g,(es>0)==(c=='a'),y.period,y.eccentricity,y.m2_dark,y.pe*(1-y.cov1)/(1-y.pe*y.cov1),y.ra,y.dec))
    w=pd.DataFrame(O,columns='tic gaia_dr4 conj sector due due_err nearer P eccentricity m2_dark chance ra dec'.split());w.round(dict(due=2,due_err=2,P=4,chance=3,ra=5,dec=5)).to_csv(H+'first-dates.csv',index=False)
    R=cubes([(int(r.tic),int(r.sector),r.ra,r.dec) for r in w.drop_duplicates(['tic','sector']).itertuples()],'first-cubes.pkl');g_=np.random.default_rng(1);E=0.;Z=[]
    for t,q in w[w.nearer].groupby('tic'):      # what the tilts foretell for the nearer conjunction, on dates with light
        p=1.
        for r in q.itertuples():
            if (t,r.sector) in R: u=R[(t,r.sector)];tt=u[0][np.isfinite(u[1])];p*=1-np.mean([(abs(tt-x)<.06).sum()>=2 for x in g_.normal(size=400)*r.due_err*.8+r.due])
        E+=(1-p)*q.chance.iloc[0]*.9
    for (t,s),r in R.items():
        if t not in SEEN or (t,s) in BAD: continue
        d=dips(*clean(*r,9.),9.)
        for x,dd,sn in d:
            q=w[(w.tic==t)&(w.sector==s)];z=(x-q.due)/q.due_err;i=z.abs().idxmin()
            if dd>.01 and abs(z[i])<2 and(t!=187022552 or dd>.05): Z.append((t,q.gaia_dr4[i],q.P[i],q.eccentricity[i],q.m2_dark[i],'partner in front' if q.conj[i]=='a' else 'partner behind',q.nearer[i],s,x,dd,q.due[i],q.due_err[i],z[i],place(t,s,x,9.)))
    z=pd.DataFrame(Z,columns='tic gaia_dr4 P eccentricity m2_dark kind nearer sector btjd depth due due_err off_sigma offset_px'.split()).sort_values('btjd');b=z.groupby(['tic','sector','kind']).depth.transform('max');z=z[(z.depth>.3*b)&(z.offset_px.fillna(0)<.6)].sort_values(['tic','btjd']).round(dict(P=4,eccentricity=3,btjd=2,depth=4,due=2,due_err=2,off_sigma=2,offset_px=2));z['known']=z.tic.map(KNOWN).fillna('');z.to_csv(H+'first.csv',index=False)
    say(w.tic.nunique(),'stars,',len(R),'star-sectors read; seen for the first time:',z.tic.nunique(),', at the nearer conjunction',z[z.nearer].tic.nunique(),'where the tilts foretell',round(E,1));say('in no list at hand:',z[z.known==''].tic.nunique());say('off the date, sigma: rms',round(np.sqrt((z.off_sigma**2).mean()),2));say(z.drop(columns='gaia_dr4').to_string(index=False));open(H+'first-output.txt','w').write('\n'.join(L)+'\n')
