/* Optional Khronos validator. Run with gltf-validator installed in NODE_PATH.
 * node --max-old-space-size=8192 exchange/validate.cjs MODEL.glb OUTPUT.json
 */
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const vt=require('gltf-validator')
const [file,out]=process.argv.slice(2)
if(!file?.endsWith('.glb')||!out?.endsWith('.json'))throw Error('Usage: validate.cjs FILE.glb REPORT.json')
const raw=fs.readFileSync(file)
const data=new Uint8Array(raw.buffer,raw.byteOffset,raw.byteLength)
vt.validateBytes(data,{uri:path.basename(file),maxIssues:2000,format:'glb',writeTimestamp:false}).then(report=>{
  fs.writeFileSync(out,JSON.stringify(report,null,1)+'\n')
  const {numErrors:e,numWarnings:w,numInfos:i,numHints:h,messages:m,truncated:t}=report.issues
  const counts=new Map()
  for(const x of m)counts.set(x.code,(counts.get(x.code)??0)+1)
  console.log(path.basename(file),{e,w,i,h,truncated:t,...Object.fromEntries(counts)})
  if(e||w||t)process.exitCode=1
}).catch(e=>{console.error(e);process.exitCode=2})
