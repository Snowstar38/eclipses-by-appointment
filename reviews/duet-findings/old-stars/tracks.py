"""Evolutionary tracks (Hurley, Pols & Tout 2000, as shipped in COSMIC: pip install cosmic-popsynth) for 0.10-1.60 Msun at seven metallicities, on a 50-Myr grid.
Imported by the fits here; run once from the repository root:  python3 reviews/duet-findings/old-stars/tracks.py   (30 s, writes ~/.cache/duet-old/tracks.npz)"""
import os,warnings,numpy as np;warnings.filterwarnings('ignore')
C=os.path.expanduser('~/.cache/duet-old');os.makedirs(C,exist_ok=True);F=os.path.join(C,'tracks.npz');ZG=np.array([.0001,.0002,.0004,.0007,.0014,.0024,.0045,.008,.014,.022]);MG=np.r_[np.arange(.1,.7,.025),np.arange(.7,1.2,.005),np.arange(1.2,1.61,.02)];AG=np.arange(0,13801,50.)
B=dict(xi=1.0,bhflag=1,neta=0.5,windflag=3,wdflag=1,alpha1=[1.0,1.0],pts1=0.001,pts3=0.02,pts2=0.01,epsnov=0.001,hewind=0.5,ck=1000,bwind=0.0,lambdaf=0.0,mxns=3.0,beta=-1.0,tflag=1,acc2=1.5,grflag=1,remnantflag=4,ceflag=0,eddfac=1.0,ifflag=0,bconst=3000,sigma=265.0,gamma=-2.0,pisn=45.0,natal_kick_array=[[-100.0]*4+[0.0]]*2,bhsigmafrac=1.0,polar_kick_angle=90,qcrit_array=[0.0]*16,cekickflag=2,cehestarflag=0,cemergeflag=0,ecsn=2.25,ecsn_mlow=1.6,aic=1,ussn=0,sigmadiv=-20.0,qcflag=5,eddlimflag=0,fprimc_array=[2.0/21.0]*16,bhspinflag=0,bhspinmag=0.0,rejuv_fac=1.0,rejuvflag=0,htpmb=1,ST_cr=1,ST_tide=1,bdecayfac=1,rembar_massloss=0.5,kickflag=1,zsun=0.014,bhms_coll_flag=0,don_lim=-1,acc_lim=[-1,-1],rtmsflag=0,wd_mass_lim=1,LBV_flag=1,ce2stageflag=0,maltsev_mode=0,ppi_co_shift=0.0,ppi_extra_ml=0.0,maltsev_fallback=0.5,maltsev_pf_prob=0.1,fryer_mass_limit=0,fryer_fmix=1.0,fryer_mcrit_nsbh=5.75,mm_mu_ns=400.0,mm_mu_bh=200.0,smt_periastron_check=0,smt_q=0.0)
def make():
    from cosmic.sample.initialbinarytable import InitialBinaryTable;from cosmic.evolve import Evolve;n=len(MG);O=np.full((3,len(ZG),n,len(AG)),np.nan)
    for i,Z in enumerate(ZG):
        b=InitialBinaryTable.InitialBinaries(m1=MG,m2=[.09]*n,porb=[1e7]*n,ecc=[0.]*n,tphysf=[13800.]*n,kstar1=[0 if m<.7 else 1 for m in MG],kstar2=[0]*n,metallicity=[Z]*n)
        d=Evolve.evolve(initialbinarytable=b,BSEDict=B,dtp=50.,nproc=4)[1]
        for j,g in d.groupby('bin_num'):
            k=(g.kstar_1<=3).values;t=g.tphys.values[k];a=AG<=t.max()+1;s=np.searchsorted(MG,MG[int(j)])
            for q,c in enumerate(('rad_1','lum_1','teff_1')): v=np.interp(AG[a],t,np.log10(g[c].values[k]));O[q,i,s,a]=v
    np.savez(F,O=O)
def load():
    if not os.path.exists(F): make()
    from scipy.interpolate import RegularGridInterpolator as G
    O=np.load(F)['O'];return [G((np.log10(ZG),MG,AG/1e3),o,bounds_error=False,fill_value=np.nan) for o in O]
if __name__=='__main__':
    make();I=load();x=(np.log10(.014),1.0,4.57);print('Sun at 4.57 Gyr: R %.3f L %.3f T %.0f'%tuple(10**float(i(x)) for i in I))
