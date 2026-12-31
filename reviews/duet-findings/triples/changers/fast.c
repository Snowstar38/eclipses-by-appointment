/* best over shifts of the median-over-cycles core depth, each window levelled on its shoulders by a line */
#include <math.h>
#include <stdlib.h>
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return (x>y)-(x<y);}
static double med(double*v,int n){qsort(v,n,8,cmp);return n%2?v[n/2]:.5*(v[n/2-1]+v[n/2]);}
void meas(const double*t,const double*f,int N,double P,double T0,double h,double S,double dt,double*out){
  double step=fmax(.35*h,.4*dt);int ns=S>0?(int)(2*S/step+1e-9)+1:1;out[0]=-9;out[1]=0;out[2]=0;out[3]=9;
  double H=fmin(3.0*h+.06,.48*P),sh=1.15*h+.5*dt;if(H<sh+2.5*dt)sh=fmax(.8*h,H-3*dt);double w=fmax(.45*h,.6*dt),need=fmax(1.,.72*h/dt);
  int n0=(int)floor((t[0]-T0)/P)-1,n1=(int)ceil((t[N-1]-T0)/P)+1,nc=n1-n0+1;double*v=malloc(8*nc),*g=malloc(8*nc);char*G=calloc(nc,1);{long i0=0;for(int n=n0;n<=n1;n++){double tc=T0+n*P;int c=0;while(i0<N&&t[i0]<tc-h)i0++;for(long i=i0;i<N&&t[i]<tc+h;i++)c++;G[n-n0]=S>=.4*P||c>=fmax(1.,1.3*h/dt);}}
  for(int k=0;k<ns;k++){double u=S>0?-S+k*step:0;int m=0;long tot=0,lo=0;
    for(int n=n0;n<=n1;n++){if(!G[n-n0])continue;double tc=T0+u+n*P;while(lo>0&&t[lo]>tc-H)lo--;while(lo<N&&t[lo]<=tc-H)lo++;
      int l=0,r=0,c=0,cw=0;double s0=0,s1=0,s2=0,y0=0,y1=0;
      for(long i=lo;i<N&&t[i]<tc+H;i++){double d=t[i]-tc,a=fabs(d);if(a>sh){if(d<0)l++;else r++;s0++;s1+=d;s2+=d*d;y0+=f[i];y1+=d*f[i];}if(a<.6*h)c++;if(a<w)cw++;}
      if(l<2||r<2||c<need||!cw)continue;double D=s0*s2-s1*s1,B=(s0*y1-s1*y0)/D,A=(y0-B*s1)/s0,q=0,e=0;
      for(long i=lo;i<N&&t[i]<tc+H;i++){double d=t[i]-tc,a=fabs(d),b=A+B*d;if(a<w)q+=1-f[i]/b;if(a>sh){double z=f[i]/b-1;e+=z*z;}}
      v[m]=q/cw;g[m]=sqrt(e/s0);tot+=cw;m++;}
    if(!m)continue;double sg=0,mu=0,ss=0;for(int i=0;i<m;i++)mu+=v[i]/m;for(int i=0;i<m;i++)ss+=(v[i]-mu)*(v[i]-mu)/m;double M=med(v,m);sg=med(g,m)/sqrt(tot);
    double e2=m>2?1.25*sqrt(ss/m):0;if(M>out[0]){out[0]=M;out[1]=u;out[2]=m;out[3]=hypot(sg,e2);}}
  free(G);free(v);free(g);}
