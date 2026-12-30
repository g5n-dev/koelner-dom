// Original, dependency-free WebGL 2 viewer. Object records come from the Blender scene.
const V={
 add:(a,b,s=1)=>a.map((x,i)=>x+b[i]*s), mul:(a,s)=>a.map(x=>x*s),
 dot:(a,b)=>a.reduce((t,x,i)=>t+x*b[i],0), cross:([a,b,c],[d,e,f])=>[b*f-c*e,c*d-a*f,a*e-b*d],
 unit:a=>V.mul(a,1/Math.max(.0000001,Math.hypot(...a))),
 min:(a,l,h)=>Math.min(h,Math.max(l,a)), mid:b=>b.slice(0,3).map((x,i)=>(x+b[i+3])*.5),
 mix:(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t),
 rgb:s=>[0,2,4].map(k=>parseInt(s.slice(k,k+2),16)/255),
 pause:()=>new Promise(r=>setTimeout(r,0))
};
function rawContent(id){return document.getElementById(id)?.textContent||''}
function blob64(id,type='application/octet-stream'){
 const a=rawContent(id), out=[];
 if(!a)throw Error('数据不可用 '+id);
 for(let j=0;j<a.length;j+=1048576){
   const s=atob(a.slice(j,j+1048576)), p=new Uint8Array(s.length);
   for(let i=0;i<s.length;i++)p[i]=s.charCodeAt(i);
   out.push(p);
 }
 return new Blob(out,{type});
}
const vsHead=`#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec4 quant;
layout(location=1) in vec2 uv;
uniform highp sampler2D instances;
uniform int start;
uniform vec3 sun, lightX, lightY, sunAt;
uniform float sunR;
out vec3 world;
vec3 calcPos(int i) {
 vec4 s=vec4(quant.xyz/65535.,1.);
 return vec3(dot(s,texelFetch(instances,ivec2(0,i),0)),dot(s,texelFetch(instances,ivec2(1,i),0)),dot(s,texelFetch(instances,ivec2(2,i),0)));
}
vec3 lightingSpace(vec3 V) {
 vec3 v=V-sunAt;return vec3(dot(v,lightX),dot(v,lightY),-dot(v,sun))/sunR;
}
`;
const fsHead=`#version 300 es
precision highp float;
precision highp int;
in vec3 world;
uniform vec4 cut;
`;
const vert=vsHead+`
uniform vec3 target,right,up,dir;
uniform float dist,n,f;
uniform vec2 factor,shear;
uniform bool ortho;
out vec2 texCoord;
out vec3 shad;
flat out vec4 data;
flat out int mat;
void main(){
 int j=gl_InstanceID+start;
 world=calcPos(j);
 shad=lightingSpace(world)*.5+.5;
 vec3 delta=world-target;
 vec2 xy=vec2(dot(delta,right),dot(delta,up))*factor;
 float zm=dist-dot(delta,dir);
 float w=ortho?1.:zm;
 float z=(ortho?(2.*zm-f-n):((f+n)*zm-2.*n*f))/(f-n);
 gl_Position=vec4(xy-shear*w,z,w);
 data=texelFetch(instances,ivec2(3,j),0);
 mat=int(quant.w+.5);
 texCoord=vec2(uv.x,65535.-uv.y)/65535.;
}`;
const shadeV=vsHead+`
void main(){world=calcPos(gl_InstanceID+start);gl_Position=vec4(lightingSpace(world),1.);}`;
const shadeF=fsHead+`
void main(){if(dot(vec4(world,1.),cut)<0.)discard;}`;
const frag=fsHead+`
in vec2 texCoord;
in vec3 shad;
flat in vec4 data;
flat in int mat;
layout(location=0) out vec4 colour;
layout(location=1) out vec4 tags;
uniform sampler2D surface;
uniform sampler2D img0,img1,img2,img3,img4;
uniform highp sampler2DShadow sky;
uniform vec3 sun,eye,dir,right,up;
uniform vec3 age[6];
uniform float shadowPix,nearLit;
uniform bool fast,shadows,ortho;
uniform int style;
float noise(vec3 p) {
 p=fract(p*vec3(.1031,.11369,.13787)); p+=dot(p,p.yzx+19.19);return fract((p.x+p.y)*p.z);
}
float grain(vec3 p) {
 vec3 f=fract(p);f=f*f*(3.-2.*f);vec3 i=floor(p);
 vec4 q=vec4(noise(i),noise(i+vec3(1,0,0)),noise(i+vec3(0,1,0)),noise(i+vec3(1,1,0)));
 i.z+=1.;
 vec4 h=vec4(noise(i),noise(i+vec3(1,0,0)),noise(i+vec3(0,1,0)),noise(i+vec3(1,1,0)));
 q=mix(q,h,f.z);return mix(mix(q.x,q.y,f.x),mix(q.z,q.w,f.x),f.y);
}
float visibility(float cosa){
 if(!shadows||max(max(abs(shad.x-.5),abs(shad.y-.5)),abs(shad.z-.5))>=.499)return 1.;
 vec3 p=shad;p.z-=shadowPix*(.30+min(2.5,sqrt(max(0.,1.-cosa*cosa))/max(cosa,.1))*.49);
 vec2 t=vec2(shadowPix*.69,0.);
 return .25*(texture(sky,p+vec3(t,0.))+texture(sky,p-vec3(t,0.))+texture(sky,p+vec3(t.yx,0.))+texture(sky,p-vec3(t.yx,0.)));
}
vec3 glass(int t) {
 if(t==0)return texture(img0,texCoord).rgb;
 if(t==1)return texture(img1,texCoord).rgb;
 if(t==2)return texture(img2,texCoord).rgb;
 if(t==3)return texture(img3,texCoord).rgb;
 return texture(img4,texCoord).rgb;
}
void main(){
 vec3 dx=dFdx(world),dy=dFdy(world);
 vec3 e=cross(dx,dy);vec3 N=dot(e,e)<1.e-30?dir:normalize(e);
 if(dot(vec4(world,1.),cut)<0.)discard;
 vec4 base=texelFetch(surface,ivec2(mat,0),0);
 vec4 extra=texelFetch(surface,ivec2(mat,1),0);
 int g=int(extra.z+.25)-1;
 vec3 col=base.rgb;
 vec3 V=ortho?dir:normalize(eye-world);
 float direct=dot(N,sun);
 float Lit=max(0.,direct);
 float shadow=(Lit>.0?visibility(Lit):1.);
 float top=.5+.5*N.z;
 float warm=.5-.38*N.x-.27*N.y;
 float back=pow(max(0.,dot(N,normalize(vec3(.56,.36,.47)))),2.);
 float facing=abs(dot(V,N));
 float edge=.95+.05*pow(1.-facing,3.);
 float glint=pow(max(dot(N,normalize(V+sun)),0.),mix(45.,5.,extra.y));
 float fresnel=pow(1.-facing,3.);
 float fine=0.;
 if(!fast&&style==0&&g<0&&(mat<28||mat==70||mat==45||mat==117)){
   float pix=max(length(dx),length(dy));
   float n1=grain(world*.93);
   float n2=grain(world*vec3(5.8,5.8,4.1));
   fine=(n1-.5)*.116+(n2-.5)*.129;
   if(pix<.17)fine+=(grain(world*56.2)-.5)*.169*(1.-smoothstep(.008,.17,pix));
   if(pix<.023)fine+=(grain(world*191.)-.5)*.109;
   col*=1.+fine;
   if(mat<=7)col=mix(col,col*vec3(.925,.99,1.041),1.-n2);
 }
 if(style==1&&mat!=40)col=vec3(.862,.844,.805);
 if(style==2&&mat!=40)col=vec3(.368,.475,.506);
 if(data.y>=0.)col=age[int(data.y+.5)];
 vec3 skyL=vec3(.295,.326,.388)+vec3(.224,.208,.191)*top+vec3(.085,.063,.045)*warm;
 vec3 keyL=vec3(.725,.609,.473)*pow(Lit,.72)*shadow;
 vec3 L=skyL+keyL+.136*back+.061*max(dot(V,N),0.);
 if(nearLit>.01){
    vec3 local=normalize(vec3(.94,.09,.79)-N*.025);
    float a=abs(dot(N,local));
    float height=clamp(world.z/43.,0.,1.);
    float distanceFromWindows=min(abs(abs(world.y)-6.71),abs(abs(world.x-79.20)-6.71));
    float ribbon=1.-smoothstep(0.,3.4,distanceFromWindows);
    float wall=smoothstep(.25,.62,height);
    float lobe=.10+.40*pow(max(dot(N,normalize(vec3(-.52,-.30,.89))),0.),1.7);
    float nearGold=exp(-length((world-vec3(122.55,-.4,3.69))*vec3(.49,.46,1.15)));
    float pool=mix(.5+.33*lobe+.189*a+.18*max(.0,dot(V,N))+.25*top,.49+.30*a+.42*height+.111*ribbon,wall);
    float center=1.-smoothstep(.0,17.,min(abs(world.y),abs(world.x-79.2)));
    pool*=.66+.34*center+.099*ribbon;
    pool+=nearGold*(.54+.57*top);
    pool+=.114*Lit*shadow;
    L=mix(L,pool*vec3(1.026,.945,.841),nearLit);
 }
 if(data.y>=0.)L=mix(L,.694+.412*max(dot(V,N),0.)+vec3(.114)*Lit*shadow,.5);
 vec3 C=col*L*edge;
 if(data.y<0.&&style==0){
    C+=((.44*extra.x+.032)*glint*shadow+.085*extra.x*fresnel)*vec3(1.,.948,.843);
    if(extra.x>.15&&nearLit>0.){
      vec3 reflected=reflect(-V,N);
      float spec=smoothstep(.35,.49,abs(reflected.z))*.17+.65*pow(max(dot(reflected,normalize(vec3(.12,-.24,.97))),0.),8.);
      C=mix(C,C*(.63+.38*abs(reflected.y))+.75*spec*vec3(1.,.94,.85),nearLit*(.23+.66*extra.x));
    }
    if(mat<8)C*=vec3(.977,.936,.887);
    if(g>=0){
      vec3 tile=glass(g);
      float lightWindow=max(nearLit,.0);
      C=mix(col*L*.49,tile,mix(.54,1.,lightWindow))*(1.+lightWindow*.23)+vec3(.025,.062,.091)*(1.+fresnel);
    }
    if(mat==83||mat==94)C=mix(C,col*1.21,.68);
 }
 if(mat==40)C=vec3(.772,.381,.151)*(.83+.12*Lit+.12*top);
 if(style==2)C=mix(C,vec3(.97,.922,.805),.15*max(direct,.0));
 float h=max(0.,max(max(C.x,C.y),C.z)-.85);
 C=C/(1.+h*.71);
 if(data.z>0.)C=mix(C,vec3(1.,.425,.096)*(.65+.395*Lit),.795);
 if(data.w>.0)C=mix(C,vec3(.977,.925,.82),.52);
 colour=vec4(C,1.);
 float id=data.x;
 tags=vec4(.5+.5*dot(N,right),.5+.5*dot(N,up),mod(id,256.)/255.,floor(id/256.)/255.);
}`;
const postV=`#version 300 es
precision highp float;
out vec2 tc;
void main(){
 tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(tc*2.-1.,0.,1.);
}`;
const postF=`#version 300 es
precision highp float;
precision highp int;
in vec2 tc;
uniform sampler2D image,meta;
uniform highp sampler2D dep;
uniform float n,f;
uniform vec2 factor,shear,res;
uniform bool ortho,fast,night;
uniform int selectID,style;
layout(location=0)out vec4 finish;
float Z(float raw){return ortho?mix(n,f,raw):(n*f/(n+(1.-raw)*(f-n)));}
vec3 pos(vec2 uv,float d){
 return vec3((uv*2.-1.+shear)/factor*(ortho?1.:d),-d);
}
int kAt(vec2 uv){vec2 m=texture(meta,uv).zw;return int(round(m.x*255.))+int(round(m.y*255.))*256;}
float rnd(){return fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.0058388))));}
vec3 paper(){
 vec2 q=tc-vec2(.468,.595);
 float d=min(1.,length(q*vec2(1.2,1.12))+.135*(1.-tc.y));
 return night?mix(vec3(.145,.234,.269),vec3(.032,.083,.104),d):
 mix(vec3(.993,.986,.961),vec3(.887,.867,.806),d*.799);
}
void main(){
 float u=texture(dep,tc).r;
 vec2 pixel=1./res;
 bool blank=u>=.99999994;
 float d=Z(u);
 int id=kAt(tc);
 vec3 C=blank?paper():texture(image,tc).rgb;
 float r=rnd();
 if(!blank&&!fast){
    vec3 centre=pos(tc,d);
    vec2 nor=texture(meta,tc).xy*2.-1.;
    vec3 N=vec3(nor,sqrt(max(.0,1.-dot(nor,nor))));
    if(!ortho&&dot(N,centre)>.00001)N.z=-N.z;
    float width=(ortho?1.:d)*2./(res.x*factor.x);
    float radius=clamp(width*19.,.007,3.5);
    float px=clamp(radius/max(width,.000001),5.,33.);
    float occ=0.,line=0.;
    vec2 v=vec2(cos(r*6.28318),sin(r*6.28318));
    mat2 rot=mat2(-.73736888,.6754903,-.6754903,-.73736888);
    for(int i=0;i<16;i++){
       float k=(float(i)+.77)/16.;
       vec2 st=tc+round(v*(1.29+k*k*px))*pixel;
       vec3 e=pos(st,Z(texture(dep,st).r))-centre;
       float l=length(e);
       float ao=max(dot(N,e)/(l+.000001)-.056,0.);
       occ+=ao*(1.-smoothstep(.175,1.35,l/radius));
       if(i<4)line+=smoothstep(.5,4.5,abs(e.z)/(width+.00001))*(1.-.5*float(e.z>.0));
       v=rot*v;
    }
    occ=clamp(occ*(1.82/16.)+.010*line,0.,.53);
    C*=1.-occ*vec3(1.025,1.04,1.052);
    if(style==2)C=mix(C,vec3(.938,.891,.791),min(1.,.24*line));
 }
 if(selectID!=0&&id!=selectID){
    vec2 x=vec2(pixel.x*1.49,0.);
    vec2 y=vec2(0.,pixel.y*1.49);
    if(kAt(tc+x)==selectID||kAt(tc-x)==selectID||kAt(tc+y)==selectID||kAt(tc-y)==selectID)C=vec3(1.,.387,.036);
 }
 if(!blank)C=(C-.41)*1.078+.41;
 finish=vec4(C+.010*(r-.5),1.);
}`;
const resolveF=`#version 300 es
precision highp float;
in vec2 tc;
uniform sampler2D result;
uniform vec2 tap;
uniform float mixSharp;
layout(location=0)out vec4 res;
void main(){
  vec3 col=texture(result,tc).rgb;
  vec2 a=vec2(tap.x*.40,tap.y*.18),b=vec2(-tap.x*.18,tap.y*.40);
  vec3 neighbours=.25*(texture(result,tc+a).rgb+texture(result,tc-a).rgb+texture(result,tc+b).rgb+texture(result,tc-b).rgb);
  res=vec4(mix(neighbours,col,mixSharp),1.);
}`;
const pickF=`#version 300 es
precision highp float;
precision highp int;
uniform highp sampler2D dep;
uniform sampler2D meta;
uniform ivec2 pickPoint;
uniform float n,f;
uniform bool ortho;
layout(location=0)out vec4 packedZ;
void main(){
 float raw=texelFetch(dep,pickPoint,0).r;
 float d=ortho?mix(n,f,raw):n*f/(n+(1.-raw)*(f-n));
 float q=floor(clamp((log2(d)+12.)/24.,0.,1.)*65535.+.5);
 packedZ=vec4(texelFetch(meta,pickPoint,0).zw,mod(q,256.)/255.,floor(q/256.)/255.);
}`;

