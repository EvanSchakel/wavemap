#include <string>
#include <dispatch/dispatch.h>
#include <cmath>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <cstdlib>
#include <cassert>
using namespace std;
constexpr int X=304,Y=352,Z=216,S=X*Y,N=S*Z, W=88,H=100,L=60,Q=W*H*L, T=896,B=8, P=2*X*Y;
int main(int argc,char**argv){
 if(argc!=3)return 2; const int band=atoi(argv[1]),scenario=atoi(argv[2]);const int periods[]={25,19,16};if(band<0||band>2)return 2;int cycle=periods[band];
 const int source=162+137*X+39*S;
 unsigned char *medium=new unsigned char[N];FILE *f=fopen("medium.raw","rb"); if(!f||fread(medium,1,N,f)!=N)return 1;fclose(f);
 float *current=new float[N](),*previous=new float[N](),*v=new float[N](),*d=new float[N]();
 float *flux=new float[2*P](),*energy=new float[Q](),*sum=new float[Q](),*timeFlux=new float[2*2*2*T/B]();
 float index[]={1,1.78,2.05,1.43,1.35,2.25,1.22,1.13,1.9,2.8,1.4};
 float loss[]={0,.082,.12,.035,.051,.25,.045,.035,.091,.39,.068};
 char dir[150];snprintf(dir,sizeof(dir),"run%d%d",band,scenario);string prefix(dir);
 for(int z=0,i=0;z<Z;z++)for(int y=0;y<Y;y++)for(int x=0;x<X;x++,i++){
  int m=medium[i];bool opening=x>=204&&x<=259&&y>=188&&y<=226;
  bool lower=z>=72&&z<=74,upper=z>=133&&z<=135;
  if(opening && ((lower&&(scenario&1))||(upper&&(scenario&2))))m=2;
  int edge=min({x,X-x-1,y,Y-y-1,z,Z-z-1});if(!edge)continue;
  float fade=max(0.f,1.f-edge/18.f),n=index[m],atten=loss[m];
  if(m==2&&((lower&&!(scenario&32))||(upper&&!(scenario&16)))){
   if((scenario&12)==4){n=1.40;atten=.042;}
   if((scenario&12)==8){n=2.47;atten=.215;}
  }
  float a=atten*(.62f+.19f*band)+.67f*fade*fade;
  v[i]=.54f*.54f/(n*n*(1+a));d[i]=(1-a)/(1+a);
 }
 assert(!medium[source]);
 FILE* stream=scenario==0?fopen((prefix+".pulse").c_str(),"wb"):nullptr;
 auto queue=dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0);
 for(int t=1;t<=T;t++){
  // Flux through two planes 10 cm above each deck, using centered spatial and temporal differences.
  dispatch_apply(48,queue,^(size_t j){
   int start=(1+j*(Z-2)/48)*S,stop=(1+(j+1)*(Z-2)/48)*S;
   for(int i=start;i<stop;i++){
    float q=current[i],lap=current[i-1]+current[i+1]+current[i-X]+current[i+X]+current[i-S]+current[i+S]-6*q;
    previous[i]=q+d[i]*(q-previous[i])+v[i]*lap;
   }
  });
  if(t<=3*cycle){float window=sinf(M_PI*t/(3*cycle));previous[source]+=sinf(2*M_PI*t/cycle)*window*window;}
  for(int k=0;k<2;k++){
   int z=k?138:77;double acc[4]={};
   for(int y=18;y<318;y++)for(int x=24;x<288;x++){
    int i=z*S+y*X+x;
    float dz=current[i+S]-current[i-S],dt=previous[i]-current[i];
    // Midpoint spatial gradient and forward time difference form a time-centered flux estimate.
    float q=-dt*(dz+previous[i+S]-previous[i-S])*.25f;
    int sign=q<0;flux[(k*2+sign)*S+y*X+x]+=fabsf(q);
    bool hole=x>=204&&x<=259&&y>=188&&y<=226;
    acc[hole*2+sign]+=fabsf(q);
   }
   for(int j=0;j<4;j++)timeFlux[((t-1)/B)*8+k*4+j]+=acc[j];
  }
  swap(current,previous);
  if(!(t%2)){
   dispatch_apply(20,queue,^(size_t j){
    for(int z=j*3;z<(j+1)*3;z++)for(int y=0;y<H;y++)for(int x=0;x<W;x++){
     int i=(18+3*z)*S+(18+3*y)*X+24+3*x,k=(z*H+y)*W+x;
     float val=current[i]*current[i];energy[k]+=val;sum[k]+=val;
    }
   });
  }
  if(!(t%B)){if(stream)fwrite(energy,sizeof(float),Q,stream);fill(energy,energy+Q,0.f);}
 }
 if(stream)fclose(stream);
 f=fopen((prefix+".raw").c_str(),"wb");fwrite(sum,sizeof(float),Q,f);fwrite(flux,sizeof(float),P*2,f);fwrite(timeFlux,sizeof(float),8*T/B,f);fclose(f);
 printf("band=%d scenario=%d source=%d peak=%g\n",band,scenario,source,*max_element(sum,sum+Q));fflush(stdout);
}
