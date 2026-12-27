// Tidal beach renderer (27 Dec 2026): sloping sand, sea level you can move, waves + foam, wet mirror sand, sky, simple 3D objects.
// x = along the shore, y = out to sea, z = up, metres. Terrain and water are solved analytically (fast), objects are SDFs. See sea3d.py.
#include <math.h>
#include <stdint.h>
#include <stddef.h>
#define PI 3.14159265f
typedef struct { float x,y,z; } V;
static inline V v3(float x,float y,float z){ V r={x,y,z}; return r; }
static inline V add(V a,V b){ return v3(a.x+b.x,a.y+b.y,a.z+b.z); }
static inline V sub(V a,V b){ return v3(a.x-b.x,a.y-b.y,a.z-b.z); }
static inline V mul(V a,float s){ return v3(a.x*s,a.y*s,a.z*s); }
static inline V mulv(V a,V b){ return v3(a.x*b.x,a.y*b.y,a.z*b.z); }
static inline float dot(V a,V b){ return a.x*b.x+a.y*b.y+a.z*b.z; }
static inline float len(V a){ return sqrtf(dot(a,a)); }
static inline V norm(V a){ return mul(a,1/(len(a)+1e-12f)); }
static inline V mix(V a,V b,float t){ return add(mul(a,1-t),mul(b,t)); }
static inline float cl(float x,float a,float b){ return x<a?a:x>b?b:x; }
static inline float ss(float a,float b,float x){ x=cl((x-a)/(b-a),0,1); return x*x*(3-2*x); }
static inline V refl(V d,V n){ return sub(d,mul(n,2*dot(d,n))); }
#define NT 256
static float NX[NT*NT]; static int ready=0;
void init(void){ if(ready) return; uint32_t s=12345; for(int i=0;i<NT*NT;i++){ s^=s<<13; s^=s>>17; s^=s<<5; NX[i]=(s>>8&0xffff)/65535.f; } ready=1; }
static inline float ns(float x,float y){ int i=(int)floorf(x),j=(int)floorf(y); float u=x-i,v=y-j; u=u*u*(3-2*u); v=v*v*(3-2*v);
  int i0=i&(NT-1),i1=(i+1)&(NT-1),j0=(j&(NT-1))*NT,j1=((j+1)&(NT-1))*NT; return (NX[j0+i0]*(1-u)+NX[j0+i1]*u)*(1-v)+(NX[j1+i0]*(1-u)+NX[j1+i1]*u)*v; }
static float fbm(float x,float y,int o){ float s=0,a=.5f; for(int i=0;i<o;i++){ s+=a*ns(x,y); float t=x*1.62f-y*1.18f+11.3f; y=x*1.18f+y*1.62f+5.7f; x=t; a*=.5f; } return s; }
typedef struct { int type; float x,y,z,yaw,pitch,roll,scale,a,b; float c1[3],c2[3]; } Obj;     // a,b: per type (walk phase, amount)
typedef struct {
  float cam[15];                 // pos fwd right up f cx cy
  float level, slope, wave, time;     // sea level, seabed fall per metre, wave height, seconds
  float wet;                     // height up to which the sand is still wet
  float foam, night, haze;       // foam amount, 0 day .. 1 night, haze distance (m)
  float sun[3], moon[4];         // sun dir; moon dir + angular radius (0 = none)
  float pools, clouds, land;     // tide pools amount, clouds amount, y below which dunes/greens start
  int nobj, spp;
} P;
// ── terrain ──
static float macro_(const P*p,float x,float y){ float h=-p->slope*y; float u=fbm(x*.035f+3,y*.028f,3)-.44f; h+=u*.34f*cl(p->slope*60,.25f,1); 
  if(y<p->land+40){ float q=ss(p->land+40,p->land-60,y); h+=q*(2.2f+5*fbm(x*.02f,y*.03f+9,3)); } return h; }
static float ripple(float x,float y,float pxs){ float w=ns(x*.22f,y*.22f)*5+ns(x*.7f+9,y*.7f)*1.3f; float a=cl(1-pxs*5.0f,0,1); float r=0;
  if(a>0) r+=a*.022f*(sinf(y*8.5f+w*2.1f+x*.8f)*.6f+.4f*sinf(y*17+w*3.7f)); float b=cl(1-pxs*1.2f,0,1); if(b>0) r+=b*.05f*(ns(x*1.1f,y*1.6f)-.5f); return r; }
// ── sky ──
static V sky(const P*p,V d,int hi){
  float z=d.z<0?0:d.z; V sun=v3(p->sun[0],p->sun[1],p->sun[2]); float sd=cl(dot(d,sun),0,1);
  V top=v3(.075f,.235f,.56f),hor=v3(.62f,.76f,.90f); V c=mix(hor,top,1-expf(-z*3.6f)); float low=ss(.45f,.05f,sun.z); c=add(c,mul(v3(1.0f,.50f,.18f),low*.75f*powf(sd,3)*expf(-z*3)));
  if(p->clouds>0&&d.z>.015f){ float k=1/(d.z+.10f),x=d.x*k*1.5f+p->time*.012f,y=d.y*k*1.5f; float f=fbm(x+7,y+3,hi?6:4); float m=ss(.52f-.16f*p->clouds,.80f-.10f*p->clouds,f)*ss(.0f,.12f,d.z);
    float sh=fbm(x+7+sun.x*.25f,y+3+sun.y*.25f,3); V cc=mix(v3(.62f,.69f,.80f),v3(1.12f,1.09f,1.04f),cl(.5f+(f-sh)*2.6f,0,1)); cc=add(cc,mul(v3(1.0f,.62f,.35f),low*.35f*sd)); c=mix(c,cc,m*.92f); }
  c=add(c,mul(v3(1.0f,.85f,.6f),(.32f*powf(sd,24)+2.2f*powf(sd,700)+9*ss(.99985f,.99993f,sd))*(1-p->night)));
  if(p->night>0){ V n=mix(v3(.035f,.065f,.15f),v3(.004f,.010f,.035f),1-expf(-z*3)); if(hi){ float a=atan2f(d.x,d.y)*90,b=d.z*110; int i=(int)floorf(a),j=(int)floorf(b); float r=NX[((j*7)&255)*NT+(i&255)]; if(r>.965f){ float q=hypotf(a-i-.5f,b-j-.5f); n=add(n,mul(v3(.9f,.95f,1),ss(.22f,.0f,q)*(r-.965f)*28)); } }
    c=mix(c,n,p->night); }
  if(p->moon[3]>0){ V m=v3(p->moon[0],p->moon[1],p->moon[2]); float md=dot(d,m); float an=acosf(cl(md,-1,1)),R=p->moon[3]; c=add(c,mul(v3(.55f,.65f,.85f),(.35f*expf(-an/(R*1.6f))+.12f*expf(-an/(R*5)))*p->night));
    if(an<R*1.02f){ V u=norm(v3(m.y,-m.x,0)); V w=v3(u.y*m.z-u.z*m.y,u.z*m.x-u.x*m.z,u.x*m.y-u.y*m.x); float a=dot(d,u)/R,b=dot(d,w)/R; float rr=a*a+b*b; float zz=sqrtf(cl(1-rr,0,1)); float s=1/(.55f+.45f*zz); float f=fbm(a*s*2.3f+4,b*s*2.3f+8,5),g=fbm(a*s*7+1,b*s*7,4);
      float al=.98f-.55f*ss(.44f,.62f,f)+.25f*(g-.45f); V mc=mul(v3(1.0f,.97f,.90f),al*(.72f+.28f*zz)*1.25f); c=mix(c,mc,ss(R*1.02f,R*.985f,an)); } }
  return c; }
