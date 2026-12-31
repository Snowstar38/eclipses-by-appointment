"""How heavy the smaller body may be: the joint fit with its weight held -> weigh-output.txt.   python3 weigh.py"""
from full import *
if __name__=='__main__':
    J_=json.load(open(H+'full.json'));p=np.array(J_['p']);C=np.array(J_['C']);sl=C[:19,19]/C[19,19];G_=[-60.,-30.,0.,15.,30.,45.,60.,80.,100.,130.,170.,250.]
    with ProcessPoolExecutor(4) as pp: Z=list(pp.map(fit,[(np.r_[p[:19]+sl*(x-p[19]),x],x,25) for x in G_]))
    c0=min(b[0] for _,b in Z);L=['weight held (Earths): chi2 above the best '+' '.join('%.0f:%.1f'%(m_,b[0]-c0) for m_,b in Z),'P at each: '+' '.join('%.3f'%b[1][12] for _,b in Z)];print('\n'.join(L));open(H+'weigh-output.txt','w').write('\n'.join(L)+'\n')
