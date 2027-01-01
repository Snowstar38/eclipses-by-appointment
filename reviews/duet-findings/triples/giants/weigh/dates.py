"""When each pair next stands in front of its giant or goes behind it, for how long and how deep in TESS's band, from the best fit.   python3 dates.py"""
import joint as J,pickle,numpy as np,datetime as D,os
U=lambda b:(D.datetime(2000,1,1,12)+D.timedelta(days=b+2457000-2451545.0-69.2/86400)).strftime('%Y-%m-%d %H:%M')
def run(k,x):
    s=J.Star(k);p=s.phys(x);t=np.arange(4380,4900,.02);ex=np.full(len(t),.02);m,l,d=J.light3(p,t,ex)
    q=p.copy();q[6]+=1e5*0;out=[]
    A=4.20828*(p[5]**2*p[:3].sum())**(1/3);a=4.20828*(p[3]**2*(p[1]+p[2]))**(1/3);lim=1+(a*.6+max(p[13],p[14]))/p[12];i=np.flatnonzero((abs(d)<lim)&(m<.9995));g=np.split(i,np.flatnonzero(np.diff(t[i])>3)+1)
    for j in g:
        if len(j)<20: continue
        dd=abs(d[j[0]:j[-1]]);c=j[0]+int(dd.argmin());front=d[c]>0;w=m[j[0]:j[-1]];print('  %s  pair %s  middle BTJD %.2f  %s UTC, light low from %s to %s, mean loss in the middle day %.1f%%, most %.1f%%'%(k,'in front' if front else 'behind ',t[c],U(t[c]),U(t[j[0]])[5:],U(t[j[-1]])[5:],100*(1-np.mean(m[abs(t-t[c])<.5])),100*(1-w.min())))
if __name__=='__main__':
    for k in('K9','R5209','R5160','K11'):
        f=J.C+k+'-mc0.pkl'
        if os.path.exists(f): x=pickle.load(open(f,'rb'))[1][:-1]
        elif k=='R5160': x=sorted([r for r in pickle.load(open(J.C+'R5160-ways.pkl','rb')) if r[0]==0],key=lambda r:r[2])[0][5]
        else: x=[g for g in pickle.load(open(J.C+k+'-lm.pkl','rb')) if g[0]==0][1 if k=='K11' else 0][2]
        print(J.ST[k]['name'],J.say(J.Star(k),x));run(k,x)