// ── objects ──
static float cap(V p,V a,V b,float r){ V pa=sub(p,a),ba=sub(b,a); float h=cl(dot(pa,ba)/dot(ba,ba),0,1); return len(sub(pa,mul(ba,h)))-r; }
static float cap2(V p,V a,V b,float r0,float r1){ V pa=sub(p,a),ba=sub(b,a); float h=cl(dot(pa,ba)/dot(ba,ba),0,1); return len(sub(pa,mul(ba,h)))-(r0+(r1-r0)*h); }
static float ell(V p,V r){ float k0=len(v3(p.x/r.x,p.y/r.y,p.z/r.z)),k1=len(v3(p.x/(r.x*r.x),p.y/(r.y*r.y),p.z/(r.z*r.z))); return k0*(k0-1)/(k1+1e-9f); }
static float box(V p,V b,float r){ V q=v3(fabsf(p.x)-b.x+r,fabsf(p.y)-b.y+r,fabsf(p.z)-b.z+r); V m=v3(fmaxf(q.x,0),fmaxf(q.y,0),fmaxf(q.z,0)); return len(m)+fminf(fmaxf(q.x,fmaxf(q.y,q.z)),0)-r; }
static float smin(float a,float b,float k){ float h=cl(.5f+.5f*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h); }
static V toloc(const Obj*o,V p){ V q=v3((p.x-o->x)/o->scale,(p.y-o->y)/o->scale,(p.z-o->z)/o->scale); float c=cosf(o->yaw),s=sinf(o->yaw); q=v3(q.x*c+q.y*s,-q.x*s+q.y*c,q.z);
  c=cosf(o->pitch);s=sinf(o->pitch); q=v3(q.x*c+q.z*s,q.y,-q.x*s+q.z*c); c=cosf(o->roll);s=sinf(o->roll); return v3(q.x,q.y*c+q.z*s,-q.y*s+q.z*c); }
