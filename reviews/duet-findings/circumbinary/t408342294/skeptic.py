"""Two ways the planet could be a trick -> skeptic-output.txt.   python3 skeptic.py
1. other stars on the same CCD at the four moments (needs ../edge-on-stars/'s light in ~/.cache/duet-edgelight and duet-quietlight)
2. the three small dips with their lengths dealt out in another order: can any orbit of 30-70 d still take them?"""
import orbits as OB;from orbits import *
import itertools
sys.path.insert(0,H+'../raw-search')
def others(s,c,k,tc,h):
    O=[]
    for C in('edge','quiet'):
        fn=os.path.expanduser(f'~/.cache/duet-{C}light/lc1/{s}-{c}-{k}.npz')
        if not os.path.exists(fn): continue
        Z=np.load(fn);t=Z['t'];cr=Z['cr']
        for r in Z.files:
            if '|' in r or r in('t','cr') or r=='T408342294': continue
            f=Z[r].astype(float);xy=Z[r+'|xy'];yy,xx=np.mgrid[:7,:7];q=np.hypot(xx-xy[0],yy-xy[1]);m_=np.median(f,2);far=(q>2.7)&(m_<=np.percentile(m_[q>2.7],35));y=(f-np.median(f[far],0))[q<=2.6].sum(0);y/=np.median(y);x=t-(tc-lk.delay(np.array([tc]),RA,DE)[0]+lk.delay(np.array([tc]),*cr)[0]);i=abs(x)<h/48*.8;o=(abs(x)>h/48*1.2)&(abs(x)<h/48*1.2+.35)
            if i.sum()<3 or (o&(x<0)).sum()<5 or (o&(x>0)).sum()<5: continue
            p=np.polyfit(x[o],y[o],1);sd=1.48*np.median(abs(y[o]-np.polyval(p,x[o])))
            if sd<8e-4: O.append(1e3*(y[i]-np.polyval(p,x[i])).mean())
    return np.array(O)
def perm(a):
    D,lo=a;OB.EV=EV.copy();OB.EV[:,1:]=D;import orbits;orbits.EV=OB.EV;globals()['EV']=OB.EV;return de((lo,lo+2,3))[0]
if __name__=='__main__':
    L=[];say=lambda *a:(L.append(' '.join(map(str,a))),print(*a,flush=True))
    for (s,c,k),tc,h,d in(((43,3,4),2474.74,4.4,-1.9),((59,1,3),2914.956,7,-1.9),((59,1,3),2928.25,6.8,-3.3),((70,4,4),3231.0,2.6,-2.0)):
        x=others(s,c,k,tc,h);say('BTJD %.2f sector %d camera %d CCD %d: %d other quiet stars, change %+.2f ppt in the middle, scatter %.2f, deepest %.2f; this star %.1f'%(tc,s,c,k,len(x),np.median(x),1.48*np.median(abs(x-np.median(x))),x.min(),d))
    P_=list(itertools.permutations(range(3)));J=[(EV[list(p),1:],lo) for p in P_ for lo in range(30,70,2)]
    with ProcessPoolExecutor(4) as p: Z=np.array(list(p.map(perm,J,chunksize=2))).reshape(6,-1)
    for p,z in zip(P_,Z): say('lengths in the order',' '.join('%.1f h'%(EV[i,1]*24) for i in p),': best score %.0f near %d d; 60-68 d %.0f'%(z.min(),30+2*z.argmin(),z[15:19].min()))
    open(H+'skeptic-output.txt','w').write('\n'.join(L)+'\n')
