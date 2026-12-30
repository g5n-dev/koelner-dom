/* Compact, dependency-free at playback, glTF 2.0 edition of Dom.glb.
 * Build with Node 22.22, the meshoptimizer 1.3.0 package and FFmpeg 8.
 *   node --max-old-space-size=8192 exchange/lite.cjs Dom.glb Dom_Study.glb
 * This is a project-specific derivative. Pass only the full dual-clip Dom.glb.
 */
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {execFileSync}=require('node:child_process')
const {MeshoptSimplifier:ms}=require('meshoptimizer/simplifier')
const assert=require('node:assert/strict')
const [file,dest]=process.argv.slice(2)
if(!file?.endsWith('.glb')||!dest?.endsWith('.glb')||fs.existsSync(dest))throw Error('Expected INPUT.glb NEW.glb')
const B=fs.readFileSync(file)
assert.equal(B.toString('ascii',0,4),'glTF')
const length=B.readUInt32LE(12)
const g=JSON.parse(B.toString('utf8',20,20+length))
assert.equal(g.asset.generator,'Koelner Dom / exchange')
assert.equal(g.animations.length,2)
const srcAcc=g.accessors,srcView=g.bufferViews
g.accessors=[];g.bufferViews=[]
g.asset.generator+=' · study'
g.scenes[0].extras.study=true
g.scenes[0].extras.simplification='Simplified geometry for overview. Retains the two independent STEP animations.'
let size=0,original=0,reduced=0
const out=[]
function view(i){
 const entry=srcView[i],p=28+length+entry.byteOffset
 return B.subarray(p,p+entry.byteLength)
}
function get(i){
 const a=srcAcc[i],arr=view(a.bufferView)
 const C={5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType]
 return new C(arr.buffer,arr.byteOffset,arr.byteLength/C.BYTES_PER_ELEMENT)
}
function save(b,target){
 const bufferView=g.bufferViews.length
 const bytes=Buffer.from(b.buffer,b.byteOffset,b.byteLength)
 g.bufferViews.push({buffer:0,byteOffset:size,byteLength:bytes.length,target})
 out.push(bytes)
 size+=bytes.length
 if(size%4){out.push(Buffer.alloc(4-size%4));size+=4-size%4}
 return bufferView
}
function store(b,index,target){
 const a=srcAcc[index],k={VEC3:3,VEC2:2,SCALAR:1}[a.type]
 const dst={...a,componentType:b instanceof Uint16Array?5123:b instanceof Uint32Array?5125:5126,
             count:b.length/k,bufferView:save(b,target)}
 if(a.min){
   dst.min=Array(k).fill(Infinity);dst.max=Array(k).fill(-Infinity)
   for(let i=0;i<b.length;i++){
     const j=i%k
     if(b[i]<dst.min[j])dst.min[j]=b[i]
     if(b[i]>dst.max[j])dst.max[j]=b[i]
   }
 }
 g.accessors.push(dst)
 return g.accessors.length-1
}
function gather(a,remap,k,n){
 const b=new Float32Array(k*n)
 for(let p=0;p<remap.length;p++)if(remap[p]<n){
   for(let j=0;j<k;j++)b[k*remap[p]+j]=a[p*k+j]
 }
 return b
}
function anchors(pos){
 const lo=[0,1,2],hi=[0,1,2]
 for(let k=3;k<pos.length;k++){
   const axis=k%3
   if(pos[k]<pos[lo[axis]])lo[axis]=k
   if(pos[k]>pos[hi[axis]])hi[axis]=k
 }
 const lock=new Uint8Array(pos.length/3)
 for(const k of [...lo,...hi])lock[Math.floor(k/3)]=1
 return lock
}
// Shared meshes reappear at different rotations. Preserve the envelope
// of each *instance* along its real axes. A window may become much narrower
// if an archivolt disappears, even when its local bounds barely change.
function directions(mesh){
 const vectors=new Map()
 for(const ob of g.nodes){
    if(ob.mesh!==mesh)continue
    const [x,y,z,w]=ob.rotation
    const s=ob.extras.assembledScale
    const dirs=[
      [1-2*y*y-2*z*z,2*x*y-2*w*z,2*x*z+2*w*y],
      [2*x*y+2*w*z,1-2*x*x-2*z*z,2*y*z-2*w*x],
      [2*x*z-2*w*y,2*y*z+2*w*x,1-2*x*x-2*y*y]
    ]
    for(const v of dirs){
       const line=v.map((n,i)=>n*s[i])
       vectors.set(line.map(n=>Math.round(n*1e6)).join(','),line)
    }
 }
 return [...vectors.values()]
}
function missing(group,dirs){
 const issues=new Set()
 for(const [x,y,z] of dirs){
   let lo=Infinity,hi=-Infinity,mn=Infinity,mx=-Infinity,low,high
   for(const src of group){
     const {pos,ix}=src
     for(let k=0;k<pos.length;k+=3){
       const v=pos[k]*x+pos[k+1]*y+pos[k+2]*z
       if(v<lo){lo=v;low=src}
       if(v>hi){hi=v;high=src}
     }
     for(let i=0;i<ix.length;i++){
       const k=ix[i]*3
       const v=pos[k]*x+pos[k+1]*y+pos[k+2]*z
       if(v<mn)mn=v
       if(v>mx)mx=v
     }
   }
   if(mn-lo>.037)issues.add(low)
   if(hi-mx>.037)issues.add(high)
 }
 return issues
}
function preserve(group,dirs){
 const repair=missing(group,dirs)
 if(!repair.size)return
 for(const s of repair){
   const {idx,pos,a,target}=s
   const [safe]=ms.simplifyWithAttributes(idx,pos,3,get(a.NORMAL),3,[.004,.004,.004],
      anchors(pos),target,.0025,['Permissive','RegularizeLight'])
   if(safe.length)s.ix=safe
   retry++
 }
 let loss=missing(group,dirs)
 for(let i=0;i<=group.length&&loss.size;i++){
    for(const s of loss){s.ix=s.idx;kept++}
    loss=missing(group,dirs)
 }
 assert.equal(loss.size,0)
}
let retry=0,kept=0
function reduce(p,figure){
 const a=p.attributes
 const pos=get(a.POSITION)
 const idx=Uint32Array.from(get(p.indices))
 const nt=idx.length/3
 const bright=g.materials[p.material].emissiveTexture!==undefined
 const ratio=bright?.73:figure?.009:nt<320?.48:nt<1500?.19:.068
 const target=Math.min(nt,Math.max(figure?9:21,Math.round(nt*ratio)))*3
 original+=nt
 let ix=idx
 if(target<idx.length){
   const lock=anchors(pos)
   const normals=get(a.NORMAL)
   const weight=figure?.002:.003
   const [proposal]=ms.simplifyWithAttributes(idx,pos,3,normals,3,[weight,weight,weight],lock,target,
      bright?.004:figure?.018:.009,['Prune','Permissive','RegularizeLight'])
   if(proposal.length>=3)ix=proposal
   if(!bright&&ix.length>target*1.5){
      // Fall back only on dense ornament. Keep at least one representative surface
      // of each material and never decimate across historical object boundaries.
      const [fast]=ms.simplifySloppy(idx,pos,3,lock,target,figure?.03:.013)
      if(fast.length>=Math.min(30,target*.22)&&fast.length<ix.length)ix=fast
   }
 }
 return {p,a,pos,idx,ix,target}
}
function commit({p,a,pos,ix}){
 const [map,n]=ms.compactMesh(ix)
 assert(n>0&&map.length<=pos.length/3)
 reduced+=ix.length/3
 for(const k of Object.keys(a)){
    const index=a[k]
    a[k]=store(gather(get(index),map,k==='TEXCOORD_0'?2:3,n),index,34962)
 }
 p.indices=store(n<65535?Uint16Array.from(ix):ix,p.indices,34963)
}
function textures(){
 let num=0
 for(const im of g.images){
   const original=view(im.bufferView)
   const dim=im.mimeType==='image/png'?768:384
   const args=['-nostdin','-hide_banner','-loglevel','error','-threads','1','-i','pipe:0',
       '-filter_threads','1','-vf','scale='+dim+':'+dim+':force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,format=yuvj444p',
       '-threads','1','-q:v','4','-frames:v','1','-f','mjpeg','pipe:1']
   const jpeg=execFileSync('ffmpeg',args,{input:original,maxBuffer:5*1024*1024})
   im.bufferView=save(jpeg)
   im.mimeType='image/jpeg'
   num+=jpeg.length
 }
 console.log('Texture bytes',num)
}
function animate(){
 const direct=new Map()
 for(const a of g.animations){
  for(const s of a.samplers)for(const key of ['input','output']){
   const i=s[key]
   if(!direct.has(i))direct.set(i,store(get(i),i))
   s[key]=direct.get(i)
  }
 }
}
function write(){
 g.buffers=[{byteLength:size}]
 const json=Buffer.from(JSON.stringify(g),'utf8')
 const npad=(4-json.length%4)%4
 const bytes=28+json.length+npad+size
 const header=Buffer.alloc(20),binary=Buffer.alloc(8)
 header.write('glTF');header.writeUInt32LE(2,4);header.writeUInt32LE(bytes,8)
 header.writeUInt32LE(json.length+npad,12);header.write('JSON',16)
 binary.writeUInt32LE(size);binary.write('BIN\0',4)
 const stage=dest+'.partial'
 const fd=fs.openSync(stage,'wx')
 for(const part of [header,json,Buffer.alloc(npad,32),binary,...out]){
   const n=fs.writeSync(fd,part)
   assert.equal(n,part.length)
 }
 fs.closeSync(fd)
 fs.renameSync(stage,dest)
 console.log('Reconsidered',retry,'retained',kept)
 console.log(path.basename(dest),original,reduced,'triangles',bytes,'bytes')
}
async function main(){
 await ms.ready
 let i=0
 for(const m of g.meshes){
  const fig=/^F[01][0-9] /.test(m.name)
  const group=m.primitives.map(p=>reduce(p,fig))
  preserve(group,directions(i))
  for(const s of group)commit(s)
  if(++i%50===0)console.log(i,'of',g.meshes.length,reduced,'triangles',size,'bytes')
 }
 animate()
 textures()
 write()
}
main().catch(e=>{console.error(e);process.exitCode=1})