function obBox(o){
 if(o.b)return o.b;
 const [lo,hi]=D.mesh[o.i].bb,m=o.m,b=[0,0,0,0,0,0];
 for(let k=0;k<3;k++){
    let l=m[k*4+3],h=l;
    for(let j=0;j<3;j++){const v=m[k*4+j];l+=v*(v>0?lo[j]:hi[j]);h+=v*(v>0?hi[j]:lo[j])}
    b[k]=l;b[k+3]=h;
 }
 return o.b=b;
}
function bounds(bbs){
 const t=[1e5,1e5,1e5,-1e5,-1e5,-1e5];
 for(let b of bbs)for(let j=0;j<3;j++){t[j]=Math.min(t[j],b[j]);t[j+3]=Math.max(t[j+3],b[j+3])}
 return bbs.length?t:[0,0,0,1,1,1];
}
function makeProg(g,a,b){
 const p=g.createProgram();
 for(const [t,s] of [[g.VERTEX_SHADER,a],[g.FRAGMENT_SHADER,b]]){
    const o=g.createShader(t);g.shaderSource(o,s);g.compileShader(o);
    if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(o));
    g.attachShader(p,o);g.deleteShader(o);
 }
 g.linkProgram(p);
 if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
 const locs={};
 const loc=k=>locs[k]??(locs[k]=g.getUniformLocation(p,k));
 return {use:()=>g.useProgram(p),id:p,
   i:(k,v)=>g.uniform1i(loc(k),v),f:(k,v)=>g.uniform1f(loc(k),v),
   xy:(k,v)=>g.uniform2fv(loc(k),v),xyz:(k,v)=>g.uniform3fv(loc(k),v),
   vec:(k,v)=>g.uniform4fv(loc(k),v),xyi:(k,v)=>g.uniform2iv(loc(k),v)};
}
function cameraFor(code){
 const c=D.cams[code]||D.cams.A1;
 const dir=c.mx.slice(0,3).map(e=>e[2]),up=c.mx.slice(0,3).map(e=>e[1]);
 const ortho=c.ortho>0;
 return {name:code,target:V.add(c.co,dir,-c.radius),dir,up,dist:c.radius,shift:[...c.shift],
   fov:36/c.lens,span:ortho?c.ortho:c.radius*36/c.lens,aspect:c.aspect,ortho};
}
class DomViewer{
 constructor(canvas,onupdate){
  this.canvas=canvas;this.notify=onupdate||(()=>{});
  this.viewer={name:'',isolation:null,hidden:new Set(),section:[0,0,0,1],stage:0,age:0,theme:0,night:false,highlight:0,fade:false,explode:1,selected:0};
  this.setCam('A1');this.objects=[];this.shown=[];this.uploaded={};
  this.ids=D.sids[1].filter(id=>D.objects[id].p);
  this.drawData=new Float32Array(16*2048);
  this.g=canvas.getContext('webgl2',{antialias:false,alpha:false,depth:false,powerPreference:'high-performance',preserveDrawingBuffer:true});
  if(!this.g||!self.DecompressionStream)throw new Error('浏览器缺少 WebGL 2 或解压功能');
  const g=this.g;let ext=g.getExtension('WEBGL_debug_renderer_info');
  this.card=ext?g.getParameter(ext.UNMASKED_RENDERER_WEBGL):'';
  this.cpu=/SwiftShader|llvmpipe|software/i.test(this.card);
  this.mobile=/Mobile|Android/i.test(navigator.userAgent)||window.matchMedia('(pointer: coarse)').matches;
  this.initial=this.cpu?'d':this.mobile?'q':'f';
  this.level=this.initial;
  this.status='加载三维数据';
  this.live=false;this.fast=false;this.disposed=false;
  this.maxTex=g.getParameter(g.MAX_TEXTURE_SIZE);
  this.shadowRes=Math.min(this.maxTex,this.cpu?1536:this.mobile?2048:3072);
  this.prog=makeProg(g,vert,frag);this.ss=makeProg(g,shadeV,shadeF);
  this.resolve=makeProg(g,postV,resolveF);this.post=makeProg(g,postV,postF);this.pickM=makeProg(g,postV,pickF);
  this.tex={};this.glasstex=[];
  this.tex.instance=this.makeTex(4,2048,g.RGBA32F,g.RGBA,g.FLOAT);
  const mt=new Float32Array(256*2*4);
  for(const [i,m] of D.mat.entries()){
    mt.set([...m.rgb.map(x=>x/255),1],i*4);
    mt.set([m.metal,m.rough,m.tex+1,0],(i+256)*4);
  }
  this.tex.material=this.makeTex(256,2,g.RGBA32F,g.RGBA,g.FLOAT,mt);
  this.sfb=this.fbo(this.shadowRes,this.shadowRes,0,true,true);
  this.pfb=this.fbo(1,1,1,false);
  this.f=null;this.glassReady=false;
  this.loadGlass();
  canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();this.disposed=true;this.notify('lost')});
  this.refreshRecords();
 }
 setCam(code){
   this.cam=cameraFor(code);
   this.baseCam=code;
   this.dirtyShadow=true;
 }
 recenter(){
   this.setCam(this.baseCam);
   this.request();
 }
 async loadGlass(){
   const g=this.g;
   const glass=[];
   for(let i=0;i<5;i++)this.glasstex.push(this.makeTex(1,1,g.RGBA8,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array([71,107,137,255])));
   for(let i=0;i<5;i++){
     const u=D.web?'assets/glass'+i+'.webp':URL.createObjectURL(blob64('glass'+i,'image/webp')),m=new Image();m.src=u;
     try{
       await m.decode();
       g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,this.glasstex[i]);
       g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,false);
       g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,m);
       g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);
       g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
       g.generateMipmap(g.TEXTURE_2D);
     }catch(e){console.warn('玻璃纹理加载失败',i,e)}finally{if(!D.web)URL.revokeObjectURL(u)}
   }
   this.glassReady=true;if(this.live)this.request();
 }
 makeTex(w,h,kind,format,type,arr=null){
    const g=this.g,t=g.createTexture();
    g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,t);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);
    g.texImage2D(g.TEXTURE_2D,0,kind,w,h,0,format,type,arr);return t;
 }
 fbo(w,h,count,depth,shadow=false){
    const g=this.g,fb=g.createFramebuffer(),a={fb,w,h,rgb:[]};
    g.bindFramebuffer(g.FRAMEBUFFER,fb);
    let att=[];
    for(let j=0;j<count;j++){
       a.rgb.push(this.makeTex(w,h,g.RGBA8,g.RGBA,g.UNSIGNED_BYTE));att.push(g.COLOR_ATTACHMENT0+j);
       g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0+j,g.TEXTURE_2D,a.rgb[j],0);
    }
    if(depth){
       a.z=this.makeTex(w,h,g.DEPTH_COMPONENT24,g.DEPTH_COMPONENT,g.UNSIGNED_INT);
       if(shadow){
         g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
         g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);
         g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);
         g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL);
       }
       g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,a.z,0);
    }
    g.drawBuffers(count?att:[g.NONE]);if(!count)g.readBuffer(g.NONE);
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('帧缓冲区不可用');
    g.bindFramebuffer(g.FRAMEBUFFER,null);return a;
 }
 releaseFbo(a){
    const g=this.g;if(a){for(let t of [...a.rgb,a.z])if(t)g.deleteTexture(t);g.deleteFramebuffer(a.fb)}
 }
 bind(p,name,t,i){
    const g=this.g;
    g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,t);p.i(name,i);
 }
 async decode(t){
    if(this.uploaded[t])return;
    if(this.loading?.[t])return this.loading[t];
    if(!D.web&&!document.getElementById('geom'+t))return;
    this.loading??={};
    return this.loading[t]=this.unpack(t);
 }
 async unpack(t){
    let stream;
    if(D.web){
      if(!['d','q','f'].includes(t))throw Error('模型级别不可用');
      const res=await fetch('assets/'+t+'.bin');
      if(!res.ok)throw Error('请检查模型数据 '+t);
      stream=res.body;
    }else stream=blob64('geom'+t,'application/gzip').stream();
    const r=stream.pipeThrough(new DecompressionStream('gzip')).getReader();
    const g=this.g,out=[];
    let carry=new Uint8Array(0),pos=0,k=0,done=false,time=performance.now();
    async function reserve(n){
       if(carry.length-pos>=n)return true;
       if(done)return false;
       const chunks=[carry.subarray(pos)];
       let len=chunks[0].length;
       do{
          const h=await r.read();
          if(h.done){done=true;break}
          len+=h.value.length;chunks.push(h.value);
       }while(len<Math.max(n,8388608));
       carry=new Uint8Array(len);pos=0;let j=0;
       for(let a of chunks){carry.set(a,j);j+=a.length}
       return len>=n;
    }
    while(await reserve(20)){
       const dv=new DataView(carry.buffer,pos,20);
       const id=dv.getUint32(0,true),nv=dv.getUint32(4,true),nt=dv.getUint32(8,true),lanes=dv.getUint32(12,true),ni=dv.getUint32(16,true);
       pos+=20;
       if(id!==k||![4,6].includes(lanes)||nv===0||!(await reserve(nv*lanes*2+ni)))throw Error('网格记录损坏 '+id);
       const vs=new Uint16Array(nv*lanes);
       for(let j=0;j<lanes;j++){
          let old=0;
          for(let i=0;i<nv;i++)vs[i*lanes+j]=old=(old+carry[pos+i]+(carry[pos+nv+i]<<8))&65535;
          pos+=nv*2;
       }
       const ind=nv>65535?new Uint32Array(nt*3):new Uint16Array(nt*3);
       let old=0,end=pos+ni;
       for(let j=0;j<ind.length;j++){
          let v=0,offset=0,b;
          do{b=carry[pos++];v|=(b&127)<<offset;offset+=7}while(b&128)
          old+=(v>>>1)^-(v&1);
          if(old>=nv||old<0)throw Error('顶点索引越界 '+id);
          ind[j]=old;
       }
       if(pos!==end)throw Error('网格索引受损 '+id);
       const va=g.createVertexArray();
       g.bindVertexArray(va);
       const vb=g.createBuffer(),ib=g.createBuffer();
       g.bindBuffer(g.ARRAY_BUFFER,vb);g.bufferData(g.ARRAY_BUFFER,vs,g.STATIC_DRAW);
       g.enableVertexAttribArray(0);g.vertexAttribPointer(0,4,g.UNSIGNED_SHORT,false,lanes*2,0);
       if(lanes===6){g.enableVertexAttribArray(1);g.vertexAttribPointer(1,2,g.UNSIGNED_SHORT,false,lanes*2,8)}
       g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,ib);g.bufferData(g.ELEMENT_ARRAY_BUFFER,ind,g.STATIC_DRAW);g.bindVertexArray(null);
       out.push({va,vb,ib,count:ind.length,type:nv>65535?g.UNSIGNED_INT:g.UNSIGNED_SHORT});k++;
       if(performance.now()-time>29){
          this.progress={t,k};
          this.notify('progress');await V.pause();time=performance.now();
       }
    }
    if(k!==D.mesh.length||pos!==carry.length)throw Error('网格数量与目录不一致');
    this.uploaded[t]=out;this.progress=null;
    this.notify('decoded');
 }
 async load(){
    await this.decode('d');this.live=true;this.dirtyShadow=true;this.request();this.notify('ready');
    if(this.initial!=='d')await this.quality(this.level);
 }
 async quality(t){
    this.level=t;this.notify('progress');
    if(t==='f'&&!this.uploaded.q){
      await this.decode('q');
      this.dirtyShadow=true;this.request();
    }
    if(t!==this.level)return;
    await this.decode(t);this.dirtyShadow=true;this.request();this.notify('quality');
 }
 set(ids,update={},cam=null){
    this.ids=ids;
    Object.assign(this.viewer,update);
    if(cam)this.setCam(cam);
    this.refreshRecords();this.request();
 }
 offset(o){
    if(!o.d||this.viewer.name!=='explode')return [0,0,0];
    return V.mul(o.d,D.explode[o.e][V.min(Math.round(this.viewer.explode)-1,0,238)]);
 }
 refreshRecords(){
   const v=this.viewer,list=[];
   for(const id of this.ids){
     const o=D.objects[id];
     if(v.hidden.has(id))continue;
     if(v.isolation&&!v.isolation.has(id))continue;
     if(v.stage===1&&o.g.startsWith('00'))continue;
     const offset=this.offset(o);
     const b=obBox(o).map((x,i)=>x+offset[i%3]);
     const c=V.mid(b),e=b.slice(0,3).map((x,i)=>b[i+3]-x);
     list.push({id,o,b,c,r:Math.hypot(...e)*.5,offset});
   }
   list.sort((a,b)=>a.o.i-b.o.i);
   this.objects=list;
   this.bounds=bounds(list.map(r=>r.b));
   this.dirtyShadow=true;
 }
 update(changes,fast=false){
    Object.assign(this.viewer,changes);
    if(['stage','isolation','hidden','explode','name'].some(k=>Object.hasOwn(changes,k)))this.refreshRecords();
    if('section'in changes)this.dirtyShadow=true;
    this.request(fast);
 }
 frameView(w,h){
    const c=this.cam;
    const dir=V.unit(c.dir),right=V.unit(V.cross(c.up,dir)),up=V.cross(dir,right);
    const eye=V.add(c.target,dir,c.dist);
    let dim=Math.min(w*Math.max(1,1/c.aspect),h*Math.max(1,c.aspect))*.96;
    if(c.name[0]==='H'||c.name[0]==='Q')dim*=.858;
    const span=c.ortho?c.span:c.dist*c.fov;
    const factor=[w,h].map(u=>2*dim/u/(c.ortho?span:c.fov));
    const shear=[w,h].map((u,j)=>2*c.shift[j]*dim/u);
    const n=c.ortho?-1300:V.min(c.dist*.006,.009,1.3),f=c.ortho?2400:Math.max(560,c.dist+650);
    return {...c,dir,up,right,eye,span,n,f,factor,shear,w,h,dim};
 }
 nearBounds(C,row){
    const {c,r}=row;
    const delta=V.add(c,C.target,-1);
    const z=C.dist-V.dot(delta,C.dir),w=C.ortho?1:z;
    if(z< C.n-r||z>C.f+r)return false;
    let x=V.dot(delta,C.right),y=V.dot(delta,C.up);
    const sx=1/C.factor[0],sy=1/C.factor[1];
    if(!C.ortho&&z<r)return true;
    if(Math.abs(x-C.shear[0]*sx*w)>w*sx+r*(C.ortho?1:Math.hypot(1,sx*(1+Math.abs(C.shear[0])))))return false;
    if(Math.abs(y-C.shear[1]*sy*w)>w*sy+r*(C.ortho?1:Math.hypot(1,sy*(1+Math.abs(C.shear[1])))))return false;
    return true;
 }
 sendItems(C,t,p,shade=false,fast=false){
    const g=this.g, v=this.viewer, groups=[];
    let j=0,last=-1,tri=0;
    for(const row of this.objects){
       const {o,id,offset,c,r}=row;
       if(!shade&&!this.nearBounds(C,row))continue;
       const {section}=v;
       if(section[0]*c[0]+section[1]*c[1]+section[2]*c[2]+section[3]<-r)continue;
       const {m,i}=o,[lo,hi]=D.mesh[i].bb;
       const base=16*j;
       if(last!==i){groups.push({i,first:j,n:0});last=i}
       groups[groups.length-1].n++;
       for(let k=0;k<3;k++){
          const d=4*k;
          let shift=m[d+3]+offset[k];
          for(let l=0;l<3;l++){
             this.drawData[base+d+l]=m[d+l]*Math.max(.000001,hi[l]-lo[l]);
             shift+=m[d+l]*lo[l];
          }
          this.drawData[base+d+3]=shift;
       }
       const selected=(id===v.selected&&this.objects.length>1) || (v.mark?.has(id));
       this.drawData[base+12]=id;
       this.drawData[base+13]=v.age===1?o.u??-1:v.age===2?o.v??-1:-1;
       this.drawData[base+14]=selected?1:0;
       this.drawData[base+15]=v.fade&&!selected?1:0;
       j++;
    }
    this.bind(p,'instances',this.tex.instance,0);
    if(!j)return 0;
    g.texSubImage2D(g.TEXTURE_2D,0,0,0,4,j,g.RGBA,g.FLOAT,this.drawData,0);
    const geo=this.uploaded[t];
    for(const {i,n,first}of groups){
       const m=geo[i];p.i('start',first);g.bindVertexArray(m.va);
       g.drawElementsInstanced(g.TRIANGLES,m.count,m.type,0,n);
       tri+=m.count*n/3;
    }
    g.bindVertexArray(null);
    if(!shade)this.shown=[j,tri,t,groups.length];
    return tri;
 }
 renderShadow(C,fast){
   const g=this.g;
   const r=this.bounds,c=V.mid(r);
   const whole=Math.max(.55,Math.hypot(...r.slice(0,3).map((v,i)=>r[i+3]-v))*.506);
   const sun=V.unit([-.93,-.517,.864]),lightX=V.unit([.517,-.93,0]),lightY=V.cross(sun,lightX);
   let sunAt=c,sunR=whole;
   this.shadow={sun,lightX,lightY,sunAt,sunR};
   const p=this.ss;p.use();
   g.enable(g.DEPTH_TEST);
   g.bindFramebuffer(g.FRAMEBUFFER,this.sfb.fb);
   g.viewport(0,0,this.sfb.w,this.sfb.h);
   g.clear(g.DEPTH_BUFFER_BIT);
   this.sunUniforms(p);
   this.sendItems(C,this.uploaded.q?'q':'d',p,true);
   this.dirtyShadow=false;
 }
 sunUniforms(p){
    p.vec('cut',this.viewer.section);
    const s=this.shadow;
    p.xyz('sun',s.sun);p.xyz('lightX',s.lightX);p.xyz('lightY',s.lightY);p.xyz('sunAt',s.sunAt);p.f('sunR',s.sunR);
 }
 request(fast=false){
    if(this.disposed||!this.live)return;
    if(this.idle)clearTimeout(this.idle);
    this.fast=!!fast;
    if(fast)this.idle=setTimeout(()=>this.request(false),185);
    if(!this.scheduled){
       const run=()=>{
         if(this.scheduled!==run)return;
         clearTimeout(this.backup);this.scheduled=null;this.draw(this.fast);
       };
       this.scheduled=run;
       requestAnimationFrame(run);this.backup=setTimeout(run,184);
    }
 }
 draw(fast=false){
    if(this.disposed||!this.live)return;
    const start=performance.now();
    const g=this.g,can=this.canvas,v=this.viewer;
    const cw=can.clientWidth,ch=can.clientHeight;
    if(!cw||!ch)return;
    const budget=this.cpu?(fast?360000:1690000):this.mobile?(fast?590000:2540000):(fast?1410000:6600000);
    const dpi=Math.min(fast?1.02:Math.max(2.12,window.devicePixelRatio||1),Math.sqrt(budget/(cw*ch)),this.maxTex/Math.max(cw,ch));
    const w=Math.round(cw*dpi),h=Math.round(ch*dpi);
    if(!this.f||this.f.w!==w||this.f.h!==h){
       const key=fast?'fQuick':'fSlow';
       let a=this[key];
       if(!a||a.w!==w||a.h!==h){this.releaseFbo(a);a=this[key]=this.fbo(w,h,2,true)}
       this.f=a;
       }
    let screenW=w,screenH=h;
    const resolve=!fast&&!this.cpu;
    if(resolve){
       if(!this.final||this.final.w!==w||this.final.h!==h){
           this.releaseFbo(this.final);this.final=this.fbo(w,h,1,false);
           g.bindTexture(g.TEXTURE_2D,this.final.rgb[0]);
           g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);
           g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
       }
       screenW=Math.min(w,Math.round(cw*(window.devicePixelRatio||1)));
       screenH=Math.min(h,Math.round(ch*(window.devicePixelRatio||1)));
    }
    if(can.width!==screenW||can.height!==screenH){
       can.width=screenW;can.height=screenH;
    }
    const C=this.C=this.frameView(w,h);
    g.disable(g.BLEND);g.disable(g.CULL_FACE);g.enable(g.DEPTH_TEST);
    g.depthFunc(g.LESS);g.depthMask(true);g.clearDepth(1.);
    if(!this.shadow||(!fast&&this.dirtyShadow))this.renderShadow(C,fast);
    g.bindFramebuffer(g.FRAMEBUFFER,this.f.fb);
    g.viewport(0,0,w,h);
    g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
    const p=this.prog;p.use();
    this.sunUniforms(p);
    for(let k of ['dir','target','right','up','eye'])p.xyz(k,C[k]);
    for(let k of ['factor','shear'])p.xy(k,C[k]);
    p.f('dist',C.dist);p.i('ortho',C.ortho);p.f('n',C.n);p.f('f',C.f);
    p.f('nearLit',/^(A6|B[1234578]|E[12]|J(970|1164|1230|1322|1690|1796|1804|1860|1863|1864|1889|1918|1924|1939|1945|1948|1956|1960|1973|1998|2004|2007)|K[1-6]|P4)$/.test(C.name)&&!C.ortho?V.min((147-C.dist)/51,0,1):0);
    p.f('shadowPix',1/this.shadowRes);p.i('shadows',!fast&&!this.dirtyShadow);
    p.i('fast',fast);p.i('style',v.theme);
    p.xyz('age[0]',D.age.flatMap(row=>V.rgb(row[3])));
    this.bind(p,'surface',this.tex.material,1);
    this.bind(p,'sky',this.sfb.z,2);
    this.glasstex.forEach((a,i)=>this.bind(p,'img'+i,a,i+3));
    const t=fast?'d':this.uploaded[this.level]?this.level:this.uploaded.q?'q':'d';
    this.sendItems(C,t,p,false,fast);
    g.bindFramebuffer(g.FRAMEBUFFER,resolve?this.final.fb:null);
    g.disable(g.DEPTH_TEST);
    const q=this.post;q.use();
    q.xy('res',[w,h]);q.f('n',C.n);q.f('f',C.f);
    q.xy('factor',C.factor);q.xy('shear',C.shear);q.i('ortho',C.ortho);q.i('fast',fast);q.i('night',v.night);
    q.i('selectID',this.objects.length>1?v.selected:0);q.i('style',v.theme);
    this.bind(q,'image',this.f.rgb[0],0);this.bind(q,'dep',this.f.z,1);this.bind(q,'meta',this.f.rgb[1],2);
    g.drawArrays(g.TRIANGLES,0,3);
    if(resolve)this.present(screenW,screenH);
    this.elapsed=performance.now()-start;this.status='ready';this.notify('draw');
 }
 present(sw,sh){
    const g=this.g,p=this.resolve;
    const w=this.final.w,h=this.final.h;
    if(this.canvas.width!==sw)this.canvas.width=sw;
    if(this.canvas.height!==sh)this.canvas.height=sh;
    g.bindFramebuffer(g.FRAMEBUFFER,null);g.viewport(0,0,sw,sh);p.use();
    this.bind(p,'result',this.final.rgb[0],0);
    p.xy('tap',[Math.max(.95/sw,1.39/w),Math.max(.95/sh,1.39/h)]);
    p.f('mixSharp',sw===w?.49:.25);g.drawArrays(g.TRIANGLES,0,3);
 }
 getPoint(x,y,depth){
    const C=this.C;
    if(!C)return;
    const s=C.ortho?1:depth;
    const dx=(x*2-1+C.shear[0])*s/C.factor[0];
    const dy=(1-y*2+C.shear[1])*s/C.factor[1];
    return V.add(V.add(V.add(C.eye,C.dir,-depth),C.right,dx),C.up,dy);
 }
 pick(x,y){
    if(!this.live||!this.C||this.disposed)return null;
    const g=this.g,C=this.C,q=this.pickM;
    const ix=V.min(Math.floor(x*C.w),0,C.w-1),iy=V.min(Math.floor((1-y)*C.h),0,C.h-1);
    g.bindFramebuffer(g.FRAMEBUFFER,this.pfb.fb);g.viewport(0,0,1,1);q.use();
    q.xyi('pickPoint',[ix,iy]);q.f('n',C.n);q.f('f',C.f);q.i('ortho',C.ortho);
    this.bind(q,'dep',this.f.z,1);this.bind(q,'meta',this.f.rgb[1],2);
    g.disable(g.DEPTH_TEST);g.drawArrays(g.TRIANGLES,0,3);
    const z=new Uint8Array(4);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,z);
    g.bindFramebuffer(g.FRAMEBUFFER,null);
    const id=z[0]+256*z[1];
    if(!id)return null;
    let d=Math.pow(2,(z[2]+z[3]*256)/65535*24-12);
    return {id,depth:d,pt:this.getPoint((ix+.5)/C.w,1-(iy+.5)/C.h,d)};
 }
 fit(b=this.bounds,keep=true){
    if(!b)return;
    const c=this.cam;
    c.target=V.mid(b);
    const diameter=Math.max(.07,Math.hypot(...b.slice(0,3).map((x,i)=>b[i+3]-x)));
    const can=this.canvas;
    c.shift=[0,0];c.aspect=1;
    if(!keep){c.dir=V.unit([-.614,-.858,.428]);c.up=[0,0,1]}
    c.fov=.742;c.dist=diameter*1.53;c.span=diameter*1.095;
    this.request();
 }
 orbit(dx,dy){
    let c=this.cam;
    const r=V.unit(V.cross(c.up,c.dir));
    const azi=Math.atan2(-r[0],r[1])-dx*.007;
    const elev=V.min(Math.asin(V.min(c.dir[2],-1,1))+dy*.007,-1.570695,1.570695);
    c.dir=[Math.cos(azi)*Math.cos(elev),Math.sin(azi)*Math.cos(elev),Math.sin(elev)];c.up=[0,0,1];
    this.request(true);
 }
 pan(x,y){
    if(!this.C)return;
    const c=this.cam,cv=this.frameView(this.canvas.clientWidth,this.canvas.clientHeight);
    c.target=V.add(V.add(c.target,cv.right,-x*cv.span/cv.dim),cv.up,y*cv.span/cv.dim);
    this.request(true);
 }
 zoom(k,x=.5,y=.5){
    if(!this.C)return;
    const c=this.cam,cv=this.frameView(this.canvas.clientWidth,this.canvas.clientHeight);
    k=V.min(k,.022/cv.span,1060/cv.span);
    const dx=(2*x-1+cv.shear[0])*(c.ortho?1:c.dist)/cv.factor[0];
    const dy=(1-2*y+cv.shear[1])*(c.ortho?1:c.dist)/cv.factor[1];
    c.target=V.add(V.add(c.target,cv.right,dx*(1-k)),cv.up,dy*(1-k));
    if(c.ortho)c.span*=k;else c.dist*=k;
    this.request(true);
 }
 projection(){
    const c=this.cam;
    if(c.ortho){
        c.fov=.748;c.dist=c.span/c.fov;
    }else c.span=c.fov*c.dist;
    c.ortho=!c.ortho;this.request();
 }
}
