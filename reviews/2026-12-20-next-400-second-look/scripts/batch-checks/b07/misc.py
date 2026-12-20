import sys; sys.path.insert(0,'.')
from lib import *
def depths(tic,P,T0,T14h,secph=None,sT14h=None):
    t,f,s,g=load(tic); seg=s*100+g; T14=T14h/24
    ph=wrap((t-T0)/P); mask=np.abs(ph)*P<0.7*T14
    if secph is not None: mask|=np.abs(wrap(ph-secph))*P<0.7*(sT14h or T14h)/24
    y=f/runmed(t,f,seg,max(4*T14,1.0),mask)-1
    print('TIC',tic)
    for lab,p0,d in (('prim',0.0,T14),)+((( 'sec',secph,(sT14h or T14h)/24),) if secph is not None else ()):
        n0=int(np.floor((t.min()-T0)/P))-1; n1=int(np.ceil((t.max()-T0)/P))+1
        for n in range(n0,n1+1):
            tn=T0+(n+p0)*P; core=np.abs(t-tn)<0.15*d; oo=(np.abs(t-tn)>0.65*d)&(np.abs(t-tn)<1.6*d)
            if core.sum()<3 or oo.sum()<8: continue
            L=((t-tn<0)&oo).sum(); R=((t-tn>0)&oo).sum()
            dd=np.median(y[oo])-np.mean(y[core]); ee=mad(y[oo])/math.sqrt(core.sum())
            print('  %s n=%d s%d core depth %.2f+-%.2f ppt (oot pts L%d R%d)'%(lab,n,np.bincount(s[core]).argmax(),dd*1e3,ee*1e3,L,R))
depths('338888559',15.6360697,4043.36185,10.35)
depths('269221854',12.7599508,3868.42676,4.0,0.40737,4.0)
depths('237596569',7.3897708,2221.17610,7.8)
# heartbeat candidate
tic='1814663589'
t,f,s,g=load(tic); seg=s*100+g
Pg,e,om,Tp,cj=conj(tic); P=3.3260827
y=f/runmed(t,f,seg,3.0)-1
print('TIC',tic,'Gaia',Pg,e,om,'periastron phase rel conj A: %.4f'%wrap((Tp-cj['A'])/Pg))
T0=3490.07328
for s_ in np.unique(s):
    m=s==s_; prof,c=binfold(wrap((t[m]-T0)/P),y[m]*1e3,40,-0.5,0.5); print('  s%d fold centred on dip (40 bins):'%s_,pr(prof))
prof,c=binfold(wrap((t-T0)/P),y*1e3,80,-0.5,0.5); print('  all (80 bins):',pr(prof))
fr,p=periodogram(t,y,0.05,6,30000); idx=np.argsort(p)[::-1]; seen=[]
for i in idx:
    if all(abs(fr[i]-q)>0.02 for q in seen): seen.append(fr[i]); print('   f=%.4f P=%.4f pow=%.3f f*P=%.3f'%(fr[i],1/fr[i],p[i],fr[i]*P))
    if len(seen)>=6: break
