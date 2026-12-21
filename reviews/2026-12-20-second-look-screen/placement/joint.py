"""Combine sector templates in tangent-plane coordinates, with no interpolation of the data."""
from screen import *
from refit import F
from scipy.optimize import minimize

subset='191851104 70663347 26173467 12036590 111014008 2489019 423903685 190223929 406115330 1340608 300394159 372102262 44410350 372441593 144873362'.split()
def group(t):
    stamps,cut,_,_,_,ta,cap,test,*_=overview(t)
    xy=[ta]+test
    a=[dict(r,relative_g=float(r['relative_g']),test=True) for r in xy]
    yy,xx=np.mgrid[:11,:11]
    coords=np.array([xx.ravel(),yy.ravel()]).T
    sec=[]
    for k,s in stamps.items():
        if k in cut or not s.get('diff_fit') or not s.get('direct_fit'):continue
        f=F.sector(s,a)
        if f is None:continue
        q=f[0]
        target=np.array([q['target_x'],q['target_y']])
        W=F.projection(f"{k}-{s['cam']}-{s['ccd']}")
        ra,de=W.all_pix2world([target+[s['col0'],s['row0']]],0)[0]
        matrix=W.all_world2pix([[ra+1/3600/np.cos(np.deg2rad(de)),de],[ra,de+1/3600]],0)-target-[s['col0'],s['row0']]
        raw=F.pos(s,a)
        rivals=raw-raw[0]+target
        z=np.array(s['diff']).ravel()
        n=np.array(s['noise']).ravel()
        # Inverse-variance weighting with a robust noise floor across the stamp.
        z=z-np.median(z)
        rms=1.4826*np.median(abs(z))
        n=np.maximum(n,rms)
        sec.append((k,target,matrix,rivals,z,n,coords,q))
    return sec,a

def score(data,loc=None,rival=None,width=.70):
    k,target,matrix,rivals,z,n,coords,q=data
    centers=target+loc@matrix if rival is None else rivals[rival][None,:]
    p=np.exp(-.5*((coords[None,:,:]-centers[:,None,:])**2).sum(axis=2)/width**2)
    weight=1/np.maximum(n,1.e-8)**2
    if width<0:
        # Alternative estimate with a fixed noise scale across each image.
        weight=np.full_like(weight,1/np.maximum(np.median(n[np.linalg.norm(coords-target,axis=1)<1.4]),1.e-8)**2)
    p-=((p@weight)/weight.sum())[:,None]
    return (p@(weight*z))/np.maximum(np.sqrt((p*p)@weight),1.e-10)

def locate(sets,width):
    # Search a 50-arcsecond radius, then refine the highest local match.
    grid=np.array([(e,n) for e in range(-48,49,4) for n in range(-48,49,4) if np.hypot(e,n)<50],float)
    def sn(x):
        return sum(score(s,np.atleast_2d(x),width=width) for s in sets)/np.sqrt(len(sets))
    v=sn(grid)
    z=minimize(lambda p:-float(sn(p)[0]),grid[v.argmax()],method='Powell',bounds=((-50,50),(-50,50)))
    return z.x,float(-z.fun),np.max(v[np.linalg.norm(grid,axis=1)>33])

def run(t):
    sets,a=group(t)
    x,z,bg=locate(sets,.70)
    a1=locate(sets,.55)[0];a2=locate(sets,.90)[0]
    alt=locate(sets,-.7)[0]
    val=np.array([[float(score(s,rival=i)[0]) for i in range(len(a))] for s in sets])
    sums=val.sum(axis=0)/np.sqrt(len(sets))
    j=(np.argmax(sums[1:])+1) if len(a)>1 else None
    r=dict(tic=t,sectors=len(sets),east=round(x[0],2),north=round(x[1],2),offset=round(np.linalg.norm(x),2),
       score_peak=round(z,2),outer_peak=round(bg,2),score_target=round(sums[0],2),
       rival=a[j]['source_id'] if j else '',score_rival=round(sums[j],2) if j else '',
       offset_narrow=round(np.linalg.norm(a1),2),offset_wide=round(np.linalg.norm(a2),2),offset_flat=round(np.linalg.norm(alt),2))
    detail=[dict(tic=t,sector=s[0],reference=s[-1]['reference'],target_x=round(s[1][0],4),target_y=round(s[1][1],4),
            score_target=round(row[0],2),score_rival=round(row[j],2)if j else '') for s,row in zip(sets,val)]
    return r,detail

if __name__=='__main__':
    summary=[];detail=[]
    for t in subset:
        r,d=run(t)
        summary.append(r);detail.extend(d)
    write(here/'joint.csv',summary)
    write(here/'joint-sectors.csv',detail)
