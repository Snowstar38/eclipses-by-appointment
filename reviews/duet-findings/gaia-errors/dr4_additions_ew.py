"""e and w from the eclipses (secondary phase and the secondary-to-primary duration ratio, i = 90 deg and equal chords assumed) for the eccentric additions whose secondary misses DR4 by 3 sigma; grid over e, w with 0.002 in phase and 10% in the ratio. Run: python3 dr4_additions_ew.py > dr4-additions-ew-output.txt"""
import numpy as np,csv,json
import os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','2026-12-19-dr4-adjudication')+'/'
p={r['tic']:r for r in csv.DictReader(open(A+'orbits/physical.csv',encoding='utf-8-sig'))}
o={r['tic']:r for r in csv.DictReader(open(A+'orbits/orbit-inputs.csv',encoding='utf-8-sig'))}
def nu2M(v,e):
    E=2*np.arctan2(np.sqrt(1-e)*np.sin(v/2),np.sqrt(1+e)*np.cos(v/2)); return ((E-e*np.sin(E))/(2*np.pi))%1
def model(e,w,s):
    vs=(np.pi/2 if s=='A' else 3*np.pi/2)-w; vo=vs+np.pi
    ph=(nu2M(vo,e)-nu2M(vs,e))%1
    r=lambda v:(1-e*e)/(1+e*np.cos(v))
    return ph,r(vo)/r(vs)
E,W=np.meshgrid(np.linspace(0,0.9,451),np.radians(np.linspace(0,360,721)))
for t in '81104046 85652842 422740659 4705330 244873042'.split():
    ph_m=float(p[t]['predicted_secondary'])+float(p[t]['secondary_delta']); ph_m%=1
    f=json.load(open(A+f'../2026-12-19-dr4-fold-review/stars/{t}/phot.json')); Tr=f['secondary_fit']['T14_h']/f['T14_h']
    s=p[t]['conjunction']
    ph,rr=model(E,W,s)
    chi=((ph-ph_m)/0.002)**2+((np.log(rr)-np.log(Tr))/0.1)**2
    k=np.unravel_index(np.argmin(chi),chi.shape)
    ok=chi<chi.min()+4
    e0,w0=float(o[t]['eccentricity']),float(o[t]['arg_periastron'])
    print(f"TIC {t}: phase {ph_m:.4f}, T14 ratio {Tr:.2f} -> e {E[k]:.3f} (range {E[ok].min():.2f}-{E[ok].max():.2f}), w {np.degrees(W[k]):.0f} ({np.degrees(W[ok]).min():.0f}-{np.degrees(W[ok]).max():.0f}); DR4 e {e0:.3f}±{float(o[t]['eccentricity_error']):.3f} w {w0:.0f}±{float(o[t]['arg_periastron_error']):.0f}; DR4 model phase/ratio {model(e0,np.radians(w0),s)}")
