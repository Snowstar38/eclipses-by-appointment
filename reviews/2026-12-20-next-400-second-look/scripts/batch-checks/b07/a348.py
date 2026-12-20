import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
tic='348833346'
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,2.0)-1
print('n',len(t),'sig',mad(y)*1e3, 'sectors',np.unique(s))
Pg,e,om,Tp,cj=conj(tic); print('Gaia',Pg,e,om,cj)
fr,p=periodogram(t,y,0.1,12,60000)
idx=np.argsort(p)[::-1]; seen=[]
for i in idx:
    if all(abs(fr[i]-q)>0.03 for q in seen):
        seen.append(fr[i]); print('f=%.5f P=%.6f power=%.4f  f*Pg=%.4f'%(fr[i],1/fr[i],p[i],fr[i]*Pg))
    if len(seen)>=10: break
# fine period of the dominant signal: global coherent fit
f0=seen[0]
best=None
for fq in np.arange(f0-0.003,f0+0.003,2e-6):
    c,m=lsq_sin(t,y,[fq]); chi=((y-m)**2).sum()
    if best is None or chi<best[0]: best=(chi,fq,c)
fq=best[1]; print('refined f=%.6f P=%.7f ; N*P=%.6f for N=9 ; Gaia P=%.6f +- 0.000118'%(fq,1/fq,9/fq,Pg))
# chi2 curve width -> error on f
chis=[]; fs=np.arange(fq-2e-4,fq+2e-4,2e-6)
for q in fs:
    c,m=lsq_sin(t,y,[q]); chis.append(((y-m)**2).sum())
chis=np.array(chis); s2=chis.min()/(len(t)-3)
inside=fs[chis<chis.min()+s2]; print('1-sigma f range',inside.min(),inside.max(),' -> 9P range',9/inside.max(),9/inside.min())
# aliases: check neighbouring local minima in chi2 over wider range
wide=np.arange(fq-0.003,fq+0.003,2e-6); ch=[]
for q in wide:
    c,m=lsq_sin(t,y,[q]); ch.append(((y-m)**2).sum())
ch=np.array(ch)
loc=[i for i in range(1,len(ch)-1) if ch[i]<ch[i-1] and ch[i]<ch[i+1]]
loc=sorted(loc,key=lambda i:ch[i])[:6]
for i in loc: print('  local min f=%.6f 9P=%.6f dchi2/s2=%.1f'%(wide[i],9/wide[i],(ch[i]-ch.min())/s2))
# per sector amplitude and phase at fixed fq
for s_ in np.unique(s):
    m_=s==s_
    c,mm=lsq_sin(t[m_],y[m_],[fq]); amp=np.hypot(c[1],c[2])*1e3; phs=np.arctan2(c[2],c[1])/(2*np.pi)
    print('sector',s_,'amp ppt %.2f phase %.3f'%(amp,phs))
# harmonics of orbit present? fit orbital harmonics 1..14 at Gaia P refined (use 9/fq as P)
P=9/fq
c,m=lsq_sin(t,y,[k/P for k in range(1,15)])
for k in range(1,15): print('harm',k,'amp ppt %.2f'%(np.hypot(c[2*k-1],c[2*k])*1e3), end='; ')
print()
# remove the 9th harmonic only, then fold on orbit
c9,m9=lsq_sin(t,y,[fq])
r=y-m9
for lab,T0 in cj.items():
    ph=wrap((t-T0)/P)
    prof,cnt=binfold(ph,r*1e3,60,-0.5,0.5); print('after removing f9, fold centred conj',lab,':',pr(prof,'%.2f'))
    prof,cnt=binfold(ph,y*1e3,60,-0.5,0.5); print('  before:',pr(prof,'%.2f'))
print('resid sig',mad(r)*1e3)
# phase of pulsation minimum relative to dossier T0
T0d=2986.34439
print('pulsation phase at dossier T0 (cycles from a minimum):', )
arg=np.arctan2(c9[2],c9[1]); # y = a cos(2pi f t)+b sin = A cos(2pi f t - arg)
tmin=(arg+np.pi)/(2*np.pi*fq); print(' min offset from T0 (in pulsation cycles):',wrap((T0d-tmin)*fq))