static V fromloc(const Obj*o,V q){ float c=cosf(o->roll),s=sinf(o->roll); q=v3(q.x,q.y*c-q.z*s,q.y*s+q.z*c); c=cosf(o->pitch);s=sinf(o->pitch); q=v3(q.x*c-q.z*s,q.y,q.x*s+q.z*c); c=cosf(o->yaw);s=sinf(o->yaw); return v3(q.x*c-q.y*s,q.x*s+q.y*c,q.z); }
static const float BR[8]={0,4.9f,1.25f,1.25f,2.2f,1.7f,1.7f,6.0f};
static const float BZ[8]={0,1.0f,.90f,.0f,.0f,.75f,.75f,0};
// 1 boat (7.6 m) · 2 person (1.7 m) · 3 horseshoe crab (≈1.9 long incl. tail) · 4 missile (3.6 long, along z) · 5 glass · 6 plate · m = material
static float sdo(const Obj*o,V p,int*m){ float d=1e9f,q;
#define TRY(e,id) { q=(e); if(q<d){ d=q; if(m)*m=id; } }
  switch(o->type){
  case 1: { float L=3.7f,u=cl(p.x/L,-1.02f,1.02f),au=fabsf(u); float bw=1.05f*powf(cl(1-powf(au,2.6f),0,1),.62f)+.03f; float top=.92f+.62f*powf(au,2.4f)*(u>0?1.25f:.8f), bot=.02f+.62f*powf(au,4);
      float zz=cl((p.z-bot)/(top-bot),0,1.0f); float w=bw*(.34f+.66f*powf(zz,.55f)); float dy=fabsf(p.y)-w; float out=fmaxf(fmaxf(dy*.80f,(p.z-top)*.85f),fmaxf((bot-p.z)*.8f,fabsf(p.x)-L));
      float in=fmaxf(fmaxf((fabsf(p.y)-(w-.085f))*.8f,(bot+.16f-p.z)),fabsf(p.x)-L*.93f); float hull=fmaxf(out,-in); TRY(hull*.72f,p.z>top-.13f?2:(p.z>top-.34f?3:(in<.10f?4:1)))
      for(int i=0;i<3;i++){ float bx=-1.7f+i*1.45f; TRY(fmaxf(box(sub(p,v3(bx,0,.70f)),v3(.14f,.98f,.03f),.01f),fabsf(p.y)-w+.02f),4) }
      TRY(cap(p,v3(.75f,0,.2f),v3(.70f,0,3.3f),.045f),4) TRY(cap(p,v3(-2.9f,-.55f,1.0f),v3(1.6f,.62f,1.15f),.028f),4)
      { V f=sub(p,v3(.70f-.46f,.0f,3.02f)); f.y-=.07f*sinf(f.x*6+o->a*7); TRY(box(f,v3(.44f,.018f,.24f),.005f)*.8f,5) }
      break; }
  case 2: { float w=o->a,s=sinf(w)*.36f,c=sinf(w+PI)*.36f; V hip=v3(0,0,.88f); 
      TRY(cap2(p,add(hip,v3(0,.09f,0)),v3(s,.09f,.07f+.05f*fmaxf(0,cosf(w))),.085f,.05f),2) TRY(cap2(p,add(hip,v3(0,-.09f,0)),v3(c,-.09f,.07f+.05f*fmaxf(0,-cosf(w))),.085f,.05f),2)
      TRY(smin(ell(sub(p,v3(0,0,1.16f)),v3(.135f,.20f,.33f)),ell(sub(p,v3(0,0,.95f)),v3(.14f,.18f,.16f)),.08f),1)
      TRY(cap2(p,v3(0,.21f,1.36f),v3(c*.75f,.27f,.90f),.055f,.04f),p.z>1.15f?1:3) TRY(cap2(p,v3(0,-.21f,1.36f),v3(s*.75f,-.27f,.90f),.055f,.04f),p.z>1.15f?1:3)
      TRY(cap(p,v3(0,0,1.42f),v3(0,0,1.50f),.055f),3) TRY(ell(sub(p,v3(.01f,0,1.62f)),v3(.10f,.085f,.125f)),(p.z>1.655f||p.x<-.03f)?4:3) break; }
  case 3: { V a=sub(p,v3(.18f,0,.03f)); float dome=ell(a,v3(.56f,.55f,.36f)); float notch=ell(sub(p,v3(-.46f,0,.0f)),v3(.42f,.30f,.60f)); float pro=fmaxf(fmaxf(dome,-notch),-p.z); 
      float rid=.012f*cosf(p.y*14)*expf(-p.y*p.y*8); pro-=rid*(p.x<.55f); TRY(pro*.8f,1)
      float ab=fmaxf(ell(sub(p,v3(-.38f,0,.03f)),v3(.36f,.31f,.24f)),-p.z); TRY(ab*.85f,2)
      for(int k=-1;k<=1;k+=2) for(int i=0;i<4;i++){ V b=v3(-.36f-.10f*i,k*(.285f-.045f*i),.05f); TRY(cap2(p,b,add(b,v3(-.10f,k*.075f,-.01f)),.020f,.004f),2) }
      TRY(cap2(p,v3(-.68f,0,.09f),v3(-1.36f,.05f*sinf(o->a),.10f+.05f*sinf(o->a*.7f)),.038f,.008f),2)
      for(int k=-1;k<=1;k+=2) TRY(ell(sub(p,v3(.22f,k*.335f,.285f)),v3(.060f,.035f,.030f)),3) 
      for(int i=0;i<3;i++) TRY(len(sub(p,v3(.30f-.24f*i,0,.375f-.06f*i*i*.5f)))-.017f,2) break; }
  case 4: { float r=hypotf(p.x,p.y); float R=.17f*(p.z>.9f?sqrtf(cl(1-(p.z-.9f)/.92f,0,1)):1); TRY(fmaxf(fmaxf((r-R)*.7f,-1.75f-p.z),p.z-1.82f),p.z>.9f?2:(p.z>.42f&&p.z<.52f)?3:1)
      TRY(fmaxf(r-.13f,fabsf(p.z+1.82f)-.10f),4) for(int i=0;i<2;i++){ V f=i?v3(p.y,p.x,p.z):p; float t=cl((-1.0f-f.z)/.7f,0,1); TRY(fmaxf(box(sub(f,v3(0,0,-1.38f)),v3(.02f,.17f+.26f*t,.36f),.006f),0)*.8f,3) } break; }
  case 5: { float r=hypotf(p.x,p.y),R=.52f+.10f*p.z/1.5f; float sh=fmaxf(fabsf(r-R)-.018f,fmaxf(-p.z,p.z-1.5f)); TRY(sh*.9f,1) TRY(fmaxf(r-R,fmaxf(-p.z,p.z-.05f))*.9f,1) float wl=o->a; TRY(fmaxf(fmaxf(r-R+.03f,.055f-p.z),p.z-wl)*.9f,2) break; }
  case 6: { float r=hypotf(p.x,p.y); float s=r<.35f?.05f:.05f+.27f*powf((r-.35f)/1.2f,1.15f); TRY(fmaxf(fmaxf(p.z-s,s-.06f-p.z)*.8f,r-1.55f),1) TRY(fmaxf(r-.42f,fabsf(p.z-.01f)-.03f),1) float wl=o->a; TRY(fmaxf(fmaxf(p.z-wl,(s+.002f-p.z)*.9f),r-1.5f),2) break; }
  }
  return d; }
static int tro(const Obj*ob,int n,V o,V d,float tmax,float*th,int skipglass,int*mat){ int hit=-1; for(int i=0;i<n;i++){ const Obj*q=ob+i; if(!q->type) continue; float R=BR[q->type]*q->scale; V c=add(v3(q->x,q->y,q->z),mul(fromloc(q,v3(0,0,BZ[q->type])),q->scale));
    V oc=sub(o,c); float b=dot(oc,d),h=b*b-dot(oc,oc)+R*R; if(h<0) continue; h=sqrtf(h); float t=-b-h,t1=-b+h; if(t1<0) continue; if(t<0) t=0; if(t1>tmax) t1=tmax; float eps=.0012f*q->scale;
    for(int k=0;k<150&&t<t1;k++){ int m=0; V pp=add(o,mul(d,t)); V l=toloc(q,pp); float s; if(q->type==5&&skipglass){ Obj z=*q; float r=hypotf(l.x,l.y),RR=.52f+.10f*l.z/1.5f; s=fmaxf(fmaxf(r-RR+.03f,.055f-l.z),l.z-z.a)*.9f; m=2; } else s=sdo(q,l,&m); s*=q->scale;
      if(s<eps+t*.00035f){ tmax=t; *th=t; *mat=m; hit=i; break; } t+=s*.92f; } }
  return hit; }
static float shadow(const Obj*ob,int n,V o,V d){ float r=1; for(int i=0;i<n;i++){ const Obj*q=ob+i; if(!q->type) continue; float R=BR[q->type]*q->scale; V c=add(v3(q->x,q->y,q->z),mul(fromloc(q,v3(0,0,BZ[q->type])),q->scale)); V oc=sub(o,c); float b=dot(oc,d),h=b*b-dot(oc,oc)+R*R; if(h<0) continue; h=sqrtf(h); float t=-b-h,t1=-b+h; if(t1<0) continue; if(t<.02f*q->scale) t=.02f*q->scale;
    for(int k=0;k<60&&t<t1;k++){ float s=sdo(q,toloc(q,add(o,mul(d,t))),0)*q->scale; r=fminf(r,.5f+.5f*s/(.045f*t+.002f)); if(s<.0008f*q->scale){ r=q->type==5?fminf(r,.6f):0; break; } t+=fmaxf(s,.012f*q->scale); } if(r<=0) return 0; } return cl(r,0,1); }
