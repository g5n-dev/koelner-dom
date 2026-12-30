// The position buffer and object matrices are float32 throughout.
// The small fourth row of each matrix texture entry carries only UI state.
const add=(a,b)=>a.map((x,i)=>x+b[i])
const sub=(a,b)=>a.map((x,i)=>x-b[i])
const mul=(a,n)=>a.map(x=>x*n)
const norm=a=>Math.hypot(...a)
const unit=a=>mul(a,1/(norm(a)||1))
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0)
const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u]
const limit=(x,a,b)=>Math.max(a,Math.min(b,x))
function axes(eye){
  const z=unit(eye),x=unit(cross([0,0,1],z)),y=unit(cross(z,x))
  return {x,y,z}
}
function ortho(center,eye,span,ratio,near,far){
  const {x,y,z}=axes(eye)
  const h=2/span,v=h*ratio,d=-2/(far-near)
  return new Float32Array([x[0]*h,y[0]*v,z[0]*d,0,x[1]*h,y[1]*v,z[1]*d,0,x[2]*h,y[2]*v,z[2]*d,0,
     -dot(x,center)*h,-dot(y,center)*v,(-dot(z,center)-norm(eye)+(far+near)/2)*d,1])
}

async function inflate(data,bytes) {
  if(data.byteLength===bytes)return data
  if(typeof DecompressionStream==='undefined')throw Error('gzip')
  const stream=new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))
  const raw=await new Response(stream).arrayBuffer()
  if(raw.byteLength!==bytes)throw Error('Invalid geometry')
  return raw
}

async function readGeometry(db){
  let data
  const b=document.getElementById('binary')
  if(b){
    const text=b.textContent.trim(),arr=new Uint8Array(text.length/4*3-(text.endsWith('==')?2:text.endsWith('=')?1:0))
    for(let i=0,p=0;i<text.length;i+=65536){
      const s=atob(text.slice(i,i+65536))
      for(let j=0;j<s.length;j++)arr[p++]=s.charCodeAt(j)
    }
    data=arr.buffer
  }else{
    const r=await fetch('scene.bin')
    if(!r.ok)throw Error('Failed to read 3D data')
    data=await r.arrayBuffer()
  }
  const raw=await inflate(data,db.bytes)
  const stop=db.vertices*db.vertexStride,end=stop+4*db.indices
  const source=new Uint8Array(raw,end)
  if(source.length!==db.frames*db.parts.length*48)throw Error('Invalid animation size')
  const poses=new Float32Array(source.length/4),dst=new Uint8Array(poses.buffer)
  const pitch=source.length/db.frames
  for(let j=0;j<pitch;j++){
    let k=j*db.frames
    for(let f=j;f<source.length;f+=pitch)dst[f]=source[k++]
  }
  return {positions:new Uint8Array(raw,0,stop),faces:new Uint32Array(raw,stop,db.indices),poses}
}

const VERT=`#version 300 es
precision highp float;
precision highp sampler2D;
layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNormal;
layout(location=2) in vec2 aCodes;
layout(location=3) in vec2 aUV;
uniform mat4 uView;
uniform mat4 uShadow;
uniform sampler2D uPose;
uniform sampler2D uPigment;
out vec3 vNormal;
out vec3 vWorld;
out vec3 vPos;
out vec2 vUV;
out vec3 vShadow;
flat out vec4 vBase;
flat out vec4 vFlags;
flat out vec2 vCodes;
void main(){
  int id=int(aCodes.y),paint=int(aCodes.x);
  vec4 r0=texelFetch(uPose,ivec2(0,id),0);
  vec4 r1=texelFetch(uPose,ivec2(1,id),0);
  vec4 r2=texelFetch(uPose,ivec2(2,id),0);
  vec4 tag=texelFetch(uPose,ivec2(3,id),0);
  vec4 point=vec4(aPos,1.);
  vec3 p=vec3(dot(r0,point),dot(r1,point),dot(r2,point));
  if(tag.x<.5){gl_Position=vec4(5.,5.,5.,1.);return;}
  gl_Position=uView*vec4(p,1.);
  #ifndef DEPTH_ONLY
    mat3 m=transpose(mat3(r0.xyz,r1.xyz,r2.xyz));
    vec3 scales=vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]));
    vNormal=normalize(m*(aNormal/max(scales,vec3(1e-10))));
    vWorld=p;
    vPos=aPos;
    vUV=aUV;
    vShadow=(uShadow*vec4(p,1.)).xyz*.5+.5;
    vBase=texelFetch(uPigment,ivec2(paint,0),0);
    vFlags=vec4(texelFetch(uPigment,ivec2(paint,1),0).xy,tag.yz);
    vCodes=aCodes;
  #endif
}`

