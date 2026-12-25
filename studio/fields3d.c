// Aerial farmland renderer: a detailed heightfield (crops, trees, houses) cut into nested zones that can lift as slabs.
// Ray-marched with sun shadows, ambient occlusion and soil sides. See fields3d.py.
#include <math.h>
#include <stdint.h>
#include <string.h>
#define MZ 4
typedef struct {
  int n, sn, tn, nm;            // detail grid, sdf grid, tile grid, mip count
  float size;                   // world size (units), centred on 0,0
  const uint8_t *d;             // detail height, 1/12 unit
  const uint8_t *ao;            // baked AO 0..255
  const uint8_t *alb[6];        // albedo mips
  const float *sdf[3];          // signed distance to zone borders 1..3 (<0 inside)
  const uint8_t *tmax;          // per tile max detail
  const uint8_t *tzone;         // per tile zone bit mask
} World;
static inline float clampf(float x, float a, float b){ return x<a?a:x>b?b:x; }
static inline int mir(int i, int n){ int p=2*n; i%=p; if(i<0) i+=p; return i<n?i:p-1-i; }
static inline float hash(int x,int y){ uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u; h=(h^(h>>13))*1274126177u; return ((h^(h>>16))&0xffff)/65535.f; }
static float vnoise(float x,float y){ int i=(int)floorf(x), j=(int)floorf(y); float u=x-i,v=y-j; u=u*u*(3-2*u); v=v*v*(3-2*v);
  return (hash(i,j)*(1-u)+hash(i+1,j)*u)*(1-v)+(hash(i,j+1)*(1-u)+hash(i+1,j+1)*u)*v; }
static inline float detail(const World*w,float x,float y){
  float g=w->n/w->size, u=(x+w->size*.5f)*g-.5f, v=(y+w->size*.5f)*g-.5f;
  int i=(int)floorf(u), j=(int)floorf(v); float a=u-i,b=v-j; int n=w->n;
  int i0,i1,j0,j1; if(i>=0&&j>=0&&i<n-1&&j<n-1){i0=i;i1=i+1;j0=j;j1=j+1;} else {i0=mir(i,n);i1=mir(i+1,n);j0=mir(j,n);j1=mir(j+1,n);}
  const uint8_t*r0=w->d+(size_t)j0*n,*r1=w->d+(size_t)j1*n;
  return ((r0[i0]*(1-a)+r0[i1]*a)*(1-b)+(r1[i0]*(1-a)+r1[i1]*a)*b)*(1/12.f);
}
static inline float sdf(const World*w,int k,float x,float y){
  float g=w->sn/w->size, u=(x+w->size*.5f)*g-.5f, v=(y+w->size*.5f)*g-.5f; int n=w->sn;
  if(u<0||v<0||u>=n-1.001f||v>=n-1.001f) return 1e3f;
  int i=(int)u,j=(int)v; float a=u-i,b=v-j; const float*r=w->sdf[k]+(size_t)j*n+i;
  return (r[0]*(1-a)+r[1]*a)*(1-b)+(r[n]*(1-a)+r[n+1]*a)*b;
}
static inline int zone(const World*w,float x,float y){ if(sdf(w,0,x,y)>0) return 0; if(sdf(w,1,x,y)>0) return 1; return sdf(w,2,x,y)>0?2:3; }
static inline float hgt(const World*w,const float*h,float x,float y){ return h[zone(w,x,y)]+detail(w,x,y); }
static inline float tiletop(const World*w,const float*h,int ti,int tj){
  int in=ti>=0&&tj>=0&&ti<w->tn&&tj<w->tn; ti=mir(ti,w->tn); tj=mir(tj,w->tn); int q=tj*w->tn+ti, m=in?w->tzone[q]:1; float t=-1e9f; for(int k=0;k<MZ;k++) if(m>>k&1&&h[k]>t) t=h[k];
  return t+w->tmax[q]*(1/12.f)+.02f; }
