/* Off-line WebGL2 gallery. Coordinates remain in metres throughout the renderer.
   The WebGL material previews are derived from the authored Cycles swatches.
   Original full-resolution triangles, vertex attributes and segment boundaries. */
'use strict';
function decode64(base){
 const raw=atob(base),a=new Uint8Array(raw.length)
 for(let i=0;i<raw.length;i++)a[i]=raw.charCodeAt(i)
 return a
}
async function uncompress(base){
 const bytes=typeof base==='string'?decode64(base):await base
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'))
 return new Uint8Array(await new Response(stream).arrayBuffer())
}
function readBuffers(data,raw){
 const n=data.nv,k=data.nt*3,offset=n*16
 if(offset+k*4!==raw.length)throw Error('数据长度异常')
 const bytes=new Uint8Array(offset),ix=new Uint32Array(k)
 for(let j=0;j<16;j++){
   for(let v=0,s=0;v<n;v++){s=(s+raw[j*n+v])&255;bytes[v*16+j]=s}
 }
 for(let t=0,i=offset,prev=0;t<k;t++,i++){
    let d=raw[i]+(raw[i+k]<<8)+(raw[i+2*k]<<16)+(raw[i+3*k]<<24)
    prev+=(d>>>1)^-(d&1)
    if(prev<0||prev>=n)throw Error('三角面索引异常')
    ix[t]=prev
 }
 return [bytes,ix]
}
const svHead=`#version 300 es
precision highp float;
precision highp int;
layout(location=0) in vec3 xyz;
layout(location=1) in vec2 oct;
layout(location=2) in vec2 st;
layout(location=3) in vec4 info;
uniform vec3 lower,extent,centre;
uniform vec3 diff[10];
uniform mat3 basis;
uniform vec3 halfbox;
vec3 project(vec3 p){return (basis*(p-centre))/halfbox;}
`
const vSh=svHead+`
void main(){
 vec3 p=lower+xyz*extent+diff[int(info.y+.5)];
 gl_Position=vec4(project(p),1.);
}
`
const vPol=svHead+`
uniform vec4 uvRange;
out vec3 pLocal;
out vec3 pWorld;
out vec3 nLocal;
out vec2 tx;
out float cheek;
flat out int idx;
flat out int part;
vec3 unitNormal(vec2 a){
  vec3 n=vec3(a,1.-abs(a.x)-abs(a.y));
  if(n.z<0.0)n.xy=(1.-abs(n.yx))*mix(vec2(-1),vec2(1),step(vec2(0),n.xy));
  return normalize(n);
}
void main(){
 idx=int(info.x+.5);part=int(info.y+.5);
 pLocal=lower+xyz*extent;
 pWorld=pLocal+diff[part];
 nLocal=unitNormal(oct);
 tx=uvRange.xy+st*uvRange.zw;
 cheek=info.z/255.;
 gl_Position=vec4(project(pWorld),1.);
}
`
const fSh=`#version 300 es
precision highp float;
void main(){}
`
const fPol=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DShadow;
precision highp sampler2DArray;
uniform mat3 basis,lightBasis;
uniform vec3 centre,lightCentre,lightSpan;
uniform vec4 albedo[64],material[64];
uniform int mode;
uniform float lightLevel;
uniform sampler2DShadow shadowMap;
uniform sampler2DArray weave;
in vec3 pLocal;
in vec3 pWorld;
in vec3 nLocal;
in vec2 tx;
in float cheek;
flat in int idx;
flat in int part;
layout(location=0) out vec4 frag;
layout(location=1) out vec4 attrib;
float clip1(float x){return clamp(x,0.,1.);}
float hash3(vec3 p) {
  p=fract(p*vec3(.1031,.103,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);
}
float noise(vec3 p){
 vec3 a=floor(p),b=fract(p);b=b*b*(3.-2.*b);
 vec3 u=vec3(1,0,0),v=vec3(0,1,0),w=vec3(0,0,1);
 return mix(mix(mix(hash3(a),hash3(a+u),b.x),mix(hash3(a+v),hash3(a+u+v),b.x),b.y),
            mix(mix(hash3(a+w),hash3(a+u+w),b.x),mix(hash3(a+v+w),hash3(a+u+v+w),b.x),b.y),b.z);
}
float visibility(vec3 p,vec3 n,vec3 l){
  float slope=sqrt(max(0.,1.-pow(max(0.,dot(n,l)),2.)));
  vec3 q=(lightBasis*(p+n*(.00048+.0013*slope)-lightCentre))/lightSpan;
  if(max(max(abs(q.x),abs(q.y)),abs(q.z))>=.998)return 1.;
  q=q*.5+.5;
  q.z-=.000071+.00011*slope;
  vec2 stepSize=1./vec2(textureSize(shadowMap,0));
  float vis=0.;
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
    vec2 ofs=vec2(i,j)*stepSize*1.19;
    vis+=texture(shadowMap,q+vec3(ofs,0));
  }
  return vis/9.;
}
vec3 illuminate(vec3 n,vec3 v,vec3 l,vec3 radiance,vec3 pigment,float metallic,float rough){
    vec3 h=normalize(v+l);
    float nl=max(0.,dot(n,l)),nv=max(0.,dot(n,v)),nh=max(0.,dot(n,h)),hv=max(0.,dot(h,v));
    float a=rough*rough,a2=a*a,j=(a+1.)*(a+1.)*.125;
    float p=(nh*nh)*(a2-1.)+1.;
    float D=a2/(3.1415927*p*p+.000043);
    float g=1./(4.*(nv*(1.-j)+j)*(nl*(1.-j)+j)+.0001);
    vec3 F0=mix(vec3(.043),pigment,metallic);
    vec3 F=F0+(1.-F0)*pow(1.-clamp(hv,0.,1.),5.);
    return (pigment*(1.-metallic*.81)*(1.-F)*.3183099+F*D*g)*radiance*nl;
}
vec3 film(vec3 c){
 c=max(c,vec3(0));
 c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 return pow(clamp(c,0.,1.),vec3(1./2.2));
}
void main(){
  vec3 n=normalize(nLocal);
  vec3 v=vec3(basis[0].z,basis[1].z,basis[2].z);
  if(dot(n,v)<-.015)n=-n;
  vec3 l=vec3(lightBasis[0].z,lightBasis[1].z,lightBasis[2].z);
  vec4 params=material[idx];
  vec4 c=albedo[idx];
  vec3 pigment=c.rgb;
  float met=c.w,rough=params.x;
  vec3 tex=texture(weave,vec3(tx,max(0.,params.y))).rgb;
  float a=noise(pLocal*10.7),b=noise(pLocal*48.9+vec3(13.,6.,8.)),w=noise(pLocal*145.);
  float marks=b*.61+w*.39;
  float tooth=hash3(floor(pLocal*1253.77));
  float wear=.39+.61*smoothstep(.15,.463,marks);
  float g=0.;
  if(mode==1||(mode==2&&params.z!=1.)){
    pigment=vec3(.526,.462,.362);rough=.821;met=.026;
  }else if(mode==3){
    pigment=vec3(.054,.156,.202);rough=.48;met=.021;
  }else{
    if(params.y>=0.){
      g=tex.r*wear*.92;
      pigment=mix(pigment,pigment*.42,tex.g);
      pigment=mix(pigment,vec3(.391,.187,.045),tex.b*.92);
      pigment=mix(pigment,mix(vec3(.436,.173,.036),vec3(.963,.761,.346),smoothstep(.218,.657,marks)),g);
      met+=.62*g;rough-=.18*g;
    }
    if(params.z>1.5)pigment=mix(pigment,vec3(.32,.044,.019),cheek);
  }
  float contrast=(mode==1||mode==2)?.42:1.;
  pigment*=mix(1.,(.83+.34*a)*(.89+.205*b)*(.945+.127*w)*(.955+.079*tooth)*(.34+.66*wear),contrast);
  vec3 dv=dFdx(pWorld),dw=dFdy(pWorld);
  vec3 ux=cross(dw,n),uy=cross(n,dv);
  float det=dot(ux,dv);
  float we=tooth*.000026+marks*.00069+w*.00024+g*.00051;
  vec3 dn=sign(det)*(dFdx(we)*ux+dFdy(we)*uy);
  n=normalize(n-clamp(dn/(abs(det)+1.e-9),vec3(-.114),vec3(.114)));
  vec3 nv=basis*n;
  float sh=visibility(pWorld,n,l);
  float fall=.86+.14*clamp(n.z,-1.,1.);
  vec3 side=transpose(basis)*normalize(vec3(.882,.102,.662));
  vec3 edge=transpose(basis)*normalize(vec3(.662,.494,-.789));
  vec3 up=transpose(basis)*normalize(vec3(-.081,-.83,.462));
  rough=clamp(rough+.081*(.5-b),.136,.99);
  vec3 energy=pigment*vec3(.322,.324,.35)*fall*(1.-.345*met);
  energy+=illuminate(n,v,l,vec3(3.52,3.09,2.59)*(.052+.948*sh),pigment,met,rough);
  energy+=illuminate(n,v,side,vec3(1.077,1.209,1.399),pigment,met,rough);
  energy+=illuminate(n,v,edge,vec3(3.23,2.531,1.61),pigment,met,rough);
  energy+=illuminate(n,v,up,vec3(.564,.49,.413),pigment,met,rough);
  // A broad reflected studio strip, seen chiefly in the raised gilded edges.
  vec3 refl=reflect(-v,n);
  energy+=pigment*met*(.103+.364*pow(max(0.,dot(refl,side)),4.)+.33*pow(max(0.,dot(refl,l)),3.));
  vec3 colour=film(energy*lightLevel);
  frag=vec4(colour,float(part+1)/255.);
  attrib=vec4(.5+.5*nv,float(idx+1)/255.);
}
`
const vPaper=`#version 300 es
precision highp float;
out vec2 coord;
void main(){
  coord=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
  gl_Position=vec4(coord*2.-1.,0.,1.);
}
`
const fPaper=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
in vec2 coord;
uniform sampler2D frame,depth,gNormal;
uniform vec3 span;
uniform int chosen,mode;
uniform float contrast;
out vec4 outColor;
float hash(vec2 p){return fract(52.982*.999*fract(.06711056*p.x+.00583715*p.y));}
vec3 bg(vec2 c){
  float a=length((c-vec2(.50,.58))*vec2(1.22,.9));
  vec3 col=mix(vec3(.039,.098,.128),vec3(.161,.237,.251),clamp(1.-a*1.477,0.,1.));
  col+=vec3(.014,.009,0.)*max(0.,1.-distance(c,vec2(.26,.81))*3.);
  return col+(hash(gl_FragCoord.xy)-.5)*.011;
}
void main(){
  ivec2 pos=ivec2(gl_FragCoord.xy);
  vec4 c=texelFetch(frame,pos,0);
  vec2 texel=1./vec2(textureSize(frame,0));
  vec3 paper=bg(coord);
  int i=int(round(c.a*255.))-1;
  if(i<0){outColor=vec4(paper,1.);return;}
  float d=texelFetch(depth,pos,0).r;
  vec3 n=normalize(texelFetch(gNormal,pos,0).rgb*2.-1.);
  float occ=0.,outline=0.,engrave=0.;
  float sangle=hash(floor(gl_FragCoord.xy))*6.2831;
  float r=min(.069,max(.0061,.0515*span.y));
  float scale=clamp(r/(2.*span.y*texel.y),4.,42.);
  float radius=max(r,scale*(2.*span.y*texel.y));
  for(int j=0;j<16;j++){
    float theta=2.39996*float(j)+sangle;
    float f=(float(j)+1.)/16.;
    vec2 delta=round(vec2(cos(theta),sin(theta))*(1.+f*f*scale))*texel;
    vec2 q=coord+delta;
    float z=texture(depth,q).r;
    vec3 direction=vec3(delta*span.xy*2.,(d-z)*span.z*2.);
    float len=length(direction);
    float res=max(0.,dot(n,direction)/max(.0001,len)-.076);
    occ+=res*(1.-smoothstep(.01*radius,1.33*radius,len));
    if(j<4){
      vec4 other=texture(frame,q);
      if(abs(c.a-other.a)>.002)outline+=.32;
      vec3 m=texture(gNormal,q).rgb*2.-1.;
      engrave=max(engrave,max(smoothstep(.18,.45,1.-dot(m,n)),step(.048,abs(direction.z))));
    }
  }
  c.rgb*=vec3(1.)-min(.471,occ*.078)*vec3(.944,.982,1.077);
  c.rgb*=1.-.064*engrave;
  if(mode==3)c.rgb+=engrave*vec3(.385,.385,.304);
  if(chosen>=0){
    if(i==chosen)c.rgb=mix(c.rgb,vec3(1.,.818,.433),min(.93,.082+outline*.82));
    else c.rgb=mix(c.rgb,paper,.51*contrast);
  }
  outColor=vec4(c.rgb,1.);
}
`