const SHADE=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 vNormal;
in vec3 vWorld;
in vec3 vPos;
in vec2 vUV;
in vec3 vShadow;
flat in vec4 vBase;
flat in vec4 vFlags;
flat in vec2 vCodes;
uniform sampler2DShadow uDepth;
uniform vec3 uEye;
uniform vec3 uSun;
uniform float uTexel;
uniform bool uPick;
uniform bool uDetail;
uniform int uStyle;
out vec4 outColor;
float hash(vec3 v){
  vec3 p=fract(v*.1031);
  p+=dot(p,p.zyx+33.33);
  return fract((p.x+p.z)*p.y);
}
float noise(vec3 p){
  vec3 q=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  vec3 u=vec3(1.,0.,0.),v=u.yxz,w=u.yzx;
  return mix(mix(mix(hash(q),hash(q+u),f.x),mix(hash(q+v),hash(q+u+v),f.x),f.y),
             mix(mix(hash(q+w),hash(q+u+w),f.x),mix(hash(q+v+w),hash(q+1.),f.x),f.y),f.z);
}
float occlusion(float d){
  if(!uDetail)return 1.;
  float bias=.00023+.00060*(1.-abs(d));
  vec3 st=vShadow-vec3(0.,0.,bias);
  if(min(st.x,st.y)<.002||max(st.x,st.y)>.998)return 1.;
  vec2 h=vec2(.71,-.71)*uTexel;
  return (texture(uDepth,st+vec3(h.xy,0.))+texture(uDepth,st+vec3(h.yx,0.))
        +texture(uDepth,st+vec3(h.xx,0.))+texture(uDepth,st+vec3(h.yy,0.)))*.25;
}
void main(){
  if(uPick){
    outColor=vec4(vCodes.y/255.,(vCodes.x+1.)/255.,1.,1.);return;
  }
  vec3 n=normalize(vNormal);
  if(dot(n,uEye)<0.)n=-n;
  float ndl=dot(n,uSun);
  float sun=occlusion(ndl);
  vec3 base=vBase.xyz;
  float rough=vBase.w, metal=vFlags.x;
  int family=int(vFlags.y);
  if(uStyle==1){
    base=vec3(.672,.597,.477);metal=.0;rough=.86;
  }else if(uStyle==2){
    float tag=vFlags.w;
    base=tag>9.5?vec3(.185,.293,.340):tag>8.5?vec3(.82,.21,.064):tag>7.5?vec3(.92,.71,.42):tag>6.5?vec3(.99,.63,.14):
         tag>5.5?vec3(.065,.49,.43):vec3(.098,.161,.193);
    metal=.0;rough=.8;
  }else if(uDetail&&family!=0){
    if(family==1){
      vec2 p=vUV*vec2(2.3,55.);
      float g=noise(vec3(p,1.7));
      float band=sin((p.y+.46*sin(p.x*1.8)+g*.93)*4.3);
      base*=.95+.19*(g-.42)+.064*band*(1.-smoothstep(.17,1.3,fwidth(p.y)));
    }else{
      float scale=family==3?12.:family==4?66.:family==5?85.:28.;
      vec3 p=vPos*scale;
      float strength=family==3?.30:family==2?.22:.105;
      base*=1.+strength*(noise(p)-.5)*(1.-smoothstep(.3,1.4,length(fwidth(p))));
    }
  }
  vec3 bounce=mix(vec3(.30,.241,.211),vec3(.59,.651,.722),n.z*.5+.5);
  vec3 rim=normalize(vec3(.43,.78,.63));
  float side=max(dot(n,rim),.0);
  vec3 light=bounce+max(ndl,.0)*(.20+sun*.97)*vec3(1.02,.899,.735)
                +side*vec3(.28,.33,.43);
  vec3 spec=mix(vec3(.044),base,metal);
  float gloss=mix(134.,8.,rough*rough);
  float d=max(dot(n,normalize(uSun+uEye)),.0);
  float back=max(dot(n,normalize(rim+uEye)),.0);
  float fres=pow(1.-clamp(dot(n,uEye),.0,1.),4.);
  vec3 lin=base*light*(1.-.45*metal)+spec*(pow(d,gloss)*sun+.65*pow(back,gloss))*(.32+metal*1.3)
        +vec3(.108,.146,.183)*fres*(.55+metal);
  if(vFlags.z>0.)lin=mix(lin,vec3(1.,.54,.075)*(.35+light*.72),.45+.51*fres);
  if(vFlags.z<0.)lin*=.47;
  vec3 color=pow(lin/(1.+.267*lin),vec3(1./2.2));
  outColor=vec4(color,1.);
}`
const FAST=`#version 300 es
precision highp float;
in vec3 vNormal;
flat in vec4 vBase;
flat in vec4 vFlags;
uniform vec3 uEye;
uniform vec3 uSun;
uniform int uStyle;
out vec4 outColor;
void main(){
  vec3 n=normalize(vNormal);
  if(dot(n,uEye)<0.)n=-n;
  vec3 base=vBase.xyz;
  if(uStyle==1)base=vec3(.672,.597,.477);
  if(uStyle==2){
    float tag=vFlags.w;
    base=tag>9.5?vec3(.185,.293,.340):tag>8.5?vec3(.82,.21,.064):tag>7.5?vec3(.92,.71,.42):
         tag>6.5?vec3(.99,.63,.14):tag>5.5?vec3(.065,.49,.43):vec3(.098,.161,.193);
  }
  vec3 lin=base*(.47+.23*n.z+max(dot(uSun,n),0.)*vec3(.85,.77,.68));
  if(vFlags.z>0.)lin=mix(lin,vec3(1.,.54,.075),.45);
  if(vFlags.z<0.)lin*=.47;
  outColor=vec4(sqrt(lin/(1.+.267*lin)),1.);
}`
const SCREEN=`#version 300 es
precision highp float;
out vec2 uv;
void main(){
  uv=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
  gl_Position=vec4(uv*2.-1.,0.,1.);
}`
// Depth differences in an orthographic camera have a constant world scale.
const FINISH=`#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 uv;
out vec4 outColor;
uniform sampler2D uRGB;
uniform sampler2D uZ;
uniform vec2 uSize;
uniform float uRange;
uniform float uPitch;
uniform bool uDetail;
uniform bool uPaper;
void main(){
  vec4 c=texture(uRGB,uv);
  float z=texture(uZ,uv).r;
  vec2 a=uv-vec2(.45,.54);
  float rad=smoothstep(.0,.63,dot(a,a));
  vec3 bg=mix(vec3(.106,.203,.246),vec3(.035,.095,.135),rad);
  if(uPaper)bg=mix(vec3(.914,.903,.868),vec3(.788,.788,.747),rad);
  float ao=0.;
  if(z<.99999&&uDetail){
    vec2 p=vec2(.866,.5);
    float limit=clamp(.24/uPitch,6.,26.);
    for(int i=0;i<16;i++){
      float r=1.35+limit*pow((float(i)+.5)/16.,1.72);
      float delta=(z-texture(uZ,uv+(p*r)/uSize).r)*uRange;
      float w=delta/(r*uPitch);
      ao+=smoothstep(.29,2.4,w)*(1.-smoothstep(.17,.65,delta));
      p=mat2(-.73737,.67549,-.67549,-.73737)*p;
    }
  }
  vec3 col=c.rgb*(1.-min(.39,ao*.040));
  outColor=vec4(bg*(1.-c.a)+col,1.);
}`

function craneRenderer(gl,db,model){
  function compile(kind,source){
    const s=gl.createShader(kind)
    gl.shaderSource(s,source);gl.compileShader(s)
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
    return s
  }
  function program(vsrc,fsrc){
    const p=gl.createProgram(),v=compile(gl.VERTEX_SHADER,vsrc),f=compile(gl.FRAGMENT_SHADER,fsrc)
    gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p)
    gl.deleteShader(v);gl.deleteShader(f)
    if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p))
    const u={}
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){
      const id=gl.getActiveUniform(p,i).name;u[id]=gl.getUniformLocation(p,id)
    }
    return {p,u}
  }
  const beauty=program(VERT,SHADE),quick=program(VERT,FAST)
  const depth=program(VERT.replace('300 es','300 es\n#define DEPTH_ONLY'),'#version 300 es\nprecision highp float;\nvoid main(){}')
  const post=program(SCREEN,FINISH)
  const vao=gl.createVertexArray()
  gl.bindVertexArray(vao)
  function buffer(target,data){
    const b=gl.createBuffer()
    gl.bindBuffer(target,b);gl.bufferData(target,data,gl.STATIC_DRAW)
  }
  buffer(gl.ARRAY_BUFFER,model.positions)
  for(const [i,n,t,normal,offset]of [[0,3,gl.FLOAT,false,0],[1,3,gl.SHORT,true,12],[2,2,gl.UNSIGNED_BYTE,false,18],[3,2,gl.HALF_FLOAT,false,20]]){
    gl.vertexAttribPointer(i,n,t,normal,db.vertexStride,offset)
    gl.enableVertexAttribArray(i)
  }
  buffer(gl.ELEMENT_ARRAY_BUFFER,model.faces)
  gl.bindVertexArray(null)
  const bind=(unit,tex)=>{gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,tex)}
  function tex(unit,w,h,internal,form,type,data=null,f=gl.NEAREST){
    const t=gl.createTexture()
    bind(unit,t)
    for(const [k,v]of [[gl.TEXTURE_MIN_FILTER,f],[gl.TEXTURE_MAG_FILTER,f],
      [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v)
    gl.texImage2D(gl.TEXTURE_2D,0,internal,w,h,0,form,type,data)
    return t
  }
  const count=db.parts.length+1
  const keys=new Float32Array(count*16)
  const bones=tex(0,4,count,gl.RGBA32F,gl.RGBA,gl.FLOAT,keys)
  const n=db.palette.length,pal=new Float32Array(8*n)
  db.palette.forEach(([,color,r,m,f],j)=>{
    const rgb=color.match(/../g).map(v=>Math.pow(parseInt(v,16)/255,2.2))
    pal.set([...rgb,r],4*j);pal.set([m,f,0,1],4*(j+n))
  })
  const colors=tex(1,n,2,gl.RGBA32F,gl.RGBA,gl.FLOAT,pal)
  const fb=q=>gl.bindFramebuffer(gl.FRAMEBUFFER,q)
  function valid(){
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Framebuffer')
  }
  const att=(type,img)=>gl.framebufferTexture2D(gl.FRAMEBUFFER,type,gl.TEXTURE_2D,img,0)
  const sun=unit([-.62,-.77,1.22])
  const shadowMatrix=ortho([3.76,-.15,8.56],mul(sun,32),33.4,1.,1.,58.)
  const shadowSize=Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),2048)
  const shadowBuffer=gl.createFramebuffer()
  fb(shadowBuffer)
  const shadow=tex(2,shadowSize,shadowSize,gl.DEPTH_COMPONENT24,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null,gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL)
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)
  att(gl.DEPTH_ATTACHMENT,shadow);valid();fb(null)
  const colorFbo=gl.createFramebuffer(),msFbo=gl.createFramebuffer()
  const debug=gl.getExtension('WEBGL_debug_renderer_info')
  const soft=!!(debug&&/SwiftShader|llvmpipe|Software/i.test(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL)))
  const supports=fmt=>gl.getInternalformatParameter(gl.RENDERBUFFER,fmt,gl.SAMPLES).includes(4)
  const samples=supports(gl.RGBA8)&&supports(gl.DEPTH_COMPONENT24)?4:0
  let w=0,h=0,output,zbuffer,rgbSamples,zSamples,ms=false
  let cached='',lit='',dirty=true,viewMatrix,lastSpan=0,lastCenter,lastEye,lastRange=0
  function resize(W,H,useAA){
    if(W===w&&H===h&&useAA===ms)return
    w=gl.canvas.width=W;h=gl.canvas.height=H;ms=useAA
    fb(colorFbo)
    if(output){gl.deleteTexture(output);gl.deleteTexture(zbuffer)}
    output=tex(3,w,h,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE)
    zbuffer=tex(4,w,h,gl.DEPTH_COMPONENT24,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT)
    att(gl.COLOR_ATTACHMENT0,output);att(gl.DEPTH_ATTACHMENT,zbuffer);valid()
    if(ms){
      fb(msFbo)
      if(rgbSamples){gl.deleteRenderbuffer(rgbSamples);gl.deleteRenderbuffer(zSamples)}
      const store=(form,attachment)=>{
        const rb=gl.createRenderbuffer()
        gl.bindRenderbuffer(gl.RENDERBUFFER,rb)
        gl.renderbufferStorageMultisample(gl.RENDERBUFFER,samples,form,w,h)
        gl.framebufferRenderbuffer(gl.FRAMEBUFFER,attachment,gl.RENDERBUFFER,rb)
        return rb
      }
      rgbSamples=store(gl.RGBA8,gl.COLOR_ATTACHMENT0);zSamples=store(gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT)
      valid()
    }
    fb(null)
  }
  const visible=(p,s)=>!(s.cut&&p.omit)&&!s.hide.has(p.group)&&(!s.solo||s.solo===p.group)
  function sync(s){
    const id=[s.frame,s.cut,s.solo,...Array.from(s.hide)].join('|')
    const token=id+'#'+s.selected
    if(token===cached)return id
    let pos=(s.frame-1)*db.parts.length*12
    for(const p of db.parts){
      const base=p.id*16
      for(let i=0;i<12;i++)keys[base+i]=model.poses[pos++]
      keys[base+12]=visible(p,s)?1:0
      keys[base+13]=p.id===s.selected?1:s.selected?-1:0
      keys[base+14]=p.group
    }
    bind(0,bones)
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,4,count,gl.RGBA,gl.FLOAT,keys)
    cached=token
    return id
  }
  // Conservative orthographic box test. The half axes transform with the model.
  const boxes=db.parts.map(p=>{const [lo,hi]=p.bounds;return [...mul(add(hi,lo),.5),...mul(sub(hi,lo),.5)]})
  function onscreen(id,v){
    const o=16*id,b=boxes[id-1]
    if(!keys[o+12])return false
    for(let c=0;c<3;c++){
      const i=v[c],j=v[c+4],k=v[c+8]
      const x=i*keys[o]+j*keys[o+4]+k*keys[o+8],y=i*keys[o+1]+j*keys[o+5]+k*keys[o+9],z=i*keys[o+2]+j*keys[o+6]+k*keys[o+10]
      const q=i*keys[o+3]+j*keys[o+7]+k*keys[o+11]+v[c+12]
      if(Math.abs(x*b[0]+y*b[1]+z*b[2]+q)>1.001+Math.abs(x*b[3])+Math.abs(y*b[4])+Math.abs(z*b[5]))return false
    }
    return true
  }
  function drawGeometry(pr,v,coarse=false){
    gl.bindVertexArray(vao)
    gl.uniformMatrix4fv(pr.u.uView,false,v)
    gl.uniform1i(pr.u.uPose,0)
    let start=-1,n=0
    function submit(){if(n)gl.drawElements(gl.TRIANGLES,n,gl.UNSIGNED_INT,4*start)}
    for(const p of db.parts){
      if(!onscreen(p.id,v))continue
      const offset=coarse?p.nav:p.start
      if(start+n!==offset){submit();start=offset;n=0}
      n+=coarse?p.navSize:p.count
    }
    submit()
  }
  function render(s,moving=false){
    if(gl.isContextLost())return
    const fast=moving&&(soft||matchMedia('(pointer:coarse)').matches)
    const cw=Math.max(2,gl.canvas.clientWidth),ch=Math.max(2,gl.canvas.clientHeight)
    const maxPixels=fast?(soft?261000:1070000):soft?1024000:3900000
    const ratio=Math.min(fast?1:2.25,devicePixelRatio||1,Math.sqrt(maxPixels/cw/ch))
    resize(Math.max(2,Math.floor(cw*ratio)),Math.max(2,Math.floor(ch*ratio)),!!samples&&!fast&&!soft)
    const key=sync(s)
    gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);gl.disable(gl.DITHER)
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);gl.depthMask(true)
    if(!fast&&key!==lit){
      fb(shadowBuffer);gl.viewport(0,0,shadowSize,shadowSize)
      gl.clear(gl.DEPTH_BUFFER_BIT)
      gl.useProgram(depth.p)
      gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.34,1.25)
      drawGeometry(depth,shadowMatrix)
      gl.disable(gl.POLYGON_OFFSET_FILL);lit=key
    }
    const eye=mul([Math.sin(s.yaw)*Math.cos(s.tilt),-Math.cos(s.yaw)*Math.cos(s.tilt),Math.sin(s.tilt)],s.distance)
    // Scale is horizontal at 16:10. Keep the entire original vista when narrow.
    const span=s.width*Math.max(1,w/h/1.6)
    const near=.027,far=s.distance+70
    viewMatrix=ortho(s.center,eye,span,w/h,near,far)
    lastSpan=span;lastEye=eye;lastCenter=s.center.slice();lastRange=far-near
    fb(ms?msFbo:colorFbo);gl.viewport(0,0,w,h)
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
    const scene=fast?quick:beauty,u=scene.u
    gl.useProgram(scene.p)
    gl.uniform1i(u.uStyle,s.mode);gl.uniform1i(u.uPigment,1)
    gl.uniform3fv(u.uSun,sun);gl.uniform3fv(u.uEye,unit(eye))
    if(!fast){
      gl.uniform1i(u.uPick,0);gl.uniform1i(u.uDetail,1);gl.uniform1i(u.uDepth,2)
      gl.uniformMatrix4fv(u.uShadow,false,shadowMatrix)
      gl.uniform1f(u.uTexel,1/shadowSize)
    }
    drawGeometry(scene,viewMatrix,fast)
    gl.bindVertexArray(null)
    if(ms){
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER,msFbo)
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,colorFbo)
      gl.blitFramebuffer(0,0,w,h,0,0,w,h,gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT,gl.NEAREST)
    }
    fb(null);gl.disable(gl.DEPTH_TEST)
    gl.useProgram(post.p)
    gl.uniform1i(post.u.uRGB,3);gl.uniform1i(post.u.uZ,4)
    gl.uniform2f(post.u.uSize,w,h);gl.uniform1f(post.u.uPitch,span/w)
    gl.uniform1f(post.u.uRange,lastRange)
    gl.uniform1i(post.u.uDetail,fast?0:1);gl.uniform1i(post.u.uPaper,s.mode===1?1:0)
    gl.drawArrays(gl.TRIANGLES,0,3)
    if(dirty){
      dirty=false
      const err=gl.getError()
      if(err!==gl.NO_ERROR)throw Error('WebGL '+err)
    }
  }
  function pick(clientX,clientY){
    if(!viewMatrix||gl.isContextLost())return null
    const r=gl.canvas.getBoundingClientRect()
    const x=limit(Math.floor(w*(clientX-r.left)/r.width),0,w-1),y=limit(h-1-Math.floor(h*(clientY-r.top)/r.height),0,h-1)
    const dx=limit(x-3,0,w-1),dy=limit(y-3,0,h-1),nx=Math.min(7,w-dx),ny=Math.min(7,h-dy)
    fb(colorFbo);gl.viewport(0,0,w,h)
    gl.enable(gl.SCISSOR_TEST);gl.scissor(dx,dy,nx,ny)
    gl.enable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT)
    gl.useProgram(beauty.p);gl.uniform1i(beauty.u.uPick,1)
    gl.uniform1i(beauty.u.uPigment,1);gl.uniform1i(beauty.u.uDepth,2)
    drawGeometry(beauty,viewMatrix)
    const hits=new Uint8Array(4*nx*ny)
    gl.readPixels(dx,dy,nx,ny,gl.RGBA,gl.UNSIGNED_BYTE,hits)
    fb(null);gl.bindVertexArray(null);gl.disable(gl.SCISSOR_TEST);gl.disable(gl.DEPTH_TEST)
    let best=1e3,hit=null
    for(let i=0;i<nx*ny;i++){
      if(!hits[i*4])continue
      const dist=(dx+i%nx-x)**2+(dy+Math.floor(i/nx)-y)**2
      if(dist<best){hit={id:hits[i*4],material:hits[i*4+1]-1};best=dist}
    }
    return hit
  }
  function focus(frame,id){
    const item=db.parts[id-1],i=((frame-1)*db.parts.length+id-1)*12
    const [lo,hi]=item.bounds
    const mid=mul(add(lo,hi),.5),points=model.poses
    const center=[0,4,8].map(q=>points[i+q+3]+dot(mid,points.subarray(i+q,i+q+3)))
    const scale=[0,1,2].map(q=>Math.hypot(points[i+q],points[i+q+4],points[i+q+8]))
    const size=norm(sub(hi,lo).map((t,j)=>t*scale[j]))
    return {center,width:limit(size*1.70,.46,46)}
  }
  function screenShift(dx,dy){
    const {x,y}=axes(lastEye),unit=lastSpan/gl.canvas.getBoundingClientRect().width
    return add(mul(x,-dx*unit),mul(y,dy*unit))
  }
  return {render,pick,focus,screenShift,visible,soft}
}
