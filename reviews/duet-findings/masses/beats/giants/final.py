"""The list: classes, and each sector foretold from the others with Gaia's orbit and with a steady clock.   LIGHT=cache/ python3 final.py refined.csv giants-with-pulses.csv > pulses-output.txt"""
import refine as Q,waves as W,sys,collections,glob,os,numpy as np,pandas as pd
C=W.C;H_=os.environ.get('DF',os.path.dirname(os.path.abspath(__file__))+'/../../../')
def hold(a):   # chi2 of each sector left out, foretold by the others: with the swing free, and with none
    r,L,fs=a;o=W.q.loc[r];H=Q.pieces(r,L);S=sorted({h[0] for h in H});tm=np.array([h[1].mean() for h in H]);z=W.z1(tm,o);sec=np.array([h[0] for h in H]);KK=np.round(np.arange(0,2.51,.05),2);n=0;R=np.zeros(3);amp=[]
    cw=[]
    for f0 in fs: cw.append((np.array([(Y*np.exp(-2j*np.pi*f0*T)).sum()*2/len(T) for _,T,Y in H]),np.array([len(T)/2/np.var(Y) for _,T,Y in H])))
    for s in S:
        g=sec!=s;span=np.ptp(tm[g]);df=np.arange(-.012,.012,.15/max(span,30));P=np.exp(-2j*np.pi*np.outer(df,tm));tot=np.zeros(len(KK));keep=[]
        for f0,(c,w) in zip(fs,cw):
            X=np.exp(-2j*np.pi*f0*np.outer(KK,z));M=((X*(c*w))[:,g]@P[:,g].T)/w[g].sum();p=abs(M)**2*w[g].sum();tot+=p.max(1);keep.append((X,M,p))
        k=int(tot.argmax())
        for (c,w),(X,M,p) in zip(cw,keep):
            for j,q in((0,k),(1,0)):
                d=int(p[q].argmax());m=M[q,d]*np.conj(X[q])*np.conj(P[d]);R[j]+=(np.clip(abs(c-m)**2*w,0,60))[~g].sum()
            R[2]+=(abs(c)**2*w)[~g].clip(0,60).sum()
            n+=2*(~g).sum()
    return r[1:],R[0]/n,R[1]/n,R[2]/n,n
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1],dtype={'gaia_dr4':str});kn=pd.read_csv(H_+'triples/giants/pairs/giants-with-pairs.csv',dtype={'gaia_dr4':str}).set_index('gaia_dr4');a=W.q
    right=d[d.ratio.between(.25,3)&(d.gain_steady>6)&(d.gain_wrong_side>6)&(d.sectors>=3)].copy();wrong=d[(d.ratio<-.25)&(d.ratio>-3)&(d.gain_steady>6)&(d.sectors>=3)]
    G=collections.defaultdict(list)
    for f in glob.glob(C+'wv/*.npz'):
        if 'tmp' not in f:
            for r in np.load(f)['K']: G[r].append(f)
    with W.Pool(4) as p: h=pd.DataFrame(p.map(hold,[('G'+r.gaia_dr4,G['G'+r.gaia_dr4],[float(x) for x in r.waves_per_day.split()]) for r in right.itertuples()],chunksize=3),columns='gaia_dr4 foretold_with_orbit foretold_steady foretold_nothing n_held'.split())
    o=right.merge(h,on='gaia_dr4');n=o.waves_per_day.str.split().str.len();s=o.on_one_clock.str.split(' of ').str[0].astype(int);f1=o.waves_per_day.str.split().str[0].astype(float)
    single=(f1<8.2)&(o.waves_per_day.str.split().str[1].fillna('0').astype(float)<8.2)&(n-s<=2)&(n<=2)   # one or two waves, each slow enough for a pair that touches
    o['kind']=np.where((s>=3)&(s>=n*.5),'close pair',np.where(single,'one slow wave','vibrating star'))
    o['known']=[('pair of %s d'%kn.clock_d[g]) if g in kn.index else '' for g in o.gaia_dr4]
    o['status']=np.where((o.gain_steady>12)&(o.gain_wrong_side>10)&(o.ratio_err<.35)&(o.foretold_with_orbit<.95*o.foretold_steady),'solid','probable');o.to_csv(sys.argv[2],index=False)
    print('asked %d giants; waves in two sectors or more: see clock.csv'%len(a));print('clock runs with Gaia: %d; backwards, same cuts: %d'%(len(right),len(wrong)))
    print(o.groupby(['kind','status']).size().to_string());print('sectors foretold better with the orbit: %d of %d'%((o.foretold_with_orbit<o.foretold_steady).sum(),len(o)),'; solid %d of %d'%(((o.foretold_with_orbit<o.foretold_steady)&(o.status=='solid')).sum(),(o.status=='solid').sum()))
    for kd,g in o[(o.ratio_err<.35)&(o.gain_steady>12)].groupby('kind'): print(kd,'%d with the ratio to 0.35: middle %.2f, quartiles %.2f %.2f; weighted mean %.3f; partner at least (Msun) middle %.2f, giant %.2f'%(len(g),*np.percentile(g.ratio,[50,25,75]),np.average(g.ratio,weights=1/(g.ratio_err**2+.15**2)),g.partner_msun.median(),g.giant_msun.median()))
    x=o[(o.status=='solid')]['gaia_dr4 known G bp_rp orbit_d ratio ratio_err partner_msun partner_err giant_msun giant_err swing_s sectors laps gain_steady gain_wrong_side gain_quarter foretold_with_orbit foretold_steady foretold_nothing each_ratio kind waves_per_day'.split()];pd.set_option('display.width',280);pd.set_option('display.max_colwidth',55);print(x.round(2).to_string(index=False))
    def least(f,m1=1.5):
        lo=np.zeros(len(f));hi=np.full(len(f),300.)
        for _ in range(60): m=(lo+hi)/2;g=m**3/(m1+m)**2>f;hi=np.where(g,m,hi);lo=np.where(g,lo,m)
        return hi
    a=a.copy();a['least']=least(a.f.values);a['kind']=a.index.str[1:].map(o.set_index('gaia_dr4').kind);b=[1,1.2,1.3,1.5,1.8,2.2,9];T=pd.DataFrame({'giants':pd.cut(a.least,b).value_counts().sort_index(),**{x:pd.cut(a.least[a.kind==x],b).value_counts().sort_index() for x in('vibrating star','close pair')}})
    for x in('vibrating star','close pair'): T[x+' %']=(100*T[x]/T.giants).round(2);T[x+' err']=(100*np.sqrt(T[x].clip(lower=1))/T.giants).round(2)
    print('by the least weight of the partner (giant of 1.5 Msun, edge-on)');print(T.to_string())
    print('ratio, all whose light alone gives it to 0.35:',{k:'%d, middle %.2f, two thirds within %.2f-%.2f'%(len(g),g.ratio.median(),*np.percentile(g.ratio,[16,84])) for k,g in o[o.err_light<.35].groupby('kind')})
