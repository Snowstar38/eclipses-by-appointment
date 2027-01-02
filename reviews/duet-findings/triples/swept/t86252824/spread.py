"""spread round the best readings: short walks from every start that fits, kept where the pair does not fall together in the last or next 300 years.
python3 spread.py 99 -> draws.json   (5 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,numpy as np;from multiprocessing import Pool
A=sys.argv[:];sys.argv=['x'];import three as T
def longrun(x,yr):
    m,st=T.state(x);t=T.E0+np.sign(yr)*np.arange(0,365.25*abs(yr),40.);o=np.empty((len(t),18));T.Lb.states(T.p_(m),T.p_(st),T.D(T.E0),T.D(.13),T.p_(t),len(t),T.p_(o));r=o[:,:3]-o[:,3:6];v=o[:,9:12]-o[:,12:15];mu=T.G*(m[0]+m[1]);h=np.cross(r,v);R=np.linalg.norm(r,axis=1);e=np.linalg.norm(np.cross(v,h)/mu-r/R[:,None],axis=1);a=1/(2/R-(v*v).sum(1)/mu)
    b=(m[0]*o[:,:3]+m[1]*o[:,3:6])/(m[0]+m[1])-o[:,6:9];w=(m[0]*o[:,9:12]+m[1]*o[:,12:15])/(m[0]+m[1])-o[:,15:18];H=np.cross(b,w);l=np.degrees(np.arccos((h*H).sum(1)/np.linalg.norm(h,axis=1)/np.linalg.norm(H,axis=1)));return (t-T.E0)/365.25+2019.5,e,a*(1-e)*215.032,l
def walk(a):
    c,x,seed=a;x=np.array(x);g=np.random.default_rng(seed);f=T.res(x);c=f@f;J=np.array([(T.res(x+np.eye(18)[i]*T.STEP[i]*.1)-f)/(T.STEP[i]*.1) for i in range(18)]).T*T.SC;H=J.T@J+np.eye(18)*.3;w,V=np.linalg.eigh(H);S=V/np.sqrt(w);O=[];s=.35;acc=0
    for k in range(1000):
        y=x+(S@g.normal(size=18))*s*T.SC*(g.choice([.3,1]));r=T.res(y);d=r@r
        if np.log(g.random())<(c-d)/2: x,c=y,d;acc+=1
        if k>300 and k%60==0: O.append((c,x.copy()))
    q=[]
    for c,x in O:
        t,e,per,l=longrun(x,300);t2,e2,per2,_=longrun(x,-300);p=T.passes(x,T.E0+365.25*60,n=6000);dd=T.gapdepth(x,p[:,1],0);q.append((c,list(x),l[0],l.min(),l.max(),e[0],max(e.max(),e2.max()),min(per.min(),per2.min()),list(np.interp([2024,2027.5,2029,2031],t,e)),[float(v) for v in p[dd>.02,0]],float(t[:len(t)//6][e[:len(t)//6].argmax()])))
    return acc/1000,q
if __name__=='__main__':
    R=json.load(open('sol-100.json'))+json.load(open('sol-1.json'));R=[r for r in R if r[0]<240];print(len(R));t0=time.time();g=np.random.default_rng(3);R=[R[i] for i in g.permutation(len(R))[:int(A[1])]]
    with Pool(4) as p: X=p.map(walk,[(c,x,i) for i,(c,x) in enumerate(R)],chunksize=1)
    print('time',time.time()-t0,'acc',np.mean([a for a,_ in X]));json.dump([q for _,v in X for q in v],open('draws.json','w'))
