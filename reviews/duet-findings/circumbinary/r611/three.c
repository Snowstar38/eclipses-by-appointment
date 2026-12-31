#include <math.h>
/* three point masses, G=4pi^2 AU^3/yr^2/Msun in days; velocity Verlet 4th order (Forest-Ruth); writes sky-x and z separation of star2-star1 crossing times */
#define N 3
static double G=2.9591220828559e-4;
static void acc(const double*m,double x[N][3],double a[N][3]){for(int i=0;i<N;i++)for(int k=0;k<3;k++)a[i][k]=0;for(int i=0;i<N;i++)for(int j=i+1;j<N;j++){double d[3],r2=0;for(int k=0;k<3;k++){d[k]=x[j][k]-x[i][k];r2+=d[k]*d[k];}double r3=G/(r2*sqrt(r2));for(int k=0;k<3;k++){a[i][k]+=m[j]*r3*d[k];a[j][k]-=m[i]*r3*d[k];}}}
/* returns number of conjunctions; t0 start, h step (signed), n steps; out: time, kind(1 star2 in front (z>0), -1 behind). z toward observer; time as seen incl. light travel of the pair's centre */
int run(const double*m,double*s,double t0,double h,int n,double*out,int max){
 double x[N][3],v[N][3],a[N][3];for(int i=0;i<N;i++)for(int k=0;k<3;k++){x[i][k]=s[6*i+k];v[i][k]=s[6*i+3+k];}
 double th=1/(2-cbrt(2.));double c[4]={th/2,(1-th)/2,(1-th)/2,th/2},d[3]={th,1-2*th,th};int c0=0;double t=t0;
 double p=x[1][0]-x[0][0];
 for(int q=0;q<n;q++){double px=x[1][0]-x[0][0],pv=v[1][0]-v[0][0];
  for(int u=0;u<4;u++){for(int i=0;i<N;i++)for(int k=0;k<3;k++)x[i][k]+=c[u]*h*v[i][k];if(u<3){acc(m,x,a);for(int i=0;i<N;i++)for(int k=0;k<3;k++)v[i][k]+=d[u]*h*a[i][k];}}
  t+=h;double nx=x[1][0]-x[0][0],nv=v[1][0]-v[0][0];
  if((px<0)!=(nx<0)&&c0<max){double f=px/(px-nx);for(int w=0;w<8;w++){double f2=f*f,f3=f2*f;double H=(2*f3-3*f2+1)*px+(f3-2*f2+f)*h*pv+(3*f2-2*f3)*nx+(f3-f2)*h*nv;double D=(6*f2-6*f)*px+(3*f2-4*f+1)*h*pv+(6*f-6*f2)*nx+(3*f2-2*f)*h*nv;f-=H/D;}
   double M=m[0]+m[1];double zc=(m[0]*x[0][2]+m[1]*x[1][2])/M;out[2*c0]=t-h+f*h-zc/173.1446;out[2*c0+1]=(x[1][2]>x[0][2])?1:-1;c0++;}
 }
 for(int i=0;i<N;i++)for(int k=0;k<3;k++){s[6*i+k]=x[i][k];s[6*i+3+k]=v[i][k];}
 return c0;}
