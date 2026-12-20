import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b07')
from lib import *
tic='296371910'
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,2.0)-1
print('n',len(t),'sig',mad(y)*1e3)
fr,p=periodogram(t,y,0.2,8,40000)
idx=np.argsort(p)[::-1]
seen=[]
for i in idx:
    if all(abs(fr[i]-q)>0.02 for q in seen):
        seen.append(fr[i]); print('f=%.5f P=%.6f power=%.4f'%(fr[i],1/fr[i],p[i]))
    if len(seen)>=8: break
# refine EW period per sector and globally
for P0 in (0.52488,):
    best=None
    for P in np.arange(P0-0.0005,P0+0.0005,0.000002):
        c,m=lsq_sin(t,y,[1/P,2/P,3/P,4/P]); chi=((y-m)**2).sum()
        if best is None or chi<best[0]: best=(chi,P,c)
    print('best EW P',best[1])
Pew=best[1]
c,m=lsq_sin(t,y,[k/Pew for k in range(1,9)])
ph=(t/Pew)%1
prof,cnt=binfold(ph,y*1e3,40)
print('fold at Pew (ppt):',pr(prof))
r=y-m
print('resid sig',mad(r)*1e3)
# now look for eclipse at Gaia P in residuals
Pg,e,om,Tp,cj=conj(tic)
print('Gaia',Pg,e,om,cj)
for lab,T0 in cj.items():
    ph=wrap((t-T0)/Pg)
    prof,cnt=binfold(ph,r*1e3,50,-0.5,0.5)
    print('resid fold at Gaia P centred on conj',lab,':',pr(prof))
# box search on residuals near Gaia P
best=(-1,)
for P in np.arange(Pg*0.997,Pg*1.003,2e-5):
    nb=200; ph=((t/P)%1*nb).astype(int)
    sm=np.bincount(ph,r,nb); cn=np.bincount(ph,minlength=nb)
    for w in (4,6,8,12):
        S=np.convolve(np.tile(sm,2),np.ones(w),'valid')[:nb]; C=np.convolve(np.tile(cn,2),np.ones(w),'valid')[:nb]
        z=-(S/C)/(mad(r)/np.sqrt(C))
        j=np.argmax(z)
        if z[j]>best[0]: best=(z[j],P,(j+w/2)/nb,w,-S[j]/C[j]*1e3)
print('box on residual: z,P,phase,w,depth',best)
for s_ in np.unique(s):
    m_=s==s_
    c,mm=lsq_sin(t[m_],y[m_],[k/Pew for k in range(1,5)])
    print('sector',s_,'EW amp1,2 ppt',np.hypot(c[1],c[2])*1e3,np.hypot(c[3],c[4])*1e3)
