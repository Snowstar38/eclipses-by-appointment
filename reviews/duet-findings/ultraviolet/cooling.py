"""White dwarfs of hydrogen atmosphere (Bergeron et al., Montreal, 2021; wide-companions/montreal-2021-DA.txt) as tables by mass: {mass: columns against Teff}."""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import numpy as np,pandas as pd
def tab(masses=(.4,.5,.6,.7,.8,.9,1.0,1.2)):
    L=open(F+'/wide-companions/montreal-2021-DA.txt').read().split('\n'); h=[l for l in L if l.strip().startswith('Teff')][0].split(); R=[]
    for l in L:
        v=l.split()
        if len(v)==len(h) and not l.strip().startswith(('#','Teff')): R.append([float(x) for x in v])
    d=pd.DataFrame(R,columns=[c.replace('/','') for c in h]); X={}
    for m in masses:
        r=[]
        for t,g in d.groupby('Teff'):
            g=g.sort_values('MMo')
            if len(g)>2 and g.MMo.min()<=m<=g.MMo.max(): r.append([t]+[np.interp(m,g.MMo,np.log10(g[c]) if c=='Age' else g[c]) for c in d.columns[1:]])
        X[m]=pd.DataFrame(r,columns=d.columns); X[m]['Age']=10**X[m].Age
    return X
