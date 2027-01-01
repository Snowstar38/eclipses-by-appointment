#include <math.h>
#include <string.h>
/* box search of one stretch of light, y in units of its noise; D[j]: fall of chi2 by the best box (dips only) at frequency f0+j*df */
void bls(const double*t,const double*y,int n,double f0,double df,int nf,float*D){
 enum{M=80};static const int WD[8]={1,2,3,4,5,7,9,12};float s[2*M+1],c[2*M+1];float S[M],N[M],tot=0,nn=n;
 for(int i=0;i<n;i++)tot+=y[i];
 for(int j=0;j<nf;j++){double f=f0+j*df;memset(S,0,sizeof S);memset(N,0,sizeof N);
  for(int i=0;i<n;i++){double p=t[i]*f;p-=(int)p;int b=(int)(p*M);S[b]+=y[i];N[b]+=1;}
  s[0]=c[0]=0;for(int k=0;k<2*M;k++){int q=k<M?k:k-M;s[k+1]=s[k]+S[q];c[k+1]=c[k]+N[q];}
  float best=0;
  for(int v=0;v<8;v++){int w=WD[v];float mx=0;for(int k=0;k<M;k++){float m=c[k+w]-c[k],a=s[k+w]-s[k];float o=nn-m;float d=a*nn-tot*m;float q=d*d/(m*o*nn+1e-3f);q=(m<4.5f||d>=0)?0:q;mx=q>mx?q:mx;}if(mx>best)best=mx;}
  D[j]=best;}
}