static V suncol(const P*p){ float low=ss(.45f,.05f,p->sun[2]); V c=mix(v3(3.1f,2.75f,2.25f),v3(3.0f,1.75f,.85f),low); return mul(mix(c,v3(.20f,.27f,.42f),p->night),1); }
static V amb(const P*p){ return mix(v3(.42f,.52f,.68f),v3(.030f,.045f,.085f),p->night); }
static V objshade(const P*p,const Obj*ob,int i,int m,V pos,V d){ const Obj*o=ob+i; V l=toloc(o,pos); float e=.0025f; int mm; V g=v3(sdo(o,v3(l.x+e,l.y,l.z),0)-sdo(o,v3(l.x-e,l.y,l.z),0),sdo(o,v3(l.x,l.y+e,l.z),0)-sdo(o,v3(l.x,l.y-e,l.z),0),sdo(o,v3(l.x,l.y,l.z+e),0)-sdo(o,v3(l.x,l.y,l.z-e),0)); (void)mm;
  V n=norm(fromloc(o,norm(g))); V a=v3(o->c1[0],o->c1[1],o->c1[2]),b=v3(o->c2[0],o->c2[1],o->c2[2]); float gl=.04f,sh=40;
  switch(o->type){
   case 1: { float w=.78f+.45f*fbm(l.x*1.3f,l.z*9+l.y*7,4); V c=m==1?a:m==2?v3(.86f,.84f,.78f):m==3?b:m==5?v3(.95f,.38f,.05f):v3(.36f,.22f,.12f); float pl=m==1||m==3?.80f+.20f*ss(.0f,.10f,fabsf(fmodf(l.z*5.2f+10,1)-.5f)):1; float st=ss(.42f,.62f,fbm(l.x*2.1f,l.z*2+3,4))*(m==1); a=mul(c,w*pl); a=mix(a,v3(.25f,.21f,.16f),st*.5f); gl=.05f; break; }
   case 2: a=m==1?a:m==2?b:m==3?v3(.33f,.18f,.10f):v3(.02f,.015f,.012f); break;
   case 3: { float f=fbm(l.x*9,l.y*9,5); V c=mix(v3(.10f,.055f,.022f),v3(.36f,.22f,.09f),cl(f*1.5f-.25f,0,1)); if(m==2) c=mul(c,.85f); if(m==3) c=v3(.015f,.012f,.01f); { float sp=ss(.55f,.70f,fbm(l.x*22+3,l.y*22,3)); c=mix(c,v3(.42f,.30f,.15f),sp*.45f); } a=c; gl=.05f; sh=35; float k=1.1f; n=norm(add(n,mul(v3(ns(l.x*60,l.y*60)-.5f,ns(l.x*60+9,l.y*60)-.5f,0),.10f*k))); break; }
   case 4: a=m==1?v3(.88f,.89f,.90f):m==2?a:m==3?b:v3(.06f,.06f,.07f); gl=.10f; break;
   case 5: a=m==2?v3(.03f,.30f,.62f):v3(.8f,.9f,1); gl=.30f; sh=300; break;
   case 6: a=m==2?v3(.03f,.30f,.62f):v3(.90f,.88f,.84f); gl=m==2?.35f:.12f; sh=m==2?400:90; if(m==2) n=v3(0,0,1); break; }
  V s=v3(p->sun[0],p->sun[1],p->sun[2]); float nl=dot(n,s); float lt=nl>0?nl*shadow(ob,p->nobj,add(pos,mul(n,.012f*o->scale)),s):0; float up=.5f+.5f*n.z; V c=mulv(a,add(mul(suncol(p),lt*.95f),add(mul(amb(p),up),mul(v3(.30f,.24f,.17f),(1-up)*(1-p->night)))));
  V r=refl(d,n); float fr=gl+(1-gl)*powf(1-cl(-dot(d,n),0,1),5)*.6f; c=add(c,mul(sky(p,r,0),fr*(r.z>0?1:.3f))); c=add(c,mul(suncol(p),gl*2.2f*powf(cl(dot(r,s),0,1),sh)*(lt>0))); return c; }
static float hterr(const P*p,V o,V d,float tmax){ // fixed-point on the macro surface
  if(d.z>-.0005f&&o.z>macro_(p,o.x,o.y)&&d.z+p->slope*d.y>-.0004f) return 1e9f; float t=(o.z+p->slope*o.y)/-(d.z+p->slope*d.y); if(t<0||t>tmax) { if(t<0) return 1e9f; t=tmax; }
  if(d.y<0||o.y<p->land+45||p->land>-1e4f){ // march when dunes can be in view
    float s=0,pr=0; for(int i=0;i<90;i++){ V q=add(o,mul(d,s)); float h=q.z-macro_(p,q.x,q.y); if(h<.004f){ float a=pr,b=s; for(int k=0;k<9;k++){ float m=.5f*(a+b); V z=add(o,mul(d,m)); if(z.z<macro_(p,z.x,z.y)) b=m; else a=m; } return b; } pr=s; s+=fmaxf(h*.75f,.02f+s*.004f); if(s>tmax) break; } if(d.y<0) return 1e9f; }
  for(int i=0;i<7;i++){ V q=add(o,mul(d,t)); float h=q.z-macro_(p,q.x,q.y); float k=-(d.z+p->slope*d.y); if(k<.02f) k=.02f; t+=cl(h/k,-t*.25f,t*.25f); } return t>0?t:1e9f; }
