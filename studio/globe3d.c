// Ray-marched globe with countries that rise out of the surface. gcc -O3 -march=native -ffast-math -shared -fPIC
#include <math.h>
#include <stdint.h>
#include <string.h>
typedef struct {float x,y,z;} V;
static inline V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V mad(V a,V d,float t){return (V){a.x+d.x*t,a.y+d.y*t,a.z+d.z*t};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V norm(V a){float k=1.f/sqrtf(dot(a,a));return (V){a.x*k,a.y*k,a.z*k};}
static inline int face(V p,float*u,float*v){
  float ax=fabsf(p.x),ay=fabsf(p.y),az=fabsf(p.z);
  if(ax>=ay&&ax>=az){*u=p.y/ax;*v=p.z/ax;return p.x>0?0:1;}
  if(ay>=az){*u=p.x/ay;*v=p.z/ay;return p.y>0?2:3;}
  *u=p.x/az;*v=p.y/az;return p.z>0?4:5;}
static inline int idat(const uint8_t*ids,int N,V p){float u,v;int f=face(p,&u,&v);
  int i=(int)((u+1)*.5f*N),j=(int)((v+1)*.5f*N);if(i>=N)i=N-1;if(j>=N)j=N-1;return ids[((long)f*N+j)*N+i];}
static inline V texat(const uint8_t*tx,int N,V p){float u,v;int f=face(p,&u,&v);
  float x=(u+1)*.5f*N-.5f,y=(v+1)*.5f*N-.5f;if(x<0)x=0;if(y<0)y=0;if(x>N-1.001f)x=N-1.001f;if(y>N-1.001f)y=N-1.001f;
  int i=(int)x,j=(int)y;float a=x-i,b=y-j;const uint8_t*q=tx+(((long)f*N+j)*N+i)*3;float r[3];
  for(int c=0;c<3;c++)r[c]=(q[c]*(1-a)+q[c+3]*a)*(1-b)+(q[c+N*3]*(1-a)+q[c+N*3+3]*a)*b;
  return (V){r[0]/255.f,r[1]/255.f,r[2]/255.f};}
// cam: pos, right, up, fwd (12 floats); out is RGBA8 premult-free (alpha = globe+atmosphere coverage)
void render(uint8_t*out,int W,int H,int y0,int y1,const float*cam,float f,float cx,float cy,int SS,
            const uint8_t*ids,int N,const uint8_t*tex,int TN,const uint8_t*near,int GN,
            const float*hh,const float*col,const float*mixv,const float*sun_){
  V o={cam[0],cam[1],cam[2]},R={cam[3],cam[4],cam[5]},U={cam[6],cam[7],cam[8]},F={cam[9],cam[10],cam[11]};
  V sun={sun_[0],sun_[1],sun_[2]};float hm=0;for(int i=0;i<256;i++)if(hh[i]>hm)hm=hh[i];
  float RM=1+hm+1e-4f,oo=dot(o,o);
  for(int y=y0;y<y1;y++)for(int x=0;x<W;x++){float ar=0,ag=0,ab=0,aa=0;
    int ns=SS*SS;   // s=-1: one centre ray; if it lands on smooth ground / open space, that is the pixel (no edges to anti-alias)
    for(int s=SS>1?-1:0;s<SS*SS;s++){int simple=0;
      float sx=s<0?x+.5f:x+((s%SS)+.5f)/SS,sy=s<0?y+.5f:y+((s/SS)+.5f)/SS;
      V d=norm((V){F.x*f+R.x*(sx-cx)-U.x*(sy-cy),F.y*f+R.y*(sx-cx)-U.y*(sy-cy),F.z*f+R.z*(sx-cx)-U.z*(sy-cy)});
      float b=dot(o,d),dm=oo-b*b;           // squared miss distance
      float cr=0,cg=0,cb=0,al=0;
      float D=b*b-(oo-RM*RM);
      int hit=0,g=0;V p={0,0,0};int id=0;float side=0,depth=1;if(D<-.02f)simple=1;
      if(D>0&&b<0){float sq=sqrtf(D),t0=-b-sq,t1=-b+sq;float D1=b*b-(oo-1.f);int base=D1>0;if(base)t1=-b-sqrtf(D1);
        V q0=mad(o,d,t0),q1=mad(o,d,t1);
        if(hm>0){for(int m=0;m<=8&&!g;m++){float u,v;V qm=mad(o,d,t0+(t1-t0)*m/8.f);int a=face(qm,&u,&v);int i=(int)((u+1)*.4999f*GN),j=(int)((v+1)*.4999f*GN);g|=near[(a*GN+j)*GN+i];}
          if(g){int n=(int)((t1-t0)/.0022f)+4;if(n>110)n=110;float dt=(t1-t0)/n,tp=t0;
            for(int k=0;k<=n;k++){float t=t0+dt*k;V q=mad(o,d,t);float r=sqrtf(dot(q,q));int c=idat(ids,N,q);
              if(hh[c]>1e-5f&&r<=1+hh[c]){float lo=tp,hi=t;
                for(int m=0;m<6;m++){float md=(lo+hi)*.5f;V z=mad(o,d,md);int c2=idat(ids,N,z);if(hh[c2]>1e-5f&&sqrtf(dot(z,z))<=1+hh[c2]){hi=md;c=c2;}else lo=md;}
                p=mad(o,d,hi);r=sqrtf(dot(p,p));id=c;hit=1;depth=(r-1)/hh[c];side=(1+hh[c]-r)>hh[c]*.05f+.0004f;break;}
              tp=t;}}}
        if(!hit&&base){hit=1;p=q1;id=idat(ids,N,p);if(!g&&dot(q1,d)<-.3f)simple=1;}
      }
      if(hit){V n=norm(p);float raised=hh[id]>1e-5f;V t=texat(tex,TN,p);
        float nl=dot(n,sun);float lit=.30f+.80f*(nl>0?nl:0);
        float mv=mixv[id];float lum=.3f*t.x+.55f*t.y+.15f*t.z;
        float k=.62f+.75f*lum;
        if(id==0){cr=t.x;cg=t.y;cb=t.z;V hv=norm(sub(sun,d));float sp=dot(n,hv);sp=sp>0?sp:0;sp=powf(sp,42.f)*.30f;cr=cr*lit+sp*.75f;cg=cg*lit+sp*.9f;cb=cb*lit+sp;}
        else{cr=t.x*(1-mv)+col[id*3]*k*mv;cg=t.y*(1-mv)+col[id*3+1]*k*mv;cb=t.z*(1-mv)+col[id*3+2]*k*mv;
          if(side){float w=.26f+.42f*depth;cr*=w;cg*=w;cb*=w;}
          else if(mv>.02f){ // bright rim
            float e=.0032f*sqrtf(dot(sub(p,o),sub(p,o)))*.55f;V a=norm((V){-n.y,n.x,0.0001f});V b2={n.y*a.z-n.z*a.y,n.z*a.x-n.x*a.z,n.x*a.y-n.y*a.x};int ed=0;
            ed+=idat(ids,N,mad(n,a,e))!=id;ed+=idat(ids,N,mad(n,a,-e))!=id;ed+=idat(ids,N,mad(n,b2,e))!=id;ed+=idat(ids,N,mad(n,b2,-e))!=id;
            if(ed){float w=.62f*mv;cr=cr*(1-w)+w;cg=cg*(1-w)+w*.98f;cb=cb*(1-w)+w*.92f;}}
          cr*=lit;cg*=lit;cb*=lit;}
        if(hm>0&&!side){ // shadow cast by raised neighbours
          float my=raised?hh[id]:0,sh=0;V st=sub(sun,(V){n.x*nl,n.y*nl,n.z*nl});float sl=sqrtf(dot(st,st))+1e-4f;
          for(int m=1;m<=6;m++){float g=.006f*m;V q=mad(n,st,g/sl);float hs=hh[idat(ids,N,q)];if(hs-my>g*.62f){sh=1.f-.08f*m;break;}}
          float w=1-.55f*sh;cr*=w;cg*=w;cb*=w;}
        float fr=1+dot(n,d);fr=fr<0?0:fr;fr=fr*fr*fr;if(raised)fr*=.45f;     // rim atmosphere
        cr+=.20f*fr*lit;cg+=.52f*fr*lit;cb+=1.05f*fr*lit;al=1;}
      else if(b<0){float m=sqrtf(dm>1?dm:1)-1;float g=expf(-m*16.f)*.75f+expf(-m*4.2f)*.20f;
        V pc=norm(mad(o,d,-b));float sl=.45f+.55f*dot(pc,sun);g*=sl<.15f?.15f:sl;if(g>1)g=1;cr=.25f*g;cg=.58f*g;cb=1.f*g;al=g;}
      if(s<0){if(!simple)continue;ar=cr;ag=cg;ab=cb;aa=al;ns=1;break;}
      ar+=cr;ag+=cg;ab+=cb;aa+=al;}
    float iv=255.f/ns;uint8_t*q=out+((long)(y-y0)*W+x)*4;float v;
    v=ar*iv;q[0]=v>255?255:v;v=ag*iv;q[1]=v>255?255:v;v=ab*iv;q[2]=v>255?255:v;v=aa*iv;q[3]=v>255?255:v;
  }}
