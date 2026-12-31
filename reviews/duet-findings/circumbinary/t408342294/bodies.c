#include <math.h>
#include <string.h>
#define G 2.959122082855911e-4
#define RS 215.032
#define LT 173.14463
#define NM 5
/* two stars (0, 1) and up to three dark bodies under gravity, 4th-order leaps (PEFRL); au, days; z towards the observer. Quadratic limb darkening on both stars. */
static void acc(int N,const double*m,double r[NM][3],double a[NM][3]){int i,j,k;memset(a,0,sizeof(double)*3*NM);for(i=0;i<N;i++)for(j=i+1;j<N;j++){if(i>1&&m[i]<1e-7&&m[j]<1e-7)continue;double d[3],s=0;for(k=0;k<3;k++){d[k]=r[j][k]-r[i][k];s+=d[k]*d[k];}s=G/(s*sqrt(s));for(k=0;k<3;k++){a[i][k]+=m[j]*s*d[k];a[j][k]-=m[i]*s*d[k];}}}
static void leap(int N,const double*m,double r[NM][3],double v[NM][3],double h){const double x=.1786178958448091,l=-.2123418310626054,c=-.06626458266981849;double a[NM][3];int i;double*R=&r[0][0],*V=&v[0][0],*A=&a[0][0];
#define D(w) for(i=0;i<3*N;i++)R[i]+=(w)*h*V[i]
#define K(w) acc(N,m,r,a);for(i=0;i<3*N;i++)V[i]+=(w)*h*A[i]
D(x);K((1-2*l)/2);D(c);K(l);D(1-2*(c+x));K(l);D(c);K((1-2*l)/2);D(x);}
static const double X8[8]={-.9602898564975363,-.7966664774136267,-.5255324099163290,-.1834346424956498,.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363},W8[8]={.1012285362903763,.2223810344533745,.3137066458778873,.3626837833783620,.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763};
static double Il(double r2,double u,double w){double q=1-sqrt(r2<1?1-r2:0);return 1-u*q-w*q*q;}
/* share of a disc's light hidden by a dark disc k at distance d: rings, with the ends of each piece smoothed */
static double hid(double d,double k,double u,double w){if(d>=1+k)return 0;double s=0,tot=M_PI*(1-u/3-w/6);double b[3];int n=0,p,q,i;double hi=d+k<1?d+k:1,lo=fabs(d-k);
 if(k>d){/* full rings to k-d */double e=k-d<1?k-d:1;double mu=sqrt(1-e*e);s+=2*M_PI*((1-u-w)*(1-mu*mu)/2+(u+2*w)*(1-mu*mu*mu)/3-w*(1-mu*mu*mu*mu)/4);if(e>=1)return s/tot;}
 if(lo<hi){int NS=k<.2?1:3;for(p=0;p<NS;p++){double t0=M_PI*p/NS,t1=M_PI*(p+1)/NS;for(i=0;i<8;i++){double t=.5*(t1-t0)*X8[i]+.5*(t0+t1),r=.5*(lo+hi)-.5*(hi-lo)*cos(t),dr=.5*(hi-lo)*sin(t)*.5*(t1-t0)*W8[i];double c=(r*r+d*d-k*k)/(2*r*d);c=c>1?1:c<-1?-1:c;s+=2*r*acos(c)*Il(r*r,u,w)*dr;}}}
 return s/tot;}
static double flux(int N,double r[NM][3],const double*R,double L2,const double*u){double L[2]={1,L2},lost=0;int s,j;for(s=0;s<2;s++)for(j=0;j<N;j++)if(j!=s&&r[j][2]>r[s][2]){double dx=r[j][0]-r[s][0],dy=r[j][1]-r[s][1],d=sqrt(dx*dx+dy*dy)*RS;if(d<R[s]+R[j])lost+=L[s]*hid(d/R[s],R[j]/R[s],u[2*s],u[2*s+1]);}return 1-lost/(1+L2);}
/* light at sorted times T, exposure ex */
int run(int N,const double*m,const double*st,double t0,double h,const double*T,const double*ex,int n,const double*R,double L2,const double*u,double*out){double r[NM][3],v[NM][3];int dir,q,i,j,s0=0;while(s0<n&&T[s0]<t0)s0++;
 for(dir=0;dir<2;dir++){memcpy(r,st,24*N);memcpy(v,st+3*N,24*N);double t=t0,H=dir?-h:h;for(q=dir?s0-1:s0;dir?q>=0:q<n;q+=dir?-1:1){while(dir?t-h>T[q]+.03:t+h<T[q]-.03){leap(N,m,r,v,H);t+=H;}
  int ns=ex[q]>.01?7:3;double S=0;for(j=0;j<ns;j++){double tt=T[q]+(j-(ns-1)/2.)*ex[q]/ns,a[NM][3],b[NM][3];memcpy(a,r,sizeof a);memcpy(b,v,sizeof b);double z=(m[0]*a[0][2]+m[1]*a[1][2])/(m[0]+m[1]),dt=tt+z/LT-t;leap(N,m,a,b,dt);S+=flux(N,a,R,L2,u);}out[q]=S/ns;}}return 0;}
/* crossings of star 1 (kind 0) by body N-1 between t0 and t1: time, projected gap in Rsun, relative speed Rsun/d, z sign (+ in front) */
int cross(int N,const double*m,const double*st,double t0,double h,double t1,int star,double*out,int max){double r[NM][3],v[NM][3];memcpy(r,st,24*N);memcpy(v,st+3*N,24*N);double t=t0,H=t1<t0?-h:h;int n=0,b=N-1;double p=(r[b][0]-r[star][0])*(v[b][0]-v[star][0])+(r[b][1]-r[star][1])*(v[b][1]-v[star][1]);
 while((H>0?t<t1:t>t1)&&n<max){leap(N,m,r,v,H);t+=H;double dx=r[b][0]-r[star][0],dy=r[b][1]-r[star][1],ux=v[b][0]-v[star][0],uy=v[b][1]-v[star][1],q=dx*ux+dy*uy;
  if((H>0?(p<0&&q>=0):(p>0&&q<=0))&&r[b][2]>r[star][2]){double a[NM][3],c[NM][3];memcpy(a,r,sizeof a);memcpy(c,v,sizeof c);double tt=t;int i;for(i=0;i<4;i++){dx=a[b][0]-a[star][0];dy=a[b][1]-a[star][1];ux=c[b][0]-c[star][0];uy=c[b][1]-c[star][1];double dt=-(dx*ux+dy*uy)/(ux*ux+uy*uy);if(dt>.3)dt=.3;if(dt<-.3)dt=-.3;leap(N,m,a,c,dt);tt+=dt;}
   dx=a[b][0]-a[star][0];dy=a[b][1]-a[star][1];ux=c[b][0]-c[star][0];uy=c[b][1]-c[star][1];out[4*n]=tt-(m[0]*a[0][2]+m[1]*a[1][2])/(m[0]+m[1])/LT;out[4*n+1]=sqrt(dx*dx+dy*dy)*RS;out[4*n+2]=sqrt(ux*ux+uy*uy)*RS;out[4*n+3]=(ux>0?1:-1);n++;}
  p=q;}return n;}
double hid2(double d,double k,double u,double w){return hid(d,k,u,w);}