static V wavn(const P*p,float x,float y,float pxs,float amp){ float t=p->time; V n=v3(0,0,1); float a=amp; 
  struct{float kx,ky,a,w;} W[5]={{.10f,-.42f,.17f,1.9f},{-.22f,-.75f,.085f,2.6f},{.8f,-1.5f,.036f,3.9f},{-1.9f,-2.6f,.018f,5.3f},{3.6f,-3.1f,.010f,6.5f}};
  for(int i=0;i<5;i++){ float l=6.28f/hypotf(W[i].kx,W[i].ky); float f=cl(1.6f-pxs*3.2f/l,0,1); if(f<=0) continue; float ph=W[i].kx*x+W[i].ky*y-W[i].w*t+2.4f*ns(x*.05f+i*7,y*.05f); float c=cosf(ph)*W[i].a*a*f*2.2f; n.x-=c*W[i].kx; n.y-=c*W[i].ky; }
  float f=cl(1-pxs*2.2f,0,1); if(f>0){ float e=.05f; float q=2.6f; float h0=fbm(x*q+t*.7f,y*q-t*1.0f,3),hx=fbm((x+e)*q+t*.7f,y*q-t*1.0f,3),hy=fbm(x*q+t*.7f,(y+e)*q-t*1.0f,3); n.x-=(hx-h0)/e*.075f*f*(.25f+a); n.y-=(hy-h0)/e*.075f*f*(.25f+a); }
  return norm(n); }
static V shade(const P*p,const Obj*ob,V o,V d,int depth){
  float pxk=1/p->cam[12]; float th=1e9f; int m=0; int hi=tro(ob,p->nobj,o,d,3000,&th,0,&m);
  float tt=hterr(p,o,d,9000); float tw=1e9f; if(d.z<-1e-5f) tw=(p->level-o.z)/d.z; if(tw<0) tw=1e9f; if(o.z<p->level) tw=1e9f;
  if(tw<1e8f&&p->wave>0&&tw<260){ for(int i=0;i<3;i++){ float x=o.x+d.x*tw,y=o.y+d.y*tw; float h=p->wave*.20f*(sinf(.10f*x-.42f*y-1.9f*p->time+2.4f*ns(x*.05f,y*.05f))+.5f*sinf(-.22f*x-.75f*y-2.6f*p->time+2.4f*ns(x*.05f+7,y*.05f))); float dep=p->level+p->slope*y; h*=cl(dep*1.6f,0,1); tw=(p->level+h-o.z)/d.z; } }
  float t=fminf(tt,tw); V c;
  if(hi>=0&&th<t){ V q=add(o,mul(d,th)); c=objshade(p,ob,hi,m,q,d); if(ob[hi].type==5&&m==1&&depth==0){ int m2; float t2=1e9f; V bg; V o2=add(o,mul(d,th+.02f)); Obj tmp[24]; int nn=p->nobj; for(int i=0;i<nn;i++) tmp[i]=ob[i]; int h2=tro(tmp,nn,o2,d,3000,&t2,1,&m2); if(h2>=0){ bg=objshade(p,ob,h2,ob[h2].type==5?2:m2,add(o2,mul(d,t2)),d); } else { P pp=*p; pp.nobj=0; bg=shade(&pp,tmp,o2,d,2); } c=add(mul(bg,.80f),mul(c,.26f)); } t=th; goto fog; }
  if(t>8500){ return sky(p,d,depth==0); }
  { V q=add(o,mul(d,t)); float pxs=t*pxk; V s=v3(p->sun[0],p->sun[1],p->sun[2]); V sc=suncol(p),am=amb(p);
    // sand colour + normal (also needed under shallow water)
    float zt=macro_(p,q.x,q.y); if(tw<tt){ float dp=p->level-zt; V g=add(q,mul(d,cl(dp,0,3)/fmaxf(-d.z,.25f)*.7f)); zt=macro_(p,g.x,g.y); }
    float e=fmaxf(.02f,pxs*.6f); float r0=ripple(q.x,q.y,pxs); V n=v3(-(ripple(q.x+e,q.y,pxs)-r0)/e,-(ripple(q.x,q.y+e,pxs)-r0)/e,1); { float E=.8f; n.x-=(macro_(p,q.x+E,q.y)-macro_(p,q.x-E,q.y))/(2*E); n.y-=(macro_(p,q.x,q.y+E)-macro_(p,q.x,q.y-E))/(2*E); } n=norm(n);
    float g1=fbm(q.x*.09f,q.y*.09f,4),g2=pxs<.12f?ns(q.x*31,q.y*31):.5f,g3=pxs<.4f?ns(q.x*5,q.y*5):.5f; V dry=mul(v3(.60f,.475f,.325f),.70f+.42f*g1+.16f*(g2-.5f)+.12f*(g3-.5f));
    float green=ss(p->land+4,p->land-26,q.y+18*(g1-.45f)); if(green>0){ float gg=fbm(q.x*.35f,q.y*.35f,4); dry=mix(dry,mix(v3(.075f,.15f,.045f),v3(.20f,.29f,.09f),gg),green); }
    float hz=zt-p->level; float wet=cl(ss(p->wet+.12f,p->wet-.10f,zt+.10f*(g1-.45f)),0,1)*(1-green); V sand=mul(dry,1-.52f*wet);
    float sh=1; if(p->nobj&&t<140&&!(tw<tt&&p->level-zt>1.2f)) sh=shadow(ob,p->nobj,add(q,v3(0,0,.02f)),s);
    float cs=p->clouds>0?1-.35f*p->clouds*ss(.5f,.72f,fbm(q.x*.004f+p->time*.01f,q.y*.004f,3)):1;
    float nl=cl(dot(n,s),0,1); V base=mulv(sand,add(mul(sc,nl*sh*cs),am));
    if(tt<=tw){ c=base; // wet mirror + pools
      if(wet>.02f){ float pool=p->pools*ss(.02f,-.05f,(fbm(q.x*.035f+3,q.y*.028f,3)-.44f)*.34f+.35f*(fbm(q.x*.35f,q.y*.22f+4,3)-.42f)); V nn=norm(v3(n.x*(1-pool)*.55f,n.y*(1-pool)*.55f,1)); if(pool>.3f) nn=norm(add(nn,mul(wavn(p,q.x*3,q.y*3,pxs*3,.06f),.6f)));
        V r=refl(d,nn); r.z=fabsf(r.z); float co=cl(-dot(d,nn),0,1); float fr=(.03f+.97f*powf(1-co,5))*(.42f+.58f*pool)+.10f*pool; V rc=sky(p,r,0); if(p->nobj&&t<160){ int m2; float t2=1e9f; int h2=tro(ob,p->nobj,add(q,v3(0,0,.03f)),r,60,&t2,0,&m2); if(h2>=0) rc=mul(objshade(p,ob,h2,m2,add(q,mul(r,t2)),r),.85f); }
        c=mul(c,1-.35f*pool); c=mix(c,rc,cl(fr*wet*1.35f,0,.92f)); c=add(c,mul(sc,wet*(.05f+.5f*pool)*sh*powf(cl(dot(r,s),0,1),pool>.5f?500:60))); }
      // lace of foam left at the edge
      float ed=hz; if(p->foam>0&&ed<.09f){ float f=ss(.09f,.0f,ed)*ss(.42f,.66f,fbm(q.x*1.3f+p->time*.2f,q.y*1.9f,4))*p->foam; c=mix(c,mul(v3(.95f,.97f,1),.35f+.75f*sh*(1-p->night*.8f)),cl(f,0,.9f)); }
    } else { float dep=fmaxf(p->level-zt,0); float pxw=pxs*cl(.35f/fmaxf(-d.z,.02f),1,9); V wn=wavn(p,q.x,q.y,pxw,p->wave*cl(dep*1.2f+.12f,0,1)); float co=cl(-dot(d,wn),.0f,1); float path=dep/fmaxf(-d.z,.28f);
      V tr=v3(expf(-path*1.15f),expf(-path*.42f),expf(-path*.30f)); V body=mul(mix(v3(.045f,.30f,.33f),v3(.012f,.115f,.21f),ss(.4f,5,dep)),(.30f+.75f*cl(s.z,0,1)*cs)*(1-.93f*p->night)*1.25f); float ca=pxs<.2f&&dep<2?.75f+.9f*powf(1-fabsf(2*fbm(q.x*1.4f+p->time*.5f,q.y*1.4f-p->time*.4f,3)-.88f),6):1; V under=mulv(mul(base,ca),tr); c=add(under,mulv(body,sub(v3(1,1,1),tr)));
      V r=refl(d,wn); if(r.z<.01f) r.z=.01f; r=norm(r); float fr=.02f+.98f*powf(1-co,5); fr=fminf(fr,.75f); V rc=sky(p,r,0); if(p->nobj&&t<160){ int m2; float t2=1e9f; int h2=tro(ob,p->nobj,add(q,v3(0,0,.03f)),r,60,&t2,0,&m2); if(h2>=0) rc=mul(objshade(p,ob,h2,m2,add(q,mul(r,t2)),r),.8f); }
      c=mix(c,rc,fr); c=add(c,mul(sc,.9f*powf(cl(dot(r,s),0,1),260)*sh));
      if(p->moon[3]>0){ V mo=v3(p->moon[0],p->moon[1],p->moon[2]); c=add(c,mul(v3(1.0f,.97f,.88f),p->night*1.3f*powf(cl(dot(r,mo),0,1),90))); }
      // breakers + shore foam
      if(p->foam>0){ float nn=ns(q.x*.035f,q.y*.05f)*7+ns(q.x*.16f,q.y*.1f)*1.5f; float ph=q.y*.42f+1.9f*p->time*.55f+nn; float cr=powf(.5f+.5f*cosf(ph),9); float zone=ss(.03f,.22f,dep)*ss(1.5f,.5f,dep); float tx=ss(.36f,.62f,fbm(q.x*.9f+p->time*.15f,q.y*1.5f+p->time*.3f,5)); float f=cr*zone*(.35f+.9f*tx)+ss(.16f,.0f,dep)*(.25f+.85f*tx); float trail=powf(.5f+.5f*cosf(ph-1.0f),3)*zone*tx*.55f; f=cl((f+trail)*p->foam,0,1); c=mix(c,mul(v3(.96f,.98f,1),(.40f+.70f*cs*sh)*(1-p->night*.82f)),f*.95f); }
    } }
fog:; { float f=1-expf(-powf(t/p->haze,1.35f)); V h=sky(p,norm(v3(d.x,d.y,.012f)),0); c=mix(c,h,cl(f,0,.97f)); }
  return c; }
