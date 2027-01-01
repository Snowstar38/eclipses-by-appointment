/* Height of a box of length T (days) centred on each g, fitted together with a polynomial (order `ord`) over the box and W days of light on either side.
   gcc -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC box.c -o box.so -lm */
#include <math.h>
#include <string.h>
static int lb(const double*t,int n,double x){int a=0,b=n;while(a<b){int m=(a+b)/2;if(t[m]<x)a=m+1;else b=m;}return a;}
static int solve(double*A,double*b,int n){for(int i=0;i<n;i++){int p=i;for(int r=i+1;r<n;r++)if(fabs(A[r*n+i])>fabs(A[p*n+i]))p=r;if(fabs(A[p*n+i])<1e-9)return 0;
  if(p!=i){for(int c=0;c<n;c++){double q=A[i*n+c];A[i*n+c]=A[p*n+c];A[p*n+c]=q;}double q=b[i];b[i]=b[p];b[p]=q;}
  for(int r=i+1;r<n;r++){double f=A[r*n+i]/A[i*n+i];for(int c=i;c<n;c++)A[r*n+c]-=f*A[i*n+c];b[r]-=f*b[i];}}
  for(int i=n-1;i>=0;i--){for(int c=i+1;c<n;c++)b[i]-=A[i*n+c]*b[c];b[i]/=A[i*n+i];}return 1;}
void box(const double*t,const double*f,int n,double T,double W,double dt,int ord,const double*g,int m,double*y,double*e){
  double L=.55*T+W;int K=ord+1,N=K+1;
  for(int i=0;i<m;i++){double c=g[i],P[9]={0},Q[9]={0},v[9]={0},s=0,ff=0;int ni=0,nl=0,nr=0,nt=0;y[i]=e[i]=NAN;
    int a=lb(t,n,c-L),b=lb(t,n,c+L),bad=0;double r0=.5*T+.2;
    for(int j=a;j+1<b;j++)if(t[j+1]-t[j]>.13&&t[j+1]>c-r0&&t[j]<c+r0){bad=1;break;}
    if(bad)continue;              /* no gap inside the box or within 5 hours of its edges */
    for(int j=a;j<b;j++){double x=(t[j]-c)/L,ax=fabs(t[j]-c);if(ax>=.5*T&&ax<=.55*T)continue;int in=ax<.5*T;double p=1;nt++;ff+=f[j]*f[j];
      for(int k=0;k<2*K-1;k++){P[k]+=p;if(k<K){v[k]+=p*f[j];if(in)Q[k]+=p;}p*=x;}if(in){ni++;s+=f[j];}else if(x<0)nl++;else nr++;}
    if(nl<.55*W/dt||nr<.55*W/dt||ni<.7*T/dt||ni<3)continue;
    double A[81],B[9];for(int r=0;r<K;r++){for(int q=0;q<K;q++)A[r*N+q]=P[r+q];A[r*N+K]=A[K*N+r]=Q[r];B[r]=v[r];}A[K*N+K]=ni;B[K]=s;double V[9];memcpy(V,B,sizeof B);
    if(!solve(A,B,N))continue;double r2=ff;for(int k=0;k<N;k++)r2-=B[k]*V[k];y[i]=B[K];e[i]=sqrt(fmax(r2,1e-14)/(nt-N)/ni);}}
