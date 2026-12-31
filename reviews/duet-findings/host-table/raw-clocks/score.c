#include <math.h>
/* V,E: box depth and error on a 0.01-d grid from t0 (NaN where unseen); score of one clock */
double score(const float*V,const float*E,int m,double t0,double P,double c,double ref,int*hit,int*n){double s=0;*hit=*n=0;double x=(c-t0)*100;P*=100;double k=ceil(-x/P);for(double u=x+k*P;u<m;u+=P){int i=(int)(u+.5);if(i<0||i>=m||V[i]!=V[i])continue;double v=V[i];if(v>ref)v=ref;if(v<-ref)v=-ref;double e2=E[i]*E[i]+.0144*ref*ref;s+=(2*ref*v-ref*ref)/e2;(*n)++;if(V[i]>.4*ref)(*hit)++;}return s;}
int scan(const float*V,const float*E,int m,double t0,double f0,double df,int nf,double c,double ref,float*S){for(int j=0;j<nf;j++){int a,b;S[j]=score(V,E,m,t0,1/(f0+j*df),c,ref,&a,&b);}return nf;}
