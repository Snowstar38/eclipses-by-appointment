import sys, numpy as np
sys.path.insert(0, '/home/user/work/agent_scripts/b15'); import lc
t, f, s, g = lc.load(sys.argv[1])
for sec in sorted(set(s)):
    m = s == sec
    for gg in sorted(set(g[m])):
        mm = m & (g == gg)
        print(f's{sec} seg{gg}: {t[mm].min():.3f}-{t[mm].max():.3f} n={mm.sum()} min {(f[mm].min()-1)*1e3:.1f} ppt at {t[mm][f[mm].argmin()]:.3f}; 1st/99th pct {(np.percentile(f[mm],1)-1)*1e3:.1f}/{(np.percentile(f[mm],99)-1)*1e3:.1f}')