static inline float tone(float q){ q*=.74f; return q*(1+q*.12f)/(1+q*.55f)*1.22f; }
static void putpx(uint8_t*o,V a,int spp){ float v[3]={a.x/spp,a.y/spp,a.z/spp}; for(int k=0;k<3;k++) o[k]=(uint8_t)(powf(cl(v[k],0,1),1/2.2f)*255+.5f); }
static const float JX[4]={-.125f,.375f,-.375f,.125f},JY[4]={-.375f,-.125f,.125f,.375f};
void render(const P*p,const Obj*ob,int W,int H,uint8_t*out){ init(); const float*C=p->cam; V o=v3(C[0],C[1],C[2]);
  for(int y=0;y<H;y++) for(int x=0;x<W;x++){ V a=v3(0,0,0); for(int s=0;s<p->spp;s++){ float u=x+.5f+(p->spp>1?JX[s]:0)-C[13],v=y+.5f+(p->spp>1?JY[s]:0)-C[14]; V d=norm(v3(C[3]*C[12]+C[6]*u-C[9]*v,C[4]*C[12]+C[7]*u-C[10]*v,C[5]*C[12]+C[8]*u-C[11]*v)); V c=shade(p,ob,o,d,0); a=add(a,v3(cl(tone(c.x),0,1),cl(tone(c.y),0,1),cl(tone(c.z),0,1))); } putpx(out+((size_t)y*W+x)*3,a,p->spp); } }
