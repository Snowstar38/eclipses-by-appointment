/* Light of a giant and a close pair on Kepler orbits, limb-darkened discs, light travel time.  gcc -O3 -shared -fPIC -o three.so three.c -lm */
#include <math.h>
#define PI 3.14159265358979323846
static double lens(double d,double a,double b){ if(d>=a+b) return 0; double m=a<b?a:b; if(d<=fabs(a-b)) return PI*m*m;
 double x=(d*d+a*a-b*b)/(2*d*a),y=(d*d+b*b-a*a)/(2*d*b); return a*a*(acos(x)-x*sqrt(1-x*x))+b*b*(acos(y)-y*sqrt(1-y*y)); }
#define K 24
static double rk[K+1],ik[K]; static int init=0;
static void setup(void){ for(int k=0;k<=K;k++){ double s=sin(PI/2*k/K); rk[k]=s; } for(int k=0;k<K;k++) ik[k]=sqrt(1-(rk[k]*rk[k]+rk[k+1]*rk[k+1])/2); init=1; }
/* share of the light of a disc (radius R, darkening u) hidden by a disc of radius p at distance d */
static double hid(double d,double R,double u,double p){ if(d>=R+p) return 0; if(p>=d+R) return 1; double o=0,l0=0,N=PI*R*R*(1-u/3); 
 for(int k=0;k<K;k++){ double r=R*rk[k+1]; double l=(d>=r+p)?0:lens(d,r,p); o+=(1-u*(1-ik[k]))*(l-l0); l0=l; } return o/N; }
static double sb(double d,double R,double u){ double x=d/R; if(x>=1) return 0; return (1-u*(1-sqrt(1-x*x)))/(PI*R*R*(1-u/3)); }
/* p: 0 M1 1 Ma 2 Mb 3 Pin 4 tin 5 Po 6 Tfront 7 e 8 w1(giant) 9 io 10 ii 11 dOm 12 R1 13 Ra 14 Rb 15 L1 16 La 17 Lb 18 u1 19 us ; times t, exposure ex (d), ns samples */
int light(const double*p,const double*t,const double*ex,int n,int ns,double*out,double*lag,double*posn){
 if(!init) setup();
 double M1=p[0],Ma=p[1],Mb=p[2],Mp=Ma+Mb,M=M1+Mp,Pi=p[3],Po=p[5],e=p[7],wp=p[8]+PI,io=p[9],ii=p[10],dO=p[11];
 double A=4.20828*cbrt(Po*Po*M),a=4.20828*cbrt(Pi*Pi*Mp),C=2.32061/86400.; /* solar radii; light crosses one in 2.32 s */
 double nu0=-PI/2-wp,E0=2*atan(sqrt((1-e)/(1+e))*tan(nu0/2)),Mc=E0-e*sin(E0);
 double cw=cos(wp),sw=sin(wp);
 double ci=cos(io),si=sin(io),cj=cos(ii),sj=sin(ii),cO=cos(dO),sO=sin(dO);
 for(int i=0;i<n;i++){ double f=0,U[2],V[2],Z[2],T2[2];
  for(int q=0;q<2;q++){ double tt=t[i]+ex[i]*(q-.5),z=i?lag[i-1]/(M1/M*C):0,X=0,Y=0,td=tt-z*M1/M*C;      /* the wide orbit at both ends of the exposure */
   for(int it=0;it<2;it++){ double m=fmod(2*PI*(td-p[6])/Po+Mc,2*PI),E=m+e*sin(m); for(int w=0;w<5;w++) E-=(E-e*sin(E)-m)/(1-e*cos(E));
     double cE=cos(E),sE=sin(E),r=A*(1-e*cE),xx=A*(cE-e),yy=A*sqrt(1-e*e)*sE; X=xx*cw-yy*sw;Y=(xx*sw+yy*cw); z=Y*si;Y*=ci; td=tt-z*M1/M*C; (void)r; }
   U[q]=X;V[q]=Y;Z[q]=z;T2[q]=td; }
  { double X=(U[0]+U[1])/2,Y=(V[0]+V[1])/2,z=(Z[0]+Z[1])/2; lag[i]=z*M1/M*C; posn[i]=sqrt(X*X+Y*Y)/p[12]*(z<0?1:-1); }
  int n_=ns; { double ph=2*PI*((T2[0]+T2[1])/2-p[4])/Pi,sep=a*hypot(sin(ph),cos(ph)*cj); if(fabs(posn[i])*p[12]>p[12]+a+p[13]+p[14] && sep-PI*a*ex[i]/Pi>p[13]+p[14]) { out[i]=1; continue; } }
  for(int s=0;s<n_;s++){ double g=(s+.5)/n_,X=U[0]+(U[1]-U[0])*g,Y=V[0]+(V[1]-V[0])*g,z=Z[0]+(Z[1]-Z[0])*g,td=T2[0]+(T2[1]-T2[0])*g;
   double ph=2*PI*(td-p[4])/Pi,x0=-a*sin(ph),y0=a*cos(ph)*cj,zz=a*cos(ph)*sj; /* a minus b; a behind at phase 0; dOm 0 is the same way round as the wide orbit */
   double x=x0*cO-y0*sO,y=x0*sO+y0*cO; double xa=X+x*Mb/Mp,ya=Y+y*Mb/Mp,xb=X-x*Ma/Mp,yb=Y-y*Ma/Mp; double dab=hypot(x,y),da=hypot(xa,ya),db=hypot(xb,yb);
   double ha=0,hb=0,h1=0; int af=zz<0; /* a nearer */
   if(dab<p[13]+p[14]){ if(af) hb=hid(dab,p[14],p[19],p[13]); else ha=hid(dab,p[13],p[19],p[14]); }
   if(z<0){ double oa=hid(da,p[12],p[18],p[13]),ob=hid(db,p[12],p[18],p[14]); h1=oa+ob;
     if(oa>0&&ob>0&&dab<p[13]+p[14]){ double l=lens(dab,p[13],p[14]); /* middle of the shared piece */ double w=(dab*dab+p[13]*p[13]-p[14]*p[14])/(2*dab*dab+1e-12); if(w<0)w=0;if(w>1)w=1; double cx=xa+(xb-xa)*w,cy=ya+(yb-ya)*w; h1-=l*sb(hypot(cx,cy),p[12],p[18]); } }
   else { double oa=hid(da,p[13],p[19],p[12]),ob=hid(db,p[14],p[19],p[12]); ha=1-(1-ha)*(1-oa);hb=1-(1-hb)*(1-ob); }
   f+=1-p[15]*h1-p[16]*ha-p[17]*hb; }
  out[i]=f/ns; }
 return 0; }
