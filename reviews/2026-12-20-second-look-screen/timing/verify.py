"""Run after local.py and screen.py. Check identities, event provenance, orbital gates and exceptions."""
from collections import Counter
from screen import *

def verify():
    D=index(HERE/'timing.csv')
    E=read_events()
    assert D.keys()==V.keys()
    assert {t for t,k in E}==set(targets)
    assert {t for t,d in D.items() if d['source']}==set(targets)
    assert {t for t in targets if D[t]['tier']=='hold'}=={'285396965'}
    assert Counter(d['tier'] for d in D.values())==dict(confirmed=216,probable=49,hold=135)
    assert all(d['tier']=='confirmed' for d in D.values() if d['verdict']=='confirmed')
    assert all(d['reason'] for d in D.values())
    for t,r in D.items():
        assert V[t]['verdict']==r['verdict']
        if t not in targets:
            assert r['tier']=='hold' and not r['period_days']
            continue
        n=int(r['primary_events'])
        k=int(r['sectors'])
        src=r['source']
        assert 1<=k<=n and E[t,'primary'],t
        for name in ('period_days','epoch_btjd','period_err_days','epoch_err_days','depth_ppt','duration_h','fold_snr','sigma_phase'):
            assert 0<float(r[name])<math.inf,(t,name)
        if r['secondary_phase']:
            assert 0<float(r['secondary_phase'])<1 and float(r['secondary_depth_ppt'])>0
            assert r['secondary_source'] and int(r['secondary_events'])>=0
        else:assert not any(r[col] for col in ('secondary_events','secondary_source','secondary_delta','secondary_depth_ppt'))
        P,T,s=map(float,(r['period_days'],r['epoch_btjd'],r['period_err_days']))
        assert (n==1)==(r['period_from']=='secondary')==(not bool(r['timing_rms_min']))
        if src in ('staged','second-look'):
            ev=(M if src=='second-look' else Z)[t]['events']
            ev=[a for a in ev if a['good']]
            assert n==len(ev) and k==len({a['sector'] for a in ev}),t
            assert len({round((a['tc']-T)/P) for a in ev})==n
            assert all(abs(wrap((a['tc']-T)/P))<.1 for a in ev),t
            assert not any(a['used_for_clock'] for z in ('primary','secondary') for a in E[t,z])
        else:
            assert t in redo
            ep,es=[[a for a in E[t,z] if a['used_for_clock']] for z in ('primary','secondary')]
            assert n==len(ep) and k==len({a['sector'] for a in ep})
            assert all(a['good'] or t=='301891357' for a in ep+es)
            if t in small:
                assert n==1 and T==ep[0]['btjd'] and len(es)==int(r['secondary_events'])
            else:assert not es
            # Uncentered and independently solved normal equations check the published slope.
            u=np.array([[a['n'],a['btjd'],a['time_error_min']] for a in es or ep])
            X=np.column_stack([np.ones(len(u)),u[:,0]])
            q=np.linalg.lstsq(X/u[:,2,None],u[:,1]/u[:,2],rcond=None)[0]
            assert abs(P-q[1])<1e-9,t
            if t not in small:
                assert abs(wrap((T-q[0])/P))<1e-9
                assert abs(np.mean(((u[:,1]-X@q)*1440)**2)**.5-float(r['timing_rms_min']))<1e-5
        gp,ge=map(float,(O[t]['period'],O[t]['period_error']))
        z=abs((P-gp)/math.hypot(s,ge))
        assert abs(z-abs(float(r['dP_sigma'])))<1e-8
        phase=abs(float(r['dphi']))
        sigma=float(r['sigma_phase'])
        if r['tier']=='confirmed':
            assert k>=2 and n+int(r['secondary_events'] or 0)>=4 and float(r['fold_snr'])>=20,t
            assert z<3.5
            if t=='242908800':
                assert phase>.07 and abs(float(r['circular_dphi']))<.01
            else:assert phase<=max(.03,3.5*sigma)
        elif r['tier']=='probable':
            assert z<5 and phase<=max(.04,4*sigma)
        else:assert phase>max(.04,4*sigma)
    assert len(E['1340608','primary'])==15
    assert sum(a['used_for_clock'] for a in E['1340608','primary'])==7
    print('Verified',len(D),'targets,',len(targets),'clocks,',sum(map(len,E.values())),'windows')
if __name__=='__main__':verify()
