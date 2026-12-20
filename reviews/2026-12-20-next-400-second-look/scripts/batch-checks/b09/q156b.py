import sys; sys.path.insert(0,'/home/user/work/agent_scripts/b09')
from fitlib import *
tic='156878282'
t,f,s,g=load(tic); seg=s*100+g
y=f/runmed(t,f,seg,1.0)-1
sig=mad(y)
# search for 4-h dips: running mean over 4h
cad=np.median(np.diff(t)); k=int(round(4/24/cad))
print('cad min',cad*1440,'k',k)
best=[]
for sid in np.unique(seg):
    i=np.where(seg==sid)[0]
    if len(i)<k+2: continue
    c=np.convolve(y[i],np.ones(k)/k,mode='valid')
    tt=np.convolve(t[i],np.ones(k)/k,mode='valid')
    # local minima below -3 sigma/sqrt(k)*... 
    thr=-2.0e-3
    j=0
    while j<len(c):
        if c[j]<thr:
            j2=j
            while j2+1<len(c) and c[j2+1]<thr: j2+=1
            jj=j+int(np.argmin(c[j:j2+1]))
            best.append((tt[jj],c[jj]*1e3,int(s[i[0]])))
            j=j2+1
        else: j+=1
for b in best: print('4h-mean dip at %.3f  %.2f ppt s%d'%b)
for tc,lab in ((2785.33,'s54 pred P=17.247'),(2783.88,'s54 pred Gaia P'),(3820.15,'s92 pred 17.247'),(3820.74,'s92 pred Gaia')):
    tb,yb,nb=binned(t,y,tc-1.2,tc+1.2,1/12)
    print(lab,tc); print('  '+' '.join(f'{(a-tc)*24:5.0f}' for a in tb)); print('  '+' '.join(f'{b*1e3:5.1f}' for b in yb))
# precise times of the two shallow dips and the primary
for tc0,T14s,lab in ((3509.703,np.array([3.0,3.5,4,4.5,5])/24,'shallow1'),(3526.955,np.array([3.0,3.5,4,4.5,5])/24,'shallow2'),(3522.094,np.array([4.2,4.4,4.6,4.8])/24,'deep')):
    msk=(t>3509.86)&(t<3510.06)
    e=fit_event(t[~msk],y[~msk],tc0,T14s,[0.05,0.3,0.6,0.8],0.45,0.06,step=1/1440,sig=sig)
    print(lab,{k:(round(v,5) if isinstance(v,float) else v) for k,v in e.items()})
