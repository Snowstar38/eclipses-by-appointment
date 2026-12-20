import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
tic='90640204'
t,f,s,g=load(tic); seg=s*100+g
P=17.3549143; T0=4067.60076
ph=wrap((t-T0)/P)
inecl=(np.abs(ph)*P<0.45)|(np.abs(wrap(ph-0.4575))*P<0.45)
y=f/runmed(t,f,seg,2.5,inecl)-1
print('n',len(t),'sectors',np.unique(s),'sig',mad(y[~inecl])*1e3)
for s_ in np.unique(s):
    m=(s==s_)&~inecl; print(' sector',s_,'n',(s==s_).sum(),'oot sig ppt %.2f'%(mad(y[m])*1e3), 'median cadence min %.1f'%(np.median(np.diff(t[s==s_]))*1440))
# short-period contaminant: periodogram of out-of-eclipse data by sector
for s_ in np.unique(s):
    m=(s==s_)&~inecl
    fr,p=periodogram(t[m],y[m],0.3,6,12000)
    i=np.argsort(p)[::-1][:1][0]
    # top 3 separated
    idx=np.argsort(p)[::-1]; seen=[]
    for i in idx:
        if all(abs(fr[i]-q)>0.05 for q in seen): seen.append(fr[i])
        if len(seen)>=3: break
    print(' sector',s_,'top freqs',' '.join('%.4f(P=%.4f)'%(q,1/q) for q in seen))
# fold out-of-eclipse data at 0.56737 and 1.13474 per sector
for Pc in (0.56737,1.13474):
    for s_ in np.unique(s):
        m=(s==s_)&~inecl
        # refine P a little using global? just fold with sector-local epoch
        prof,c=binfold(((t[m]-t[m][0])/Pc)%1,y[m]*1e3,30)
        print(' P=%.5f s%d:'%(Pc,s_),pr(prof))
