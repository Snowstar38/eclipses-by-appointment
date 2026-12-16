"""Compare astrometric orbits with the light travel time in Gaia G and TESS."""
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from astropy.time import Time
from motion import ROOT, orbits, remove, fit, rms, setup

phot = pd.read_csv(ROOT/'photometry.csv')
tess = pd.read_csv(ROOT/'tess.csv')


def lightcurve(o):
    g = phot.loc[phot.source_id==o.source_id].sort_values('g_obs_time')
    days = g.g_obs_time.to_numpy()
    t = Time(days+2455197.5,format='jd',scale='tcb').tdb.jd-2457000
    e,w = o.eccentricity,np.deg2rad(o.arg_periastron)
    M = 2*np.pi*(days-2739.375-o.t_periastron)/o.period
    E = M.copy()
    for _ in range(10):
        E -= (E-e*np.sin(E)-M)/(1-e*np.cos(E))
    seconds = o.semi_amplitude_primary*o.period*86400*np.sqrt(1-e**2)/(2*np.pi*299792.458)
    delay = seconds*((np.cos(E)-e)*np.sin(w)+np.sqrt(1-e**2)*np.sin(E)*np.cos(w))
    return t,g.g_flux.to_numpy()/g.g_flux.median(),delay,seconds


def basis(phase,h):
    ang = 2*np.pi*phase[:,None]*np.arange(1,h+1)
    return np.column_stack([np.ones(len(phase)),np.cos(ang),np.sin(ang)])


def solve(o,t,y,delay,h=6,scale=None,mask=None,start=.7):
    # Refit the period (offset in microdays) and Fourier profile in every model.
    if mask is None:
        mask = np.ones(len(t),bool)
    def design(x):
        s = x[1] if scale is None else scale
        phase = (t-1000+s*delay/86400)/(o.inner+x[0]*1e-6)
        return basis(phase,h)
    def err(x):
        return remove(design(x)[mask],y[mask])
    def jac(x):
        return np.stack([(err(x+dx)-err(x-dx))/.0002 for dx in .0001*np.eye(len(x))],1)
    x = least_squares(err,[0,start] if scale is None else [0],jac=jac)
    assert x.success
    B = design(x.x)
    coeff = fit(B[mask],y[mask])
    return x.x,y-B@coeff,coeff


def compare(o):
    t,y,delay,seconds = lightcurve(o)
    group = np.cumsum(np.r_[0,np.diff(t)>1])
    # Hold out whole groups in six successive time blocks.
    folds = np.array_split(np.unique(group),6)
    cv = np.empty((len(t),3))
    # Estimate the positional coefficient from training visits only.
    # k-a0 does not depend on the choice of reference flux.
    d,t0,_,_,A,f,_,ar = setup(o)
    obs = d.al.to_numpy()
    Z = np.column_stack([A,A[:,-1]*f])
    def ast(m):
        b = fit(Z[m],obs[m])
        return (b[-1]-b[-2])/ar
    ids = phot.loc[phot.source_id==o.source_id].sort_values('g_obs_time').transit_id.to_numpy()
    assert d.transit_id.isin(ids).all()
    for fold in folds:
        keep = ~np.isin(group,fold)
        train = d.transit_id.isin(ids[keep]).to_numpy()
        for col,sc in enumerate([0,None,ast(train)]):
            cv[~keep,col] = solve(o,t,y,delay,mask=keep,scale=sc)[1][~keep]
    x,res,_ = solve(o,t,y,delay)
    offsets = [solve(o,t,y,delay,mask=group!=j)[0][1] for j in np.unique(group)]
    jack = np.std(offsets)*np.sqrt(len(offsets)-1)
    orders = {f'g{h}':solve(o,t,y,delay,h=h)[0][1] for h in [4,6,8,10]}
    tt = tess.loc[tess.tic==o.tic]
    X = np.column_stack([np.ones(len(tt)),(tt.t-2500)/1000])
    u = remove(X,tt.orbit.to_numpy())
    harmonics = {f'tess{h}':-u@tt[f'oc{h}'].to_numpy()/(u@u) for h in [2,4,6,8]}
    # Reference-flux invariant: the variable component lies at -(k-a0)*q.
    groups = np.cumsum(np.r_[0,np.diff(t0)>1])
    draws = [ast(groups!=j) for j in np.unique(groups)]
    vim = ast(slice(None))
    return dict(tic=o.tic,N=len(y),seconds=seconds,vim=vim,
                vim_jack=np.std(draws)*np.sqrt(len(draws)-1),
                **harmonics,**orders,g6_jack=jack,g6_min=min(offsets),g6_max=max(offsets),
                period=o.inner+x[0]*1e-6,null=rms(solve(o,t,y,delay,scale=0)[1]),
                fixed_vim=rms(solve(o,t,y,delay,scale=vim)[1]),free=rms(res),
                cv_null=rms(cv[:,0]),cv_free=rms(cv[:,1]),cv_vim=rms(cv[:,2]),
                blocks_won=sum(rms(cv[np.isin(group,j),2])<rms(cv[np.isin(group,j),0]) for j in folds),
                start_delta=max(abs(solve(o,t,y,delay,start=s)[0][1]-x[1]) for s in [-1,0,1.5]))


if __name__=='__main__':
    table = pd.DataFrame([compare(o) for o in orbits.itertuples()])
    table.to_csv(ROOT/'delays.csv',index=False)
    print(table.round(5).to_string(index=False))