// march; returns t or -1
static float march(const World*w,const float*h,const float*o,const float*d,float t0,float t1,float st,float ztop){
  float t=t0; const float ts=w->size/w->tn, half=w->size*.5f;
  if(d[2]<0){ float a=(ztop-o[2])/d[2]; if(a>t) t=a; } else if(o[2]>ztop) return -1;
  while(t<t1){
    float x=o[0]+d[0]*t,y=o[1]+d[1]*t,z=o[2]+d[2]*t;
    if(d[2]>0&&z>ztop) return -1;
    int ti=(int)floorf((x+half)/ts),tj=(int)floorf((y+half)/ts);
    float ex=d[0]>0?((ti+1)*ts-half-x)/d[0]:d[0]<0?(ti*ts-half-x)/d[0]:1e9f;
    float ey=d[1]>0?((tj+1)*ts-half-y)/d[1]:d[1]<0?(tj*ts-half-y)/d[1]:1e9f;
    float e=ex<ey?ex:ey; if(e<1e-3f) e=1e-3f; e+=1e-3f;
    float top=tiletop(w,h,ti,tj);
    float ze=z+d[2]*e;
    if((d[2]<0?ze:z)>top){ t+=e; continue; }
    if(d[2]<0&&z>top){ float a=(top-z)/d[2]; t+=a; e-=a; if(e<1e-3f)e=1e-3f; }
    float te=t+e, p=t; int mk=(ti>=0&&tj>=0&&ti<w->tn&&tj<w->tn)?w->tzone[tj*w->tn+ti]:1; int one=(mk&(mk-1))==0; float hb=one?h[mk==1?0:mk==2?1:mk==4?2:3]:0;
    while(t<te){
      float qx=o[0]+d[0]*t,qy=o[1]+d[1]*t; if(o[2]+d[2]*t<=(one?hb+detail(w,qx,qy):hgt(w,h,qx,qy))){
        float a=p,b=t; if(b>a) for(int i=0;i<7;i++){ float m=.5f*(a+b); if(o[2]+d[2]*m<=hgt(w,h,o[0]+d[0]*m,o[1]+d[1]*m)) b=m; else a=m; }
        return b; }
      p=t; t+=st; }
  }
  return -1;
}
// cam: pos3, fwd3, right3, up3, f(px), cx, cy
void render(const World*w,const float*h,const float*tint,const float*rim,const float*cam,const float*sun,
            const float*light,int W,int H,int spp,uint8_t*out){
  float ztop=0; for(int k=0;k<MZ;k++) if(h[k]>ztop) ztop=h[k]; ztop+=255/12.f;
  static const float jx[4]={-.125f,.375f,-.375f,.125f}, jy[4]={-.375f,-.125f,.125f,.375f};
  float unit=w->size/w->n;
  for(int py=0;py<H;py++) for(int px=0;px<W;px++){
    float acc[3]={0,0,0};
    for(int s=0;s<spp;s++){
      float u=px+.5f+(spp>1?jx[s&3]:0)-cam[13], v=py+.5f+(spp>1?jy[s&3]:0)-cam[14], f=cam[12], d[3];
      for(int k=0;k<3;k++) d[k]=cam[3+k]*f+cam[6+k]*u-cam[9+k]*v;
      float l=1/sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); d[0]*=l;d[1]*=l;d[2]*=l;
      float c[3]={.50f,.62f,.74f}; float t=-1;
      float near=(cam[2]-ztop)/(-d[2]>.02f?-d[2]:.02f); if(near<0) near=0;
      float pxs=(near+60)/f; float st=clampf(pxs*1.5f,.3f,1.6f);
      if(d[2]<-.02f) t=march(w,h,cam,d,0,6000,st,ztop);
      if(t>0){
        float x=cam[0]+d[0]*t,y=cam[1]+d[1]*t,z=cam[2]+d[2]*t; pxs=t/f;
        int zn=zone(w,x,y); float top=h[zn]+detail(w,x,y); float nx,ny,nz,a[3],ao=1,em[3]={0,0,0};
        // side of a slab? the hit is well under the slab surface
        float near_b=1e9f; int kb=-1; for(int k=0;k<3;k++){ float q=fabsf(sdf(w,k,x,y)); if(q<near_b){near_b=q;kb=k;} }
        float depth=h[zn]-z;
        if(near_b<1.2f&&depth>.25f){
          float e=.6f; nx=sdf(w,kb,x+e,y)-sdf(w,kb,x-e,y); ny=sdf(w,kb,x,y+e)-sdf(w,kb,x,y-e);
          float q=1/sqrtf(nx*nx+ny*ny+1e-9f); if(zn<=kb) q=-q; nx*=q;ny*=q;nz=0;
          float al=x*ny-y*nx; float n1=vnoise(al*.12f+kb*31,z*.55f), n2=vnoise(al*.7f,z*1.6f+9);
          float b=depth+n1*5; float g=clampf((b-3)/4,0,1), g2=clampf((b-16)/7,0,1);
          a[0]=.20f+.19f*g+.05f*g2; a[1]=.13f+.10f*g-.01f*g2; a[2]=.075f+.045f*g; float m=.72f+.5f*n2; a[0]*=m;a[1]*=m;a[2]*=m;
        } else {
          float e=clampf(pxs*.8f,unit,2.f);
          nx=-(detail(w,x+e,y)-detail(w,x-e,y))/(2*e); ny=-(detail(w,x,y+e)-detail(w,x,y-e))/(2*e); nz=1; float q=1/sqrtf(nx*nx+ny*ny+1); nx*=q;ny*=q;nz=q;
          int m=0; float r=pxs/unit; while(r>1.4f&&m<w->nm-1){r*=.5f;m++;}
          int n=w->n>>m; float g=n/w->size,uu=(x+w->size*.5f)*g-.5f,vv=(y+w->size*.5f)*g-.5f; int i=(int)floorf(uu),j=(int)floorf(vv); float fa=uu-i,fb=vv-j;
          const uint8_t*A=w->alb[m]; size_t p00=((size_t)mir(j,n)*n+mir(i,n))*3,p01=((size_t)mir(j,n)*n+mir(i+1,n))*3,p10=((size_t)mir(j+1,n)*n+mir(i,n))*3,p11=((size_t)mir(j+1,n)*n+mir(i+1,n))*3;
          for(int k=0;k<3;k++){ float v0=((A[p00+k]*(1-fa)+A[p01+k]*fa)*(1-fb)+(A[p10+k]*(1-fa)+A[p11+k]*fa)*fb)/255.f; a[k]=v0*v0; }
          if(pxs<.35f){ float ns=.78f+.44f*vnoise(x*4.1f,y*4.1f)*vnoise(x*9.7f+5,y*9.7f)*1.9f; float kk=clampf((.35f-pxs)/.25f,0,1); for(int k=0;k<3;k++) a[k]*=1+(ns-1)*kk; }
          int ai=mir((int)floorf((x+w->size*.5f)/unit),w->n),aj=mir((int)floorf((y+w->size*.5f)/unit),w->n); ao=w->ao[(size_t)aj*w->n+ai]/255.f;
          float lum=.3f*a[0]+.59f*a[1]+.11f*a[2]; const float*T=tint+4*zn;
          for(int k=0;k<3;k++) a[k]=a[k]*(1-T[3])+T[k]*(lum*1.5f+.05f)*T[3];
        }
        for(int k=0;k<3;k++){                                        // contact AO at the foot of a taller slab + glowing border line
          float sd=sdf(w,k,x,y); float dh=h[k+1]-h[k]; float ad=fabsf(sd);
          if(dh>1&&sd>0&&z<h[k+1]-1){ float r=clampf(sd/(dh*.55f+2),0,1); ao*=.42f+.58f*r; }
          if(dh<-1&&sd<0&&z<h[k]-1){ float r=clampf(-sd/(-dh*.55f+2),0,1); ao*=.42f+.58f*r; }
          const float*R=rim+4*k; if(R[3]>0){ float ww=fmaxf(R[3]*0+1.5f,pxs*2.6f); float hi=h[k+1]>h[k]?h[k+1]:h[k];
            float g=clampf(1.35f-ad/ww,0,1)*(z>hi-ww*1.2f?1:0)+.33f*expf(-ad/(ww*4.5f))*(z>hi-ww*3?1:0); for(int c2=0;c2<3;c2++) em[c2]+=R[c2]*g*R[3]; }
        }
        float nl=nx*sun[0]+ny*sun[1]+nz*sun[2], sh=0;
        if(nl>0){ float o[3]={x+nx*.25f+sun[0]*.1f,y+ny*.25f+sun[1]*.1f,z+nz*.25f+.12f}; sh=march(w,h,o,sun,.05f,700,clampf(pxs*2.2f,.7f,2.4f),ztop)<0?1:0; }
        float sk=.55f+.45f*nz, L=nl>0?nl*sh:0, bounce=(1-nz)*.10f;
        for(int k=0;k<3;k++) c[k]=a[k]*(light[k]*L+light[3+k]*sk*ao+bounce*light[k])+em[k];
        float fog=1-expf(-fmaxf(0,t-900)*.00055f); c[0]+=(.50f-c[0])*fog;c[1]+=(.62f-c[1])*fog;c[2]+=(.74f-c[2])*fog;
      }
      for(int k=0;k<3;k++){ float q=c[k]; q*=.70f; q=q*(1+q*.10f)/(1+q*.42f)*1.18f; acc[k]+=clampf(q,0,1); }
    }
    uint8_t*o=out+((size_t)py*W+px)*3; for(int k=0;k<3;k++) o[k]=(uint8_t)(powf(acc[k]/spp,1/2.2f)*255+.5f);
  }
}