const radians=Math.PI/180
const bound=(v,a,b)=>Math.max(a,Math.min(b,v))
const add=(p,q)=>p.map((v,i)=>v+q[i])
const sub=(p,q)=>p.map((v,i)=>v-q[i])
const norm=p=>Math.sqrt(p.reduce((s,v)=>s+v*v,0))
const scaled=(p,k)=>p.map(v=>v*k)
function rotation(yaw,pitch){
 let a=yaw*radians,b=pitch*radians,u=Math.cos(a),v=Math.sin(a),s=Math.sin(b),c=Math.cos(b)
 // The basis vectors are matrix rows. The GPU receives column-major data.
 return [u,-v*s,v*c,v,u*s,-u*c,0,c,s]
}
function createRenderer(canvas){
 const gl=canvas.getContext('webgl2',{alpha:false,preserveDrawingBuffer:true,antialias:false,depth:false,powerPreference:'high-performance'})
 if(!gl)return null
 const g=gl
 function program(vert,frag){
    const p=g.createProgram()
    function stage(typ,src){
      const s=g.createShader(typ);g.shaderSource(s,src);g.compileShader(s)
      if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s))
      g.attachShader(p,s);g.deleteShader(s)
    }
    stage(g.VERTEX_SHADER,vert);stage(g.FRAGMENT_SHADER,frag)
    g.linkProgram(p)
    if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p))
    const U={}
    for(let i=0;i<g.getProgramParameter(p,g.ACTIVE_UNIFORMS);i++){
      const name=g.getActiveUniform(p,i).name
      U[name.replace(/\[0\]$/,'')]=g.getUniformLocation(p,name)
    }
    return {p,U}
 }
 const depthShader=program(vSh,fSh),colourShader=program(vPol,fPol),paper=program(vPaper,fPaper)
 const short=(w,h)=>Math.min(w,h)
 const vao=g.createVertexArray(),vbo=g.createBuffer(),ibo=g.createBuffer()
 g.bindVertexArray(vao)
 g.bindBuffer(g.ARRAY_BUFFER,vbo);g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,ibo)
 function att(i,n,typ,normal,offset){g.enableVertexAttribArray(i);g.vertexAttribPointer(i,n,typ,normal,16,offset)}
 att(0,3,g.UNSIGNED_SHORT,true,0);att(1,2,g.BYTE,true,6)
 att(2,2,g.UNSIGNED_SHORT,true,8);att(3,4,g.UNSIGNED_BYTE,false,12)
 g.bindVertexArray(null)
 let W=0,H=0,flags='',meta=null,segments=null,palette=null,maps=null,pattern=null,lastTarget=null
 let maxD=g.getParameter(g.MAX_TEXTURE_SIZE)
 const shadeWidth=Math.min(maxD,matchMedia('(max-width:700px)').matches?1536:2560)
 function tex(w,h,depth=false,filter=false){
    const t=g.createTexture()
    g.bindTexture(g.TEXTURE_2D,t)
    g.texStorage2D(g.TEXTURE_2D,1,depth?g.DEPTH_COMPONENT24:g.RGBA8,w,h)
    for(const side of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,side,g.CLAMP_TO_EDGE)
    for(const f of [g.TEXTURE_MAG_FILTER,g.TEXTURE_MIN_FILTER])g.texParameteri(g.TEXTURE_2D,f,filter?g.LINEAR:g.NEAREST)
    if(depth&&filter){g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL)}
    return t
 }
 function framebuffer(depth,colors=[]){
    const fb=g.createFramebuffer()
    g.bindFramebuffer(g.FRAMEBUFFER,fb)
    g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,depth,0)
    colors.forEach((t,i)=>g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0+i,g.TEXTURE_2D,t,0))
    if(colors.length)g.drawBuffers(colors.map((_,i)=>g.COLOR_ATTACHMENT0+i))
    else{g.drawBuffers([g.NONE]);g.readBuffer(g.NONE)}
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Framebuffer')
    g.bindFramebuffer(g.FRAMEBUFFER,null)
    return fb
 }
 const shadow=tex(shadeWidth,shadeWidth,true,true),sf=framebuffer(shadow)
 let colourBuf,normalBuf,depthBuf,mainBuffer
 function resize(w,h){
    if(w===W&&h===H)return
    W=w;H=h
    if(mainBuffer){
      g.deleteFramebuffer(mainBuffer)
      for(let t of [colourBuf,normalBuf,depthBuf])g.deleteTexture(t)
    }
    canvas.width=w;canvas.height=h
    colourBuf=tex(w,h);normalBuf=tex(w,h);depthBuf=tex(w,h,true)
    mainBuffer=framebuffer(depthBuf,[colourBuf,normalBuf])
 }
 function activate(i,t,loc,kind=g.TEXTURE_2D){
    g.activeTexture(g.TEXTURE0+i);g.bindTexture(kind,t)
    if(loc!=null)g.uniform1i(loc,i)
 }
 function setMask(meta,raw){
    if(pattern)g.deleteTexture(pattern)
    let {width:w,height:h,layers:l}=meta
    if(raw.length!==w*h*4*l.length)throw Error('纹样数据不完整')
    const k=g.TEXTURE_2D_ARRAY,t=g.createTexture();pattern=t
    activate(0,t,null,k)
    g.texImage3D(k,0,g.RGBA8,w,h,l.length,0,g.RGBA,g.UNSIGNED_BYTE,raw)
    g.texParameteri(k,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR)
    g.texParameteri(k,g.TEXTURE_MAG_FILTER,g.LINEAR)
    g.texParameteri(k,g.TEXTURE_WRAP_S,g.REPEAT);g.texParameteri(k,g.TEXTURE_WRAP_T,g.REPEAT)
    g.generateMipmap(k)
    const an=g.getExtension('EXT_texture_filter_anisotropic')
    if(an)g.texParameterf(k,an.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(g.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT),8))
 }
 function setModel(data,raw){
    flags='';meta=data
    let [bytes,ix]=readBuffers(data,raw)
    g.bindVertexArray(vao)
    g.bindBuffer(g.ARRAY_BUFFER,vbo);g.bufferData(g.ARRAY_BUFFER,bytes,g.STATIC_DRAW)
    g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,ibo);g.bufferData(g.ELEMENT_ARRAY_BUFFER,ix,g.STATIC_DRAW)
    g.bindVertexArray(null)
    if(data.mats.length>64)throw Error('材质超限')
    palette=new Float32Array(256);maps=new Float32Array(256)
    data.mats.forEach((m,i)=>{
      palette.set(m.slice(1,5),i*4)
      maps.set([...m.slice(5,8),0],i*4)
    })
    return data
 }
 function draw(scene,w,h){
    if(!meta||!pattern||!w||!h||g.isContextLost())return false
    w=Math.round(w);h=Math.round(h)
    const shrink=Math.min(1,maxD/Math.max(w,h),Math.sqrt(6940000/(w*h)))
    resize(Math.max(2,Math.floor(w*shrink)),Math.max(2,Math.floor(h*shrink)))
    const {az,el,at,height,light,mask,delta,selected,finish,strength}=scene
    const view=rotation(az,el),basis=rotation(az+light,bound(el*.59+34,-72,82))
    const span=[height*W/H*.5,height*.5,-7.2],shadeOrigin=at
    const span0=Math.max(.478,Math.min(4.85,height*.954))
    const shadeSpan=[Math.max(span0,Math.min(5,span[0]*1.22+.42)),Math.min(5,span0+.4),-7.2]
    const segments=meta.parts.filter(p=>mask&(1<<p.id))
    g.enable(g.DEPTH_TEST);g.depthFunc(g.LESS);g.clearDepth(1)
    function render(prog,centre,orient,vol,fb,w,h,isColour){
      const {p,U}=prog
      g.bindFramebuffer(g.FRAMEBUFFER,fb)
      g.viewport(0,0,w,h)
      g.clearColor(0,0,0,0);g.clear(g.DEPTH_BUFFER_BIT|(isColour?g.COLOR_BUFFER_BIT:0))
      g.useProgram(p);g.bindVertexArray(vao)
      g.uniform3fv(U.lower,meta.lo);g.uniform3fv(U.extent,sub(meta.hi,meta.lo))
      g.uniform3fv(U.centre,centre);g.uniformMatrix3fv(U.basis,false,orient)
      g.uniform3fv(U.halfbox,vol)
      g.uniform3fv(U.diff,delta)
      if(isColour){
        g.uniform3fv(U.lightCentre,shadeOrigin);g.uniform3fv(U.lightSpan,shadeSpan)
        g.uniformMatrix3fv(U.lightBasis,false,basis)
        g.uniform1i(U.mode,finish);g.uniform1f(U.lightLevel,strength)
        g.uniform4fv(U.albedo,palette);g.uniform4fv(U.material,maps)
        g.uniform4fv(U.uvRange,[...meta.uv0,...sub(meta.uv1,meta.uv0)])
        activate(0,shadow,U.shadowMap)
        activate(1,pattern,U.weave,g.TEXTURE_2D_ARRAY)
      }
      for(let part of segments)g.drawElements(g.TRIANGLES,part.count,g.UNSIGNED_INT,part.start*4)
    }
    const key=[mask,...shadeOrigin,...basis,...shadeSpan,...delta].join('|')
    if(flags!==key){
      g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.15,1.12)
      render(depthShader,shadeOrigin,basis,shadeSpan,sf,shadeWidth,shadeWidth,false)
      g.disable(g.POLYGON_OFFSET_FILL);flags=key
    }
    render(colourShader,at,view,span,mainBuffer,W,H,true)
    g.bindFramebuffer(g.FRAMEBUFFER,null);g.bindVertexArray(null);g.disable(g.DEPTH_TEST)
    g.viewport(0,0,W,H);g.useProgram(paper.p)
    const u=paper.U
    activate(0,colourBuf,u.frame);activate(1,depthBuf,u.depth);activate(2,normalBuf,u.gNormal)
    g.uniform1i(u.chosen,selected);g.uniform1i(u.mode,finish);g.uniform1f(u.contrast,1)
    g.uniform3fv(u.span,[span[0],span[1],-span[2]])
    g.drawArrays(g.TRIANGLES,0,3)
    lastTarget=scene
    return true
 }
 function pick(x,y){
    if(!mainBuffer)return null
    const pix=new Uint8Array(4)
    g.bindFramebuffer(g.READ_FRAMEBUFFER,mainBuffer)
    const px=bound(Math.floor(x*W),0,W-1),py=bound(Math.floor((1.-y)*H),0,H-1)
    g.readBuffer(g.COLOR_ATTACHMENT0);g.readPixels(px,py,1,1,g.RGBA,g.UNSIGNED_BYTE,pix)
    const i=pix[3]-1
    g.readBuffer(g.COLOR_ATTACHMENT1);g.readPixels(px,py,1,1,g.RGBA,g.UNSIGNED_BYTE,pix)
    const m=pix[3]-1
    g.readBuffer(g.COLOR_ATTACHMENT0);g.bindFramebuffer(g.READ_FRAMEBUFFER,null)
    return i<0?null:{part:i,material:m,name:meta.parts[i].group,colour:meta.mats[m]?.[0]||''}
 }
 return {gl:g,draw,pick,setMask,setModel,get ready(){return !!meta&&!!pattern},get face(){return meta},get size(){return [W,H]}}
}

