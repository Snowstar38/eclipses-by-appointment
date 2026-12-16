"""Test VIM on a moving orbit. Run offline from this directory."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parent
orbits = pd.read_csv(ROOT/'orbits.csv')
visits = pd.read_csv(ROOT/'visits.csv')
AU_KM = 149597870.7


def project(day, theta, params):
    period, tp, e, inc, arg, node = params
    inc, arg, node = np.deg2rad([inc, arg, node])
    M = 2*np.pi*(day-tp)/period
    E = M.copy()
    for _ in range(10):
        E -= (E-e*np.sin(E)-M)/(1-e*np.cos(E))
    a, b = np.cos(E)-e, np.sqrt(1-e*e)*np.sin(E)
    u, v = a*np.cos(arg)-b*np.sin(arg), a*np.sin(arg)+b*np.cos(arg)
    return u*np.cos(theta-node)+v*np.cos(inc)*np.sin(theta-node)


def remove(X, y):
    return y-X@np.linalg.lstsq(X,y,rcond=None)[0]


def rms(x):
    return np.sqrt(np.mean(x*x))


def fit(X, y):
    return np.linalg.lstsq(X,y,rcond=None)[0]


def setup(o):
    d = visits.loc[visits.source_id == o.source_id].sort_values('day').copy()
    t = d.day.to_numpy()
    theta = np.deg2rad(d.angle.to_numpy())
    s, c = np.sin(theta), np.cos(theta)
    params = np.array([o.period,o.t_periastron,o.eccentricity,o.inclination,
                       o.arg_periastron,o.pos_ascending_node])
    q = project(t,theta,params)
    f = np.quantile(d.g_flux,.9)/d.g_flux.to_numpy()-1
    X = np.column_stack([s,c,s*t/365.25,c*t/365.25,d.parallax_factor_al,q])
    ar = (o.semi_amplitude_primary*o.period*86400*np.sqrt(1-o.eccentricity**2)
          / (2*np.pi*AU_KM*np.sin(np.deg2rad(o.inclination))))*o.parallax
    k = o.semi_major_axis + abs(o.scale)*ar
    return d,t,theta,params,X,f,k,ar


def analyze(o):
    d,t,theta,p,X,f,k,ar = setup(o)
    q = X[:,-1]
    y = d.al.to_numpy()
    z = q*f
    Z = np.column_stack([X,z])
    b = fit(Z,y)
    r0, r1, rf = remove(X,y), remove(X,y-k*z), remove(Z,y)
    zp = remove(X,z)
    se = np.linalg.norm(rf)/np.sqrt(len(y)-7)/np.linalg.norm(zp)
    # Treat contiguous scans as a single unit for deletions and prediction.
    group = np.cumsum(np.r_[0,np.diff(t)>1])
    runs = np.unique(group)
    delete, pred = [], np.empty((len(y),2))
    for j in runs:
        m = group != j
        delete.append(fit(Z[m],y[m])[-1])
        for col, trial in enumerate([y,y-k*z]):
            pred[~m,col] = trial[~m]-X[~m]@fit(X[m],trial[m])
    jk = np.std(delete)*np.sqrt(len(runs)-1)
    d['run'] = group
    d['q'], d['f'] = q,f
    d['predicted_mas'], d['measured_mas'] = k*zp,r0
    d['run_null_mas'],d['run_fixed_mas'] = pred.T
    assert np.allclose(r1,r0-k*zp)
    stats = dict(tic=o.tic,visits=len(y),runs=len(runs),k_pred=k,k_fit=b[-1],
                 se_iid=se,se_jackknife=jk,drop_min=min(delete),drop_max=max(delete),
                 rms_null=rms(r0),rms_fixed=rms(r1),rms_free=rms(rf),
                 gain=r0@r0-r1@r1,cv_null=rms(pred[:,0]),cv_fixed=rms(pred[:,1]),
                 a_cat=o.semi_major_axis,a_no_flux=fit(X,y)[-1],a_bright=b[-2],
                 a_rv=ar,a_pair=k-o.semi_major_axis,
                 plx=b[4],pmra=b[2],pmdec=b[3])
    return stats,d


def checks(o):
    d,t,theta,p,X,f,k,ar = setup(o)
    q = X[:,-1]
    y = d.al.to_numpy()
    z = q*f
    Z = np.column_stack([X,z])
    b = fit(Z,y)
    # Variable projection: re-estimate all six nonlinear parameters from AL only.
    def design(par):
        u = project(t,theta,par)
        return np.column_stack([X[:,:5],u,f*u])
    def residual(par):
        return remove(design(par),y)
    free = least_squares(residual,p,x_scale='jac',bounds=([1,-np.inf,0,0,-np.inf,-np.inf],
                         [np.inf,np.inf,.99,180,np.inf,np.inf]))
    assert free.success
    v = fit(design(free.x),y)
    # A static, sky-fixed offset times flux, plus an instrument-fixed shift.
    static = np.column_stack([X, f*X[:,0], f*X[:,1]])
    aug = np.column_stack([static,f,f*d.colour_factor,z])
    gates = pd.get_dummies(d.gate,drop_first=True,dtype=float).to_numpy()
    extra = np.column_stack([aug[:,:-1],gates,z])
    # Fit a separate nuisance offset within each run. Singletons contribute zero.
    group = np.cumsum(np.r_[0,np.diff(t)>1])
    H = np.eye(group.max()+1)[group]
    within = np.eye(len(t))-H@np.linalg.pinv(H)
    # Use the earlier eclipse clock, ignoring the measured flux as predictor.
    clock = depth = np.nan
    if o.main:
        phase = d.g_phase.to_numpy()
        P,width,exponent = ((.36586320986,1640,1.74) if o.tic==240075581
                            else (.287723112944,1030,2.))
        seconds = abs((phase+.25)%.5-.25)*P*86400
        h = np.exp(-(seconds/width)**exponent)
        shadow = q*h
        depth = fit(np.column_stack([np.ones(len(y)),h]),f)[-1]
        clock = fit(np.column_stack([X,shadow]),y)[-1]
    dim = f>.02
    forecast = y-X@fit(X[~dim],y[~dim])
    forecast_vim = y-k*z-X@fit(X[~dim],(y-k*z)[~dim])
    return dict(tic=o.tic,free_shape=v[-1],free_period=free.x[0],free_a=v[-2],
                free_seconds=(v[-1]-v[-2])*499.00478*np.sin(np.deg2rad(free.x[3]))/v[4],
                gate_aug=fit(extra,y)[-1],gate_rms=rms(remove(extra[:,:-1],y)),
                gate_motion_rms=rms(remove(extra,y)),
                mean_ccd=fit(Z,d.mean_al)[-1],augmented=fit(aug,y)[-1],
                static_rms=rms(remove(static,y)),clock_mas=clock,clock_expected=k*depth,
                within_run=fit(within@Z,within@y)[-1],
                dim_n=dim.sum(),dim_null=rms(forecast[dim]),dim_fixed=rms(forecast_vim[dim]),
                dim_gain=np.sum(forecast[dim]**2-forecast_vim[dim]**2))


if __name__ == '__main__':
    rows, residuals = zip(*(analyze(o) for o in orbits.itertuples()))
    summary = pd.DataFrame(rows)
    summary.to_csv(ROOT/'results.csv',index=False)
    pd.concat(residuals)[['source_id','transit_id','run','q','f','predicted_mas',
                         'measured_mas','run_null_mas','run_fixed_mas']].to_csv(
                             ROOT/'shifts.csv',index=False)
    print(summary.round(4).to_string(index=False))
    six = summary.iloc[2:]
    print("Six, change in sum of squares (mas^2)",six.gain.sum())
    print("Six, run deletion change (mas^2)",
          np.sum(six.visits*(six.cv_null**2-six.cv_fixed**2)))
    other = pd.DataFrame([checks(o) for o in orbits.itertuples()])
    other.to_csv(ROOT/'checks.csv',index=False)
    print(other.round(4).to_string(index=False))