// ── cut-away blocks: how far the waterline moves for the same small fall of the sea ──
typedef struct { float x0,x1,D,slope,top,zb,level; } Blk;
void blocks(const P*p,const Blk*B,int nb,int W,int H,uint8_t*out){ init(); const float*C=p->cam; V o=v3(C[0],C[1],C[2]); V s=norm(v3(p->sun[0],p->sun[1],p->sun[2]));
  for(int py=0;py<H;py++) for(int px=0;px<W;px++){ V acc=v3(0,0,0); for(int k=0;k<p->spp;k++){ float u=px+.5f+(p->spp>1?JX[k]:0)-C[13],v=py+.5f+(p->spp>1?JY[k]:0)-C[14]; V d=norm(v3(C[3]*C[12]+C[6]*u-C[9]*v,C[4]*C[12]+C[7]*u-C[10]*v,C[5]*C[12]+C[8]*u-C[11]*v));
    float r=hypotf((px-W*.5f)/W,(py-H*.5f)/H); V c=mix(v3(.045f,.12f,.27f),v3(.008f,.022f,.065f),cl(r*1.7f,0,1)); float best=1e9f;
    for(int b=0;b<nb;b++){ const Blk*q=B+b; float zt=q->top+.6f; float t0=0,t1=1e9f; int ax=-1; float lo[3]={q->x0,0,q->zb},hi[3]={q->x1,q->D,zt},oo[3]={o.x,o.y,o.z},dd[3]={d.x,d.y,d.z}; int ok=1;
      for(int i=0;i<3;i++){ if(fabsf(dd[i])<1e-7f){ if(oo[i]<lo[i]||oo[i]>hi[i]) ok=0; continue; } float a=(lo[i]-oo[i])/dd[i],z=(hi[i]-oo[i])/dd[i]; if(a>z){ float w=a;a=z;z=w; } if(a>t0){ t0=a; ax=i; } if(z<t1) t1=z; } if(!ok||t0>=t1||t0>=best) continue;
      #define TH(X,Y) (q->top-q->slope*(Y)+.05f*(fbm((X)*.9f,(Y)*.7f+b*9,4)-.45f))
      V e=add(o,mul(d,t0)); float h=TH(e.x,e.y); V col; float t=t0; int got=0;
      if(e.z<h&&ax!=2){ float dz=h-e.z,al=ax==0?e.y:e.x; float n1=fbm(al*1.3f,e.z*3.1f,4); col=dz<.10f?v3(.50f,.39f,.26f):mix(v3(.40f,.27f,.15f),v3(.17f,.105f,.065f),cl((dz-.1f)*.55f+.55f*(n1-.45f),0,1)); col=mul(col,(.65f+.75f*n1)*(ax==0?.85f:1.25f)); got=1; }
      else if(e.z<q->level&&ax!=2){ float dz=q->level-e.z; col=mix(v3(.07f,.42f,.66f),v3(.012f,.13f,.34f),cl(dz*.55f,0,1)); col=mul(col,(ax==0?.8f:1.1f)*(.92f+.16f*ns(e.x*3+p->time,e.z*4))); if(dz<.035f) col=v3(.75f,.93f,1); got=1; }
      else { float a=t0,pr=t0; for(int i=0;i<70;i++){ V z=add(o,mul(d,a)); float hh=TH(z.x,z.y); float top=fmaxf(hh,q->level); if(z.z<=top+.001f){ float l=pr,w=a; for(int j=0;j<10;j++){ float m=.5f*(l+w); V y=add(o,mul(d,m)); if(y.z<=fmaxf(TH(y.x,y.y),q->level)) w=m; else l=m; } a=w; got=1; break; } pr=a; a+=fmaxf((z.z-top)*.7f,.03f); if(a>t1) break; }
        if(got){ t=a; V z=add(o,mul(d,a)); float hh=TH(z.x,z.y); float g=fbm(z.x*1.7f,z.y*1.7f,5),g2=ns(z.x*24,z.y*24); if(hh>q->level){ float E=.05f; V n=norm(v3(-(TH(z.x+E,z.y)-TH(z.x-E,z.y))/(2*E),-(TH(z.x,z.y+E)-TH(z.x,z.y-E))/(2*E),1)); float wet=ss(.0f,-.02f,hh-q->top-.02f); col=mul(v3(.62f,.49f,.33f),(.68f+.5f*g+.14f*(g2-.5f))*(1-.42f*wet)); float ed=ss(.10f,.0f,hh-q->level); col=mul(col,.35f+1.55f*cl(dot(n,s),0,1)); if(wet>0){ V r2=refl(d,n); col=mix(col,sky(p,norm(v3(r2.x,r2.y,fabsf(r2.z)+.05f)),0),.16f*wet); } col=mix(col,v3(.95f,.98f,1),ed*ss(.40f,.6f,fbm(z.x*4+p->time*.4f,z.y*4,3))*.9f); }
          else { float dp=q->level-hh; V n=wavn(p,z.x*3,z.y*3,.01f,.12f); V r2=refl(d,n); r2.z=fabsf(r2.z); V tr=v3(expf(-dp*2.6f),expf(-dp*.9f),expf(-dp*.6f)); V sb=mul(v3(.50f,.40f,.27f),1.2f*(.7f+.5f*g)); col=add(mulv(sb,tr),mulv(v3(.03f,.27f,.44f),sub(v3(1,1,1),tr))); col=mix(col,sky(p,norm(r2),0),.10f+.6f*powf(1-cl(-dot(d,n),0,1),5)); col=add(col,mul(v3(1,1,.95f),1.2f*powf(cl(dot(norm(r2),s),0,1),200))); float ed=ss(.10f,.0f,dp); col=mix(col,v3(.97f,.99f,1),ed*.85f); } } }
      if(got&&t<best){ best=t; c=col; } }
    acc=add(acc,v3(cl(tone(c.x),0,1),cl(tone(c.y),0,1),cl(tone(c.z),0,1))); } putpx(out+((size_t)py*W+px)*3,acc,p->spp); } }
