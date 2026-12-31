#include <math.h>
#include <string.h>
#define G 2.959122082855911e-4
#define AU 499.004784
/* three bodies, 4th-order (PEFRL) leaps; r in au, t in days. z towards the observer */
static void acc(const double*m,double r[3][3],double a[3][3]){int i,j,k;memset(a,0,72);for(i=0;i<3;i++)for(j=i+1;j<3;j++){double d[3],s=0;for(k=0;k<3;k++){d[k]=r[j][k]-r[i][k];s+=d[k]*d[k];}s=G/(s*sqrt(s));for(k=0;k<3;k++){a[i][k]+=m[j]*s*d[k];a[j][k]-=m[i]*s*d[k];}}}
static void leap(const double*m,double r[3][3],double v[3][3],double h){const double x=.1786178958448091,l=-.2123418310626054,c=-.06626458266981849;double a[3][3];int i;double*R=&r[0][0],*V=&v[0][0],*A=&a[0][0];
#define D(w) for(i=0;i<9;i++)R[i]+=(w)*h*V[i]
#define K(w) acc(m,r,a);for(i=0;i<9;i++)V[i]+=(w)*h*A[i]
D(x);K((1-2*l)/2);D(c);K(l);D(1-2*(c+x));K(l);D(c);K((1-2*l)/2);D(x);}
static double hid(double d,double k,double u){/* light share of a unit disc (linear law u) hidden by disc k at d */
 if(d>=1+k)return 0;static const double X[12]={-.9815606342467192,-.9041172563704749,-.7699026741943047,-.5873179542866175,-.3678314989981802,-.1252334085114689,.1252334085114689,.3678314989981802,.5873179542866175,.7699026741943047,.9041172563704749,.9815606342467192},W[12]={.0471753363865118,.1069393259953184,.1600783285433462,.2031674267230659,.2334925365383548,.2491470458134028,.2491470458134028,.2334925365383548,.2031674267230659,.1600783285433462,.1069393259953184,.0471753363865118};
 double lo=d>k?d-k:0,s=0;if(lo>=1)return 0;/* integrate in r=1-(1-lo)*(1-x)^2 -like: use mu */ double mh=sqrt(1-lo*lo);int i;for(i=0;i<12;i++){double mu=.5*mh*(X[i]+1),w=.5*mh*W[i],r=sqrt(1-mu*mu),I=(1-u*(1-mu))*mu;if(r+d<=k)s+=w*I;else if(r<d+k){double c=(r*r+d*d-k*k)/(2*r*d);if(c<1)s+=w*I*acos(c<-1?-1:c)/M_PI;}}return s/(.5-u/6);}
/* st: 18 numbers (r,v) at t0; T sorted barycentric times; returns light of pair 0,1 with third body light */
int run(const double*m,const double*st,double t0,double h,const double*T,const double*ex,int n,const double*R,const double*L,const double*u,double*out,double*rv,double*sepz){
 double r[3][3],v[3][3];int dir,i,q;double ri[3]={R[0]/215.032,R[1]/215.032,R[2]/215.032},Lt=L[0]+L[1]+L[2]+L[3];int s0=0;while(s0<n&&T[s0]<t0)s0++;
 for(dir=0;dir<2;dir++){memcpy(r,st,72);memcpy(v,st+9,72);double t=t0,H=dir?-h:h;for(q=dir?s0-1:s0;dir?q>=0:q<n;q+=dir?-1:1){int ns=ex[q]>.01?3:1,j;double S=0;while(dir?t-h>T[q]+.03:t+h<T[q]-.03){leap(m,r,v,H);t+=H;}
  for(j=0;j<ns;j++){double tt=T[q]+(ns>1?(j-1)*ex[q]/3:0),a[3][3],b[3][3];memcpy(a,r,72);memcpy(b,v,72);double z=(m[0]*a[0][2]+m[1]*a[1][2])/(m[0]+m[1]);double te=tt+z*AU/86400;double dt=te-t;int nn=(int)ceil(fabs(dt)/h);if(nn<1)nn=1;for(i=0;i<nn;i++)leap(m,a,b,dt/nn);
   double lost=0;int p,w;for(p=0;p<3;p++)for(w=p+1;w<3;w++){double dx=a[w][0]-a[p][0],dy=a[w][1]-a[p][1],d=sqrt(dx*dx+dy*dy);if(d<ri[p]+ri[w]){int f=a[p][2]>a[w][2]?w:p,o=f==w?p:w;lost+=L[f]*hid(d/ri[f],ri[o]/ri[f],u[f]);}}
   S+=1-lost/Lt;if(j==ns/2){double dx=a[1][0]-a[0][0],dy=a[1][1]-a[0][1];sepz[2*q]=sqrt(dx*dx+dy*dy)*215.032;sepz[2*q+1]=a[1][2]-a[0][2];rv[3*q]=-b[0][2]*1731.45684;rv[3*q+1]=-b[1][2]*1731.45684;rv[3*q+2]=-b[2][2]*1731.45684;}}
  out[q]=S/ns;}}
 return 0;}
/* states at sorted times (one direction from t0) */
int states(const double*m,const double*st,double t0,double h,const double*T,int n,double*out){double r[3][3],v[3][3],t=t0;int q;memcpy(r,st,72);memcpy(v,st+9,72);for(q=0;q<n;q++){double d=T[q]-t;int k=(int)ceil(fabs(d)/h),i;if(k){for(i=0;i<k;i++)leap(m,r,v,d/k);}t=T[q];memcpy(out+18*q,r,72);memcpy(out+18*q+9,v,72);}return 0;}
/* deepest eclipse of the pair near every conjunction from t0 on: for each inner half-turn, time, projected gap (Rsun), sign of z (star 1 behind = -) */
int passes(const double*m,const double*st,double t0,double h,double t1,int nmax,double*out){double r[3][3],v[3][3],t=t0;int n=0;double pz=0,ps=0,pt=0,pps=0;double H=t1<t0?-h:h;memcpy(r,st,72);memcpy(v,st+9,72);int k=0;while((H>0?t<t1:t>t1)&&n<nmax){leap(m,r,v,H);t+=H;double dx=r[0][0]-r[1][0],dy=r[0][1]-r[1][1],s=dx*dx+dy*dy,z=r[0][2]-r[1][2];if(k>1&&ps<pps&&ps<=s){double c=pps-2*ps+s,u=c>0?.5*(pps-s)/c:0;double sm=ps-.25*(pps-s)*u;double zz=(m[0]*r[0][2]+m[1]*r[1][2])/(m[0]+m[1]);out[3*n]=pt+u*H-zz*AU/86400;out[3*n+1]=sqrt(sm>0?sm:0)*215.032;out[3*n+2]=pz;n++;}pps=ps;ps=s;pz=z;pt=t;k++;}return n;}
void hidv(const double*d,const double*k,int n,double u,double*o){for(int i=0;i<n;i++)o[i]=hid(d[i],k[i],u);}
