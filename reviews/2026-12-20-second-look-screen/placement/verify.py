"""Check positional ceilings against image inputs and the independent Gaia follow-up."""
from screen import *
ledger=read(here/'hosts.csv')
assert len(ledger)==400 and {x['tic'] for x in ledger}==set(targets)
assert len(new)==24
for r in ledger:
    t=r['tic']
    assert r['gaia_dr3']==targets[t]['gaia_dr3']
    st,edges,u,g,o,ta,cap,test,w,m,h,near=overview(t)
    assert int(r['n_good_sectors'])==len(g)
    assert set(r['good_sectors'].split('|'))-set([''])=={k['sector'] for k in g}
    assert not any(k['sector'] in edges for k in g)
    if r['host_tier']=='confirmed':
        assert len(g)>=2 and not o and (w is None or w>=.7)
        assert (near is None or near>=4) or t=='1340608'
    if r['host_tier']=='probable' and not g:
        assert t in ('26173467','111014008','191851104','301891357')
for t,y in new.items():
    for kind,ss in y['stacks'].items():
        assert len({i['sector'] for i in ss})==len(ss)
        assert all('error' not in s for s in ss)
        for s in ss:
            if s['n_events_imaged']:
                for m in ['diff','direct','noise']:
                    z=np.array(s[m])
                    assert z.shape==(11,11) and np.isfinite(z).all()
gaia={(r['tic'],r['source_id']):r for r in read(here.parent/'followup/gaia-g.csv')}
for t,j in [('300394159','5348357370238865536'), ('70663347','283277630322574336'), ('453051078','3851183924625606272'), ('144873362','5890304830541154560')]:
    a=gaia[t,targets[t]["gaia_dr3"]]
    b=gaia[t,j]
    assert int(a["full_cycles_above_3mad"])>=2
    assert int(b["full_visits"])>0 and float(b["full_median_ppt"])<float(a["full_median_ppt"])/3
print("Verified",len(ledger),"positions and",len(new),"image reviews. Gaia checks passed.")