// ── space: textured spheres + a stretched water shell ──
typedef struct { float x,y,z,r,rot,tilt; int kind; float glow[3]; } Sph;             // kind 0 Earth, 1 Moon, 2 Sun
void space(const float*C,const Sph*S,int n,const float*shell,const uint8_t*tex,int tw,int th,const float*sun,int spp,int W,int H,uint8_t*out){ init(); V o=v3(C[0],C[1],C[2]),sd=norm(v3(sun[0],sun[1],sun[2]));
  for(int py=0;py<H;py++) for(int px=0;px<W;px++){ V acc=v3(0,0,0); for(int k=0;k<spp;k++){ float u=px+.5f+(spp>1?JX[k]:0)-C[13],v=py+.5f+(spp>1?JY[k]:0)-C[14]; V d=norm(v3(C[3]*C[12]+C[6]*u-C[9]*v,C[4]*C[12]+C[7]*u-C[10]*v,C[5]*C[12]+C[8]*u-C[11]*v));
    float neb=fbm(d.x*2.2f+4,d.z*2.2f+d.y,5); V c=add(v3(.004f,.007f,.020f),mul(v3(.020f,.030f,.080f),ss(.42f,.75f,neb))); { float a=px/7.f,b=py/7.f; int i=(int)a,j=(int)b; float r=NX[((j*13+5)&255)*NT+((i*7+j)&255)]; if(r>.985f){ float q=hypotf(a-i-.5f,b-j-.5f); c=add(c,mul(v3(.9f,.95f,1),ss(.24f,0,q)*(r-.985f)*60)); } }
    float best=1e9f; int bi=-1; for(int i=0;i<n;i++){ V oc=sub(o,v3(S[i].x,S[i].y,S[i].z)); float b=dot(oc,d),h=b*b-dot(oc,oc)+S[i].r*S[i].r; float dm=sqrtf(fmaxf(dot(oc,oc)-b*b,0)); if(b<0) c=add(c,mul(v3(S[i].glow[0],S[i].glow[1],S[i].glow[2]),expf(-fmaxf(dm-S[i].r,0)/(S[i].r*.28f))+.25f*expf(-fmaxf(dm-S[i].r,0)/(S[i].r*1.2f)))); if(h>0){ float t=-b-sqrtf(h); if(t>0&&t<best){ best=t; bi=i; } } }
    if(bi>=0){ const Sph*q=S+bi; V n=mul(sub(add(o,mul(d,best)),v3(q->x,q->y,q->z)),1/q->r); float nl=dot(n,sd); float ct=cosf(q->tilt),st=sinf(q->tilt); V m=v3(n.x*ct+n.z*st,n.y,-n.x*st+n.z*ct); float lon=atan2f(m.y,m.x)-q->rot,lat=asinf(cl(m.z,-1,1));
      if(q->kind==0){ float U=lon/(2*PI)+.5f; U-=floorf(U); float X=U*tw-.5f,Y=(.5f-lat/PI)*th-.5f; int i=(int)floorf(X),j=(int)cl(floorf(Y),0,th-2); float a=X-i,b=cl(Y-j,0,1); int i0=(i+tw)%tw,i1=(i+1+tw)%tw; V tc; float*f=(float*)&tc; for(int z=0;z<3;z++){ float w=(tex[((size_t)j*tw+i0)*3+z]*(1-a)+tex[((size_t)j*tw+i1)*3+z]*a)*(1-b)+(tex[((size_t)(j+1)*tw+i0)*3+z]*(1-a)+tex[((size_t)(j+1)*tw+i1)*3+z]*a)*b; w/=255; f[z]=w*w*1.6f; }
        float cd=ss(.50f,.72f,fbm(lon*3+20,lat*5+3,6))*.8f; float l=ss(-.12f,.25f,nl)*fmaxf(nl,0)*1.5f+.10f; c=mul(mix(tc,v3(.95f,.97f,1),cd),l); float sea=ss(.02f,.0f,tc.x-tc.z*.8f); V r=refl(d,n); c=add(c,mul(v3(1,.95f,.85f),sea*.6f*powf(cl(dot(r,sd),0,1),30))); float fr=powf(1-cl(-dot(n,d),0,1),3); c=add(c,mul(v3(.20f,.48f,1),fr*(.25f+.9f*cl(nl+.2f,0,1)))); }
      else if(q->kind==1){ float f=fbm(lon*1.6f+9,lat*2.2f+4,5),g=fbm(lon*8,lat*9,5); float cr=1; for(int z=0;z<14;z++){ float a=NX[z*37]*6.28f-3.14f,b=(NX[z*53+7]-.5f)*2.2f,R=.05f+.13f*NX[z*71+3]; float dx=(lon-a)*cosf(lat),q2=hypotf(dx-6.2832f*roundf(dx/6.2832f),lat-b)/R; if(q2<1.3f) cr*=q2<.85f?.80f+.1f*q2:1+.22f*ss(1.3f,.95f,q2); } float al=(.60f-.26f*ss(.42f,.60f,f)+.24f*(g-.45f))*cr; c=mul(v3(1,.985f,.95f),al*(cl(nl,0,1)*1.75f+.035f)); }
      else { float g=fbm(lon*5,lat*7,5); float mu=cl(-dot(n,d),0,1); c=mul(mix(v3(1.6f,.55f,.08f),v3(3.2f,2.3f,1.1f),mu*.7f+.5f*g),1.2f); } }
    if(shell&&shell[0]>0){ // ellipsoid around S[0]: long axis dir shell[4..6], semi axes shell[1] (long) shell[2], opacity shell[3]
      V ax=norm(v3(shell[4],shell[5],shell[6])); V oc=sub(o,v3(S[0].x,S[0].y,S[0].z)); float k1=1/shell[1],k2=1/shell[2]; float a1=dot(oc,ax),d1=dot(d,ax); V o2=add(mul(sub(oc,mul(ax,a1)),k2),mul(ax,a1*k1)),d2=add(mul(sub(d,mul(ax,d1)),k2),mul(ax,d1*k1)); float A=dot(d2,d2),B=dot(o2,d2),D=B*B-A*(dot(o2,o2)-1);
      if(D>0){ float t=(-B-sqrtf(D))/A,te=(-B+sqrtf(D))/A; if(t>0&&t<best){ if(te>best) te=best; V z=add(oc,mul(d,t)); float z1=dot(z,ax); V n=norm(add(mul(sub(z,mul(ax,z1)),k2*k2),mul(ax,z1*k1*k1))); n=norm(add(n,mul(v3(fbm(z.x*6+shell[7]*.4f,z.y*6+z.z*5,3)-.44f,fbm(z.y*6+3,z.z*6-shell[7]*.4f,3)-.44f,0),.22f))); float th_=(te-t); float al=cl(1-expf(-th_*shell[3]*2.4f),0,.9f); float nl=.35f+.75f*cl(dot(n,sd),0,1); V wc=mul(mix(v3(.10f,.55f,.95f),v3(.02f,.20f,.62f),cl(th_*.9f,0,1)),nl); c=mix(c,wc,al); float fr=powf(1-cl(-dot(n,d),0,1),2.5f); c=add(c,mul(v3(.35f,.75f,1),fr*.75f*nl)); V r=refl(d,n); c=add(c,mul(v3(1,1,1),.9f*powf(cl(dot(r,sd),0,1),60))); } } }
    acc=add(acc,v3(cl(tone(c.x),0,1),cl(tone(c.y),0,1),cl(tone(c.z),0,1))); } putpx(out+((size_t)py*W+px)*3,acc,spp); } }
