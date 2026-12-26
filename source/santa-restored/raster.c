#include <math.h>
#define min3(x,y,z) (fmin((x),fmin(y,z)))
#define max3(x,y,z) (fmax((x),fmax(y,z)))
void render(int W,int H, double *v,int *f,int n, int *out,double *Z,double *bar){
 for(int i=0; i<n; i++){
  const double *a=v+3*f[3*i],*b=v+3*f[3*i+1],*c=v+3*f[3*i+2];
  double ax=b[0]-a[0],bx=c[0]-a[0],ay=b[1]-a[1],by=c[1]-a[1];
  double det=ax*by-ay*bx;
  if(fabs(det)<1e-11)continue;
  int l=fmax(0,ceil(min3(a[0],b[0],c[0]))),r=fmin(W-1,floor(max3(a[0],b[0],c[0])));
  int lo=fmax(0,ceil(min3(a[1],b[1],c[1]))),hi=fmin(H-1,floor(max3(a[1],b[1],c[1])));
  for(int y=lo;y<=hi;y++) for(int x=l;x<=r;x++){
   double u=((x-a[0])*by-(y-a[1])*bx)/det, h=(ax*(y-a[1])-ay*(x-a[0]))/det,t=1-u-h;
   if(u>=-1e-8&&h>=-1e-8&&t>=-1e-8){
    double val=u*b[2]+h*c[2]+t*a[2];int k=y*W+x;
    if(Z[k]>val){Z[k]=val;out[k]=i;bar[3*k]=t;bar[3*k+1]=u;bar[3*k+2]=h;}
   }
  }
 }
}
