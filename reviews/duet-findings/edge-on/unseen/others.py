"""Stars of ../eclipsers.csv that have shown one kind of eclipse only: Gaia's orbit names the kind and dates the other, and the full-frame images of sectors 99-111, in no earlier search, are read on those dates.
python3 reviews/duet-findings/edge-on/unseen/others.py    (4 min; from the repository root)   -> others.csv, others-output.txt, forecast.csv
SEEN lists the dips that eye and pixels keep; DOUBT those on a slope."""
from common import *
from datetime import datetime,timedelta
SEEN={61643156,77744645,140613908,144652959,283270571,283994276,293246044,432067346,443549970,13474232,34362014,53790199,72513007,100776118,118830635,120281155,149812566,170590763,241600678,319538392,328321923,341179881,345204300,371840569,392753678,439458546};DOUBT={362833205,359690406}
BAD={(120281155,104),(144652959,105),(170590763,106),(170590763,108),(341179881,102)}      # scattered light in the same star's other sectors
ZTF={242344935:(2522.74,.20,'2522.74 2814.84'),290165539:(2532.61,.18,'2532.61 2826.78'),344946074:(1493.66,.21,'1493.66 2138.78 2783.83'),283741340:(2874.72,.13,'2874.72 3583.84'),116102051:(1286.87,.18,'1286.87')}   # nights in ZTF DR23 (ztf.py)
day=lambda t:(datetime(2014,12,8,12)+timedelta(days=float(t))).strftime('%Y-%m-%d')
def plan():
    a=pd.read_csv(F+'edge-on/eclipsers.csv',dtype={'gaia_dr4':str});m=a.merge(orbits(),left_on=['gaia_dr4','solution_type'],right_on=['source_id','solution_type'],how='left',suffixes=('','_e'))
    m=m[(m.place!='off the star')&(m.pe>.03)&(m.solution_type!='OrbitalAlternative')&(m.kind!='one of each')&m.second_depth.isna()].copy();one=m.kind=='one';m['PP'],m['eP']=np.where(one,m.gaia_period,m.P),np.where(one,m.gaia_period_error,m.P_err)
    for c in 'ab': n=np.round((m.epoch_btjd-m[f'conj_{c}_btjd'])/m.PP);m['d'+c]=m.epoch_btjd-m[f'conj_{c}_btjd']-n*m.PP;m['s'+c]=np.hypot(width(m.significance)*m.PP,abs(n)*m.eP)
    A,B=abs(m.da)<2.5*m.sa,abs(m.db)<2.5*m.sb;m['w']=np.where(A&~B,'a',np.where(B&~A,'b','?'));m['es']=m.eccentricity*np.sin(np.deg2rad(m.arg_periastron));m['gap']=np.where(m.w=='b',m.conj_a_btjd-m.conj_b_btjd,m.conj_b_btjd-m.conj_a_btjd);return m[m.w!='?'].drop_duplicates('tic').set_index('tic')
