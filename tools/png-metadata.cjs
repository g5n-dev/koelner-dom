/* Copy Blender PNGs to a new folder without local file, render time or date
 * tags. Preserve the camera, scene and frame. No pixel decoding or encoding.
 * Usage: node tools/png-metadata.cjs INPUT_DIRECTORY NEW_DIRECTORY
 * Node 22. All chunks are checked before and after; IDAT bytes must match.
 */
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {crc32}=require('node:zlib')
const assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const [src,dst]=process.argv.slice(2)
if(!src||!dst||!fs.statSync(src).isDirectory()||fs.existsSync(dst))throw Error('Expected input folder and a new output folder.')
const keep=new Set(['Camera','Scene','Frame'])
function examine(file){
  const data=fs.readFileSync(file)
  const sig=data.subarray(0,8)
  assert.equal(sig.toString('hex'),'89504e470d0a1a0a')
  const parts=[sig],digest=createHash('sha256')
  let ptr=8,stopped=false,removed=0,n=0
  while(ptr<data.length){
    assert(!stopped&&ptr+12<=data.length)
    const len=data.readUInt32BE(ptr)
    const tag=data.toString('ascii',ptr+4,ptr+8)
    const end=ptr+len+12
    assert(end<=data.length)
    assert.equal(crc32(data.subarray(ptr+4,end-4)),data.readUInt32BE(end-4),tag)
    if(tag==='IDAT'){digest.update(data.subarray(ptr+8,end-4));n+=len}
    if(tag==='IEND')stopped=true
    const first=data.subarray(ptr+8,end-4)
    if(['iTXt','zTXt','tEXt'].includes(tag)&&!keep.has(first.toString('latin1',0,first.indexOf(0)))){
      removed++
    }else parts.push(data.subarray(ptr,end))
    ptr=end
  }
  assert(stopped&&n>0)
  return {parts,removed,n,hash:digest.digest('hex')}
}
const items=fs.readdirSync(src).filter(n=>n.toLowerCase().endsWith('.png')).sort()
assert(items.length)
fs.mkdirSync(dst,{recursive:true})
for(const name of items){
  const from=examine(path.join(src,name))
  const file=path.join(dst,name)
  fs.writeFileSync(file,Buffer.concat(from.parts),{flag:'wx'})
  const to=examine(file)
  assert.equal(to.removed,0)
  assert.equal(to.hash,from.hash)
  assert.equal(to.n,from.n)
  console.log(JSON.stringify({name,bytes:to.n,sha256IDAT:to.hash,removedText:from.removed}))
}
