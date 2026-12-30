// 360° screen projection. World x east, y north, z up. Bearing is clockwise.
'use strict'
const D=Math.PI/180, deg=1/D, clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), norm=x=>(x%360+360)%360, adiff=(u,v)=>norm(u-v+180)-180
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
function unit(a){let q=Math.hypot(...a)||1;return a.map(v=>v/q)}
function direction(b,e){return [Math.sin(b*D)*Math.cos(e*D),Math.cos(b*D)*Math.cos(e*D),Math.sin(e*D)]}
function angles(v){return [norm(Math.atan2(v[0],v[1])*deg),Math.atan2(v[2],Math.hypot(v[0],v[1]))*deg]}
function axes(pose,w,h){
  const [a,b,c]=pose, ar=w/h, ty=Math.min(1.97,1.93/ar,Math.tan(c*.5*D)*clamp(Math.sqrt(1/ar),1,1.44))
  return {f:direction(a,b),r:[Math.cos(a*D),-Math.sin(a*D),0],u:direction(a,b+90),tx:ty*ar,ty}
}
function ray(ax,x,y){
  let sx=(x*2-1)*ax.tx,sy=(1-y*2)*ax.ty
  return unit(ax.f.map((v,k)=>v+ax.r[k]*sx+ax.u[k]*sy))
}
function screen(ax,v){
  let z=dot(v,ax.f)
  return z>.00001?[.5+dot(v,ax.r)/(2*z*ax.tx),.5-dot(v,ax.u)/(2*z*ax.ty)]:null
}
function cubeUV(x,y,z,n){
  let i=0,u=0,v=0,m=Math.max(Math.abs(x),Math.abs(y),Math.abs(z))
  if(m===Math.abs(x)){i=x>0?0:1;u=(x>0?-y:y);v=-z}
  else if(m===Math.abs(y)){i=y>0?2:3;u=y>0?x:-x;v=-z}
  else{i=z>0?4:5;u=-y;v=z>0?x:-x}
  return (i*n+clamp((n*.5*(v/m+1))|0,0,n-1))*n+clamp((n*.5*(u/m+1))|0,0,n-1)
}
function flatVec(idx,n){
  const p=(idx/(n*n))|0,u=(idx%n+.5)*2/n-1,v=(((idx/n)|0)%n+.5)*2/n-1
  switch(p){case 0:return [1,-u,-v];case 1:return [-1,u,-v];case 2:return [u,1,-v];case 3:return [-u,-1,-v];case 4:return [v,-u,1];case 5:return [-v,-u,-1]}
}
class VisibleMap{
  constructor(n,raw){
    this.n=n
    const count=6*n*n
    if(raw.byteLength!==4*count)throw Error('全景索引与视图尺寸不一致')
    for(let s=0;s<raw.length;s+=n){
      let a=raw[s]
      for(let j=1;j<n;j++){a=(a+raw[s+j])&255;raw[s+j]=a}
    }
    const ids=this.ids=new Uint16Array(count),depth=this.depth=new Uint16Array(count),mats=this.mat=new Uint8Array(count)
    const maxID=2048
    const area=new Uint32Array(maxID),num=new Uint32Array(maxID)
    for(let k=0;k<count;k++){
      let x=raw[k+count]
      let p=raw[k]+((x&7)<<8)
      ids[k]=p;depth[k]=((x>>3)<<8)+raw[k+3*count];mats[k]=raw[k+2*count]
      area[p]++;num[p]=k
    }
    this.area=area
    // Choose the centre of a broad, visible patch, never an empty bounding-box centre.
    const radius=new Uint8Array(maxID)
    for(let f=0;f<6;f++)for(let j=5;j<n-5;j+=7)for(let i=5;i<n-5;i+=7){
      let k=(f*n+j)*n+i,p=ids[k]
      if(!p||radius[p]>72)continue
      let a=1
      for(let l=2;l<105 && l<Math.min(i,j,n-i,n-j);l+=Math.max(2,l>>1)){
        if(ids[k-l]!==p||ids[k+l]!==p||ids[k-l*n]!==p||ids[k+l*n]!==p)break
        a=l
      }
      if(a>radius[p]){radius[p]=a;num[p]=k}
    }
    this.centres=num
    this.list=Array.from(area.keys()).filter(p=>p&&area[p]>8).sort((a,b)=>area[b]-area[a])
  }
  get(v,loc){
    let i=cubeUV(v[0],v[1],v[2],this.n)
    return this.getIndex(i,loc)
  }
  getIndex(i,loc){
    const id=this.ids[i]
    if(!id)return null
    const axis=2**(this.depth[i]/512-7),vec=flatVec(i,this.n),u=unit(vec)
    let pt=vec.map((x,k)=>loc[k]+axis*x)
    return {i,id,mat:this.mat[i],vec:u,pt,dist:axis*Math.hypot(...vec)}
  }
}
const requestCache=new Map()
window.KD360=(key,size,data)=>{
  const q=requestCache.get(key)
  if(q)q.done({key,size,data})
}
function dataload(key){
  if(requestCache.has(key))return requestCache.get(key).promise
  if(DATA.online){
    const geometry=key.endsWith('_g'),id=geometry?key.slice(0,-2):key
    const meta=DATA.photos[id]
    if(!meta)return Promise.reject(Error('未知站位'))
    const url=DATA.base+'/'+encodeURIComponent(id)+(geometry?'.bin':'.jpg')
    const promise=fetch(url).then(async r=>{
      if(!r.ok)throw Error('读取 '+id+' 失败')
      return {key,size:geometry?meta.side:meta.w,data:new Uint8Array(await r.arrayBuffer())}
    }).finally(()=>requestCache.delete(key))
    requestCache.set(key,{promise});return promise
  }
  let q={};let el=document.createElement('script')
  q.promise=new Promise((resolve,reject)=>{
    q.done=resolve
    el.onerror=()=>reject(Error('未能打开“全景数据”文件夹里的 '+key+'.js'))
    el.onload=()=>reject(Error('这份全景数据无法识别'))
    el.async=true;el.src=DATA.base+'/'+encodeURIComponent(key)+'.js'
  }).finally(()=>{requestCache.delete(key);el.remove()})
  requestCache.set(key,q);document.head.appendChild(el);return q.promise
}
function binary(s){
  if(s instanceof Uint8Array)return s
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s)
  const x=atob(s), a=new Uint8Array(x.length);for(let i=0;i<x.length;i++)a[i]=x.charCodeAt(i)
  return a
}
async function getMap(id){
  if(!DATA.photos[id].geo||typeof DecompressionStream==='undefined')return null
  const m=await dataload(id+'_g')
  const stream=new Blob([binary(m.data)]).stream().pipeThrough(new DecompressionStream('deflate'))
  const z=await new Response(stream).arrayBuffer()
  return new VisibleMap(m.size,new Uint8Array(z))
}
const vsPano=`#version 300 es
precision highp float;
out vec2 xy;
void main(){
    vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
    xy=vec2(p.x,1.-p.y);gl_Position=vec4(p*2.-1.,0.,1.);
}`
const fsPano=`#version 300 es
precision highp float;
precision highp int;
precision highp usampler2DArray;
in vec2 xy;
uniform vec3 f,r,u;
uniform sampler2D tex0;
uniform sampler2D tex1;
uniform usampler2DArray ids;
uniform float lineX,fadeMix;
uniform int side,objID;
out vec4 co;
const float pi=3.141592653589793;
ivec3 cubeTex(vec3 p){
    vec3 q=abs(p);int i=0;vec2 t;
    if(q.x>=q.y&&q.x>=q.z){
        i=p.x>0.?0:1;t=vec2(p.x>0.?-p.y:p.y,-p.z)/q.x;
    }else if(q.y>=q.z){
        i=p.y>0.?2:3;t=vec2(p.y>0.?p.x:-p.x,-p.z)/q.y;
    }else{
        i=p.z>0.?4:5;t=vec2(-p.y,p.z>0.?p.x:-p.x)/q.z;
    }
    int n=textureSize(ids,0).x;
    return ivec3(clamp(ivec2((t+1.)*(float(n)*.5)),ivec2(0),ivec2(n-1)),i);
}
bool marked(ivec3 pix){
   return texelFetch(ids,pix,0).r==uint(objID);
}
void main(){
    vec3 p=normalize(f+(xy.x*2.-1.)*r+(1.-xy.y*2.)*u);
    vec2 st=vec2(.5+atan(-p.y,p.x)*(.5/pi),.5-asin(clamp(p.z,-1.,1.))/pi);
    vec2 dx=dFdx(st),dy=dFdy(st);
    dx.x-=round(dx.x);dy.x-=round(dy.x);
    vec3 a=textureGrad(tex0,st,dx,dy).rgb;
    float k=side==1?step(lineX,xy.x):fadeMix;
    if(k>0.)a=mix(a,textureGrad(tex1,st,dx,dy).rgb,k);
    if(objID>0){
        ivec3 pix=cubeTex(p);
        ivec3 lim=textureSize(ids,0)-ivec3(1);
        if(marked(pix)){
           bool edge=false;
           for(int k0=-1;k0<=1;k0+=2){
              edge=edge || !marked(clamp(pix+ivec3(k0*2,0,0),ivec3(0),lim));
              edge=edge || !marked(clamp(pix+ivec3(0,k0*2,0),ivec3(0),lim));
           }
           vec3 fill=mix(a*vec3(.78,1.,.96),vec3(.36,.89,.81),.36);
           a=edge?vec3(1.,.884,.602):fill;
        }else a*=.77;
    }
    co=vec4(a,1.);
}`
class Lens{
  constructor(el,software=false){
    this.el=el;this.lastMap=null
    const gl=this.gl=!software&&el.getContext('webgl2',{alpha:false,antialias:false,depth:false,preserveDrawingBuffer:false,powerPreference:'high-performance'})
    if(!gl){this.max=2304;this.ctx=el.getContext('2d',{alpha:false});return}
    this.max=gl.getParameter(gl.MAX_TEXTURE_SIZE)
    let program=gl.createProgram()
    for(let [kind,s] of [[gl.VERTEX_SHADER,vsPano],[gl.FRAGMENT_SHADER,fsPano]]){
      let sh=gl.createShader(kind);gl.shaderSource(sh,s);gl.compileShader(sh)
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh))
      gl.attachShader(program,sh);gl.deleteShader(sh)
    }
    gl.linkProgram(program)
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
    gl.useProgram(program);this.program=program
    this.loc={}
    for(const name of ['f','r','u','tex0','tex1','ids','lineX','fadeMix','side','objID'])this.loc[name]=gl.getUniformLocation(program,name)
    for(const [n,i]of [['tex0',0],['tex1',1],['ids',2]])gl.uniform1i(this.loc[n],i)
    this.maptex=gl.createTexture()
    this.setMap(null,true)
    gl.disable(gl.DEPTH_TEST)
  }
  setMap(map,first=false){
    if(!first&&this.lastMap===map)return
    this.lastMap=map
    const gl=this.gl;if(!gl)return
    const n=map?map.n:1
    gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D_ARRAY,this.maptex)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.NEAREST)
    gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.NEAREST)
    gl.pixelStorei(gl.UNPACK_ALIGNMENT,1)
    gl.texImage3D(gl.TEXTURE_2D_ARRAY,0,gl.R16UI,n,n,6,0,gl.RED_INTEGER,gl.UNSIGNED_SHORT,map?map.ids:new Uint16Array(6))
  }
  resize(w,h,dpr=1){
    const maxPix=this.gl?11200000:600000
    let s=Math.min(dpr,Math.sqrt(maxPix/(w*h)))
    let a=Math.round(w*s),b=Math.round(h*s)
    if(this.el.width!==a||this.el.height!==b){this.el.width=a;this.el.height=b;if(this.gl)this.gl.viewport(0,0,a,b)}
  }
  async load(key,lite){
    const meta=DATA.photos[key]
    const q=await dataload(key+(meta.lite&&(lite||this.max<meta.w)?'_m':''))
    let obj=new Image()
    let url=URL.createObjectURL(new Blob([binary(q.data)],{type:'image/jpeg'}))
    try{
      await new Promise((ok,no)=>{obj.onload=ok;obj.onerror=()=>no(Error('无法解码 '+key));obj.src=url})
      if(obj.naturalWidth!==q.size||obj.naturalHeight*2!==q.size)throw Error('全景尺寸不正确')
      const n=Math.min(q.size,this.max)
      let src=obj
      if(!this.gl||n<q.size){
        const c=document.createElement('canvas');c.width=n;c.height=n/2
        const ctx=c.getContext('2d',{willReadFrequently:!this.gl})
        ctx.imageSmoothingQuality='high';ctx.drawImage(obj,0,0,c.width,c.height)
        if(!this.gl)return {key,w:n,data:ctx.getImageData(0,0,c.width,c.height).data}
        src=c
      }
      const gl=this.gl,tex=gl.createTexture()
      gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,tex)
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false)
      gl.pixelStorei(gl.UNPACK_ALIGNMENT,1)
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT)
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,src)
      gl.generateMipmap(gl.TEXTURE_2D)
      let err=gl.getError()
      if(err!==gl.NO_ERROR){gl.deleteTexture(tex);throw Error('当前设备无法载入此精度的全景')}
      return {key,w:n,tex}
    }finally{URL.revokeObjectURL(url)}
  }
  free(t){if(t&&this.gl&&t.tex){this.gl.deleteTexture(t.tex);t.tex=null}}
  draw(ax,t0,t1,split=1,fade=0,selected=0){
    if(!t0)return
    const gl=this.gl
    if(!gl){this.soft(ax,t0,t1,split,fade,selected);return}
    let l=this.loc
    gl.useProgram(this.program)
    gl.uniform3fv(l.f,ax.f)
    gl.uniform3fv(l.r,ax.r.map(v=>v*ax.tx))
    gl.uniform3fv(l.u,ax.u.map(v=>v*ax.ty))
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,t0.tex)
    gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,(t1||t0).tex)
    gl.uniform1f(l.lineX,split);gl.uniform1f(l.fadeMix,fade)
    gl.uniform1i(l.side,t1&&split<1?1:0)
    gl.uniform1i(l.objID,this.lastMap?selected:0)
    gl.drawArrays(gl.TRIANGLES,0,3)
  }
  soft(ax,t0,t1,split,fade,selected){
    let w=this.el.width,h=this.el.height
    let im=this.ctx.createImageData(w,h),px=im.data,mp=this.lastMap
    for(let y=0;y<h;y++){
      const yp=(1-2*(y+.5)/h)*ax.ty,a=ax.f[0]+yp*ax.u[0],b=ax.f[1]+yp*ax.u[1],Z=ax.f[2]+yp*ax.u[2]
      for(let x=0;x<w;x++){
        const xp=(2*(x+.5)/w-1)*ax.tx
        const X=a+xp*ax.r[0],Y=b+xp*ax.r[1],off=4*(y*w+x)
        const t=t1&&(x>=w*split||fade>.5)?t1:t0,src=t.data,n=t.w
        const u=.5+Math.atan2(-Y,X)/(2*Math.PI),v=.5-Math.atan2(Z,Math.sqrt(X*X+Y*Y))/Math.PI
        const j=4*(clamp((n*v*.5)|0,0,n/2-1)*n+(((u*n)|0)%n))
        const yes=mp&&selected>0&&mp.ids[cubeUV(X,Y,Z,mp.n)]===selected
        px[off]=yes?100+src[j]*.32:src[j];px[off+1]=yes?145+src[j+1]*.4:src[j+1]
        px[off+2]=yes?142+src[j+2]*.4:src[j+2];px[off+3]=255
      }
    }
    this.ctx.putImageData(im,0,0)
  }
}