if __name__=='__main__':
    m=plan();L=[];say=lambda *x:(print(*x),L.append(' '.join(map(str,x))));no=set();D=qlp(m.reset_index()[['tic','ra','dec']],'others-qlp.pkl');T,Q=looks(m.index,m.ra,m.dec);O={}
    for t,y in m.iterrows():
        tt=np.concatenate([v[0] for v in D[t].values()]) if t in D else np.array([]);bs=width(y.significance)*y.PP;cv=[]
        for x in np.linspace(-1.5,1.5,31): cv.append(any((abs(tt-c)<.1).any() for n in range(-int(3000/y.PP)-1,int(3000/y.PP)+2) for c in[y.epoch_btjd+y.gap+n*y.PP+x*np.hypot(bs,abs(n)*y.eP)] if 1300<c<4050))
        w=[(int(s),y.epoch_btjd+y.gap+n*y.PP,np.hypot(bs,abs(n)*y.eP)) for s in Q[T==t] if s>=NEW and s in S for n in range(-2,int(3500/y.PP)+3)];O[t]=(np.mean(cv),[(s,c,g) for s,c,g in w if c+1.5*g>S[s][0] and c-1.5*g<S[s][1]])
    m['cov']=[O[t][0] for t in m.index];ok=m['cov']>.8;a,b=m[(m.w=='a')&ok],m[(m.w=='b')&ok]
    say('one kind of eclipse seen:',len(m),'| the other date was watched too in',ok.sum(),': partner in front seen',len(a),', nearer then for',(a.es>0).sum(),'; partner behind seen',len(b),', nearer then for',(b.es<0).sum())
    u=[t for t in m.index if m['cov'][t]<.8 and O[t][1]];J=[(int(t),s,m.ra[t],m.dec[t]) for t in u for s in sorted({x[0] for x in O[t][1]})];R=cubes(J,'others-cubes.pkl');say('other date never watched before sector 99 and due since:',len(u),'stars,',len(J),'star-sectors read:',len(R));Z=[]
    for (t,s),r in R.items():
        y=m.loc[t];d=dips(*clean(*r,y.hours),y.hours)
        for s1,c,g in O[t][1]:
            if s1!=s or (t,s) in BAD: continue
            z=[x for x in d if abs(x[0]-c)<3.5*g and abs(((x[0]-y.epoch_btjd)/y.PP+.5)%1-.5)*y.PP>.4]
            if z and t in SEEN|DOUBT: x=max([v for v in z if abs(v[0]-c)<1.9*g] or z,key=lambda x:x[1]);Z.append((t,y.gaia_dr4,y.g,y.kind,y.PP,y.w,y.depth,y.es,y.m1,y.m2_dark,s,x[0],x[1],c,g,(x[0]-c)/g,place(t,s,x[0],y.hours),'solid' if t in SEEN else 'tentative'))
            elif t not in SEEN|DOUBT:
                k=np.mean([(abs(r[0]-c-q*g)<.1).any() for q in np.linspace(-2,2,41)])
                if k>.8 and y.w=='b' and y.es>-.115: no.add(t);say('  due as the nearer eclipse, date watched, not seen:',t,'s',s)
    o=pd.DataFrame(Z,columns='tic gaia_dr4 g kind P seen_first first_depth e_sin_w m1 m2_dark sector btjd depth due due_err off_sigma offset_px status'.split())
    for t,(x,d,n) in ZTF.items(): y=m.loc[t];k=np.round((x-y.epoch_btjd-y.gap)/y.PP);c=y.epoch_btjd+y.gap+k*y.PP;g=np.hypot(width(y.significance)*y.PP,abs(k)*y.eP);o.loc[len(o)]=[t,y.gaia_dr4,y.g,y.kind,y.PP,y.w,y.depth,y.es,y.m1,y.m2_dark,'ZTF '+n,x,d,c,g,(x-c)/g,np.nan,'solid' if ' ' in n else 'tentative']
    o['seen_first']=o.seen_first.map(dict(a='partner in front',b='partner behind'));o['seen_by_others']=np.where(o.tic==371840569,'skydex (minimumnz)','');o=o.sort_values(['tic','btjd']).round(dict(P=4,e_sin_w=3,btjd=2,depth=4,due=2,due_err=2,off_sigma=2,offset_px=2));o.to_csv(H+'others.csv',index=False);f=o[o.status=='solid'].drop_duplicates('tic')
    say('the other eclipse found for',len(f),'stars,',(f.sector.astype(str).str[0]!='Z').sum(),'in new TESS frames;',(o.status!='solid').sum(),'more doubtful; deeper than the known one by a fifth or more in',(f.depth>1.2*f.first_depth).sum());say('off the date, sigma: rms',round(np.sqrt((f.off_sigma**2).mean()),2),'| in turns: median',round((abs(f.btjd-f.due)/f.P).median(),4),'| pixels from the star: median',f.offset_px.median(),'largest',f.offset_px.max());say(o.drop(columns=['gaia_dr4']).to_string(index=False))
    ok=set(f.tic);n_=[]
    for t in sorted({k[0] for k in R}):
        y=m.loc[t];tt=np.concatenate([v[0] for k,v in R.items() if k[0]==t]);w=max(np.mean([(abs(tt-c-x*g)<.1).any() for x in np.linspace(-1.5,1.5,31)]) for s,c,g in O[t][1]);n_.append((t,(y.es>0)==(y.w=='b'),w>.8,t in ok))
    for b in(True,False): x=[v for v in n_ if v[1]==b and v[2]];say('the unseen one is the','nearer' if b else 'farther','and its date was watched through:',len(x),', seen',sum(v[3] for v in x),'; not (or doubtful):',[int(v[0]) for v in x if not v[3]])
    q=[]
    for t,y in m.iterrows():
        if t in no or y.depth>.7 or y['cov']>.5 or t in set(o.tic) or(y.w=='b' and y.es<-.1) or(y.w=='a' and y.es>.25): continue
        n=np.ceil((4401-y.epoch_btjd-y.gap)/y.PP);c=y.epoch_btjd+y.gap+n*y.PP;q.append((t,y.gaia_dr4,y.ra,y.dec,y.g,y.PP,y.depth,'deep: the partner crosses the star' if y.w=='b' else 'the partner goes behind',c,np.hypot(width(y.significance)*y.PP,n*y.eP),day(c),y.significance,y.es,y.m1,y.m2_dark,y.named_before))
    q=pd.DataFrame(q,columns='tic gaia_dr4 ra dec g P known_depth unseen_eclipse btjd err_d date significance e_sin_w m1 m2_dark named_before'.split()).sort_values(['unseen_eclipse','g']).round(dict(btjd=1,err_d=1,e_sin_w=3,P=4));q.to_csv(H+'forecast.csv',index=False);say('still unseen, dated in forecast.csv:',len(q),', deep ones',q.unseen_eclipse.str.startswith('deep').sum());open(H+'others-output.txt','w').write('\n'.join(L)+'\n')
