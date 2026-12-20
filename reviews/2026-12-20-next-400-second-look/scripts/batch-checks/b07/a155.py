import sys; sys.path.insert(0,'.')
from lib import *
tic='155400576'
t,f,s,g=load(tic); seg=s*100+g
P=10.3450401;T0=2929.96961
ph=wrap((t-T0)/P); mask=np.abs(ph)*P<0.25
y=f/runmed(t,f,seg,1.0,mask)-1
sig=mad(y[~mask]); print('sig',sig*1e3)
Pg,e,om,Tp,cj=conj(tic); print('Gaia',Pg,e,om,'conjA phase rel T0',wrap((cj['A']-T0)/Pg),'conjB',wrap((cj['B']-T0)/Pg))
for s_ in np.unique(s):
    m=s==s_; print('sector',s_,'t range %.2f-%.2f'%(t[m].min(),t[m].max()),'phase coverage:')
    prof,c=binfold(((t[m]-T0)/P)%1,y[m]*1e3,100)
    print('  ',pr(prof,'%.0f'))
# look at raw data around the reported dips
for tc,lab in ((3640.0319,'s86 dip'),):
    m=np.abs(t-tc)<0.25
    print(lab,' '.join('%.3f:%.1f'%(a-tc,b*1e3) for a,b in zip(t[m][::2],y[m][::2])))
# s19 'secondary' at phase 0.6646
n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
for phs in (0.6646,0.6379,0.355,0.345):
    for n in range(n0,n1+1):
        tn=T0+(n+phs)*P; m=np.abs(t-tn)<0.4
        if m.sum()<30: continue
        prof,c=binfold(t[m]-tn,y[m]*1e3,32,-0.4,0.4)
        print(' phase %.4f n=%d s%d tn=%.3f (36-min bins):'%(phs,n,np.bincount(s[m]).argmax(),tn),pr(prof,'%.0f'))
