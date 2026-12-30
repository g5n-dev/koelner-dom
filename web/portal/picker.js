// The ID/depth maps are aligned with the native camera at the study frame.
// They are loaded only when a visitor opens a study. No network fetch is needed on file://.
let objectDB=null,dbPromise,selection=0,partQuery='',camMap=null,pickMode='pick',pickPoints=[],partPoint=null
let currentStudy='',activeView=null,viewToken=0
const scripts=new Map(),mapPool=new Map(),incoming=new Map()
const W=1600,H=900,N=W*H
window.KDObjects=d=>{objectDB=d}
window.KDRegister=(id,b64)=>{incoming.set(id,b64)}
function importData(path){
 const el=document.createElement('script')
 return new Promise((resolve,reject)=>{
  el.src=DB.archive+'/'+path+'.js'
  el.onload=()=>{el.remove();resolve()}
  el.onerror=()=>{el.remove();reject(new Error('Unable to load '+path))}
  document.head.appendChild(el)
 })
}
function ensureObjects(){
 if(objectDB)return Promise.resolve(objectDB)
 if(!dbPromise)dbPromise=importData('objects').then(()=>{
   if(!objectDB)throw Error('Empty object database')
   return objectDB
 }).catch(e=>{dbPromise=null;throw e})
 return dbPromise
}
async function loadRaster(id){
 if(mapPool.has(id))return mapPool.get(id)
 if(scripts.has(id))return scripts.get(id)
 async function read(){
   await importData('maps/'+id)
   const buf=incoming.get(id);incoming.delete(id)
   if(!buf)throw Error('Map not available')
   const raw=atob(buf),bytes=new Uint8Array(raw.length)
   for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i)
   const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'))
   const b=new Uint8Array(await new Response(stream).arrayBuffer())
   if(b.length!==N*5)throw Error('Map has an unexpected size')
   const ids=new Uint16Array(N)
   for(let j=0;j<N*5;j+=W){
     for(let k=j+1,end=j+W;k<end;k++)b[k]+=b[k-1]
   }
   for(let k=0;k<N;k++)ids[k]=b[k]+256*b[N+k]
   const result={b,ids}
   if(mapPool.size>=2)mapPool.delete(mapPool.keys().next().value)
   mapPool.set(id,result)
   return result
 }
 const task=read().finally(()=>scripts.delete(id))
 scripts.set(id,task)
 return task
}
function shotsFor(gid){
 if(!objectDB)return []
 const a=[]
 for(const [id,map] of Object.entries(objectDB.maps)){
   const row=map.top.find(x=>x[0]===gid)
   if(row)a.push([id,row[1]])
 }
 a.sort((a,b)=>b[1]-a[1])
 return a
}
function makeSplit(root,id,initial=50,interactive=true){
 const shot=DB.shots[id]
 root.innerHTML=`<div class="splitView"><div class="aimArea">
 <div class="images">${picture(id,shotTitle(shot),'color')}${picture(id,t('raw'),'clay')}${interactive?'<canvas class="hit" width="1600" height="900"></canvas><div class="anchors"></div>':''}</div></div>
 <span class="badge rlabel">${t('lit')}</span><span class="badge clabel">${t('raw')}</span>
 <div class="curtain" role="slider" aria-label="${t('studyMode')}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" tabindex="0"><b>${ico('drag')}</b></div>
 <div class="hoverNote" hidden></div></div>`
 const el=root.firstElementChild
 const divider=el.querySelector('.curtain'),pair=el.querySelector('.images'),note=el.querySelector('.hoverNote')
 const clay=pair.children[1],captions=[el.querySelector('.rlabel'),el.querySelector('.clabel')]
 const canvas=el.querySelector('canvas'),ctx=canvas?.getContext('2d')
 let pct=initial,k=1,dx=0,dy=0,last=-1,drag=null,hover=0,blob=null
 const resetNote=()=>{note.hidden=true;hover=0;if(interactive)paint(selection)}
 function shape(){
   const rect=el.getBoundingClientRect(),w=rect.width,h=rect.height
   dx=clamp(dx,(1-k)*w,0);dy=clamp(dy,(1-k)*h,0)
   pair.style.transform=`translate3d(${dx}px,${dy}px,0) scale(${k})`
   const cut=clamp((pct-dx*100/(w||1))/k,0,100)
   clay.style.clipPath='inset(0 0 0 '+cut+'%)'
   el.style.setProperty('--divide',pct+'%')
   el.style.setProperty('--inv',1/k)
   el.classList.toggle('magnified',k>1)
   divider.setAttribute('aria-valuenow',Math.round(pct))
   divider.setAttribute('aria-valuetext',t('lit')+' '+Math.round(pct)+'%, '+t('raw')+' '+Math.round(100-pct)+'%')
   captions[0].hidden=pct*w/100<92
   captions[1].hidden=(100-pct)*w/100<92
   if(interactive){
    const less=$('#objectControls [data-zoom="-1"]'),more=$('#objectControls [data-zoom="1"]')
    if(less)less.disabled=k<=1
    if(more)more.disabled=k>=5
   }
 }
 function moveCut(v){
   pct=clamp(v,0,100);shape()
 }
 function zoom(amt,x,y){
   const before=k
   k=amt===0?1:clamp(k*(amt>0?1.5:1/1.5),1,5)
   const r=el.getBoundingClientRect()
   x=x===undefined?r.width*.5:x-r.left
   y=y===undefined?r.height*.5:y-r.top
   dx=x-(x-dx)*k/before;dy=y-(y-dy)*k/before
   shape();resetNote()
 }
 function point(x,y){
   if(!camMap||!objectDB||currentStudy!==id)return null
   const r=pair.getBoundingClientRect()
   const px=Math.floor((x-r.left)*W/r.width),py=Math.floor((y-r.top)*H/r.height)
   if(px<0||px>=W||py<0||py>=H)return null
   return pointAt(px,py)
 }
 function paint(gid){
   if(!ctx||last===gid)return
   ctx.clearRect(0,0,W,H);last=gid
   if(!camMap||!objectDB||!gid)return
   const map=objectDB.maps[id],lid=map.r.indexOf(gid)
   if(lid<=0)return
   const ids=camMap.ids
   if(!blob)blob=ctx.createImageData(W,H)
   const pixels=blob.data
   for(let p=0;p<N;p++){
    const at=p*4
    if(ids[p]!==lid){pixels[at+3]=0;continue}
    const edge=ids[p-1]!==lid||ids[p+1]!==lid||ids[p-W]!==lid||ids[p+W]!==lid
    pixels[at]=255
    pixels[at+1]=edge?231:166
    pixels[at+2]=edge?150:43
    pixels[at+3]=edge?235:96
   }
   ctx.putImageData(blob,0,0)
 }
 function anchors(points){
   if(!interactive)return
   const layer=el.querySelector('.anchors')
   layer.innerHTML=(points.length===2?
    `<svg viewBox="0 0 1600 900" preserveAspectRatio="none"><path d="M${points[0].x+.5} ${points[0].y+.5} L${points[1].x+.5} ${points[1].y+.5}" vector-effect="non-scaling-stroke"/></svg>`:'')+
    points.map((p,i)=>`<b style="left:${100*(p.x+.5)/W}%;top:${100*(p.y+.5)/H}%">${pickMode==='measure'?'AB'[i]:''}</b>`).join('')
 }
 function floating(e){
   if(drag||e.pointerType==='touch'||!interactive||!camMap)return
   const r=el.getBoundingClientRect()
   if(Math.abs(e.clientX-r.x-r.width*pct/100)<14){resetNote();return}
   const p=point(e.clientX,e.clientY)
   if(!p){resetNote();return}
   if(hover!==p.id){
    hover=p.id
    note.textContent=objectDB.objects[hover].n
    note.hidden=false
   }
   note.style.left=clamp(e.clientX-r.x+12,6,r.width-note.offsetWidth-6)+'px'
   note.style.top=(e.clientY-r.y>45?e.clientY-r.y-note.offsetHeight-9:e.clientY-r.y+18)+'px'
   if(!selection)paint(p.id)
 }
 divider.onkeydown=e=>{
  const targets={ArrowLeft:pct-2,ArrowRight:pct+2,Home:0,End:100,PageUp:pct+10,PageDown:pct-10}
  if(exists(targets,e.key)){e.stopPropagation();e.preventDefault();moveCut(targets[e.key])}
 }
 el.onpointerleave=resetNote
 el.onpointerdown=e=>{
   if(!e.isPrimary||e.button!==0||drag)return
   const r=el.getBoundingClientRect()
   const curtain=e.target.closest('.curtain')||Math.abs(e.clientX-r.x-r.width*pct/100)<11||!interactive
   if(curtain&&interactive)divider.focus({preventScroll:true})
   drag={kind:curtain?'divide':'point',px:e.clientX,py:e.clientY,x:dx,y:dy,moved:false,id:e.pointerId}
   resetNote()
   el.setPointerCapture(e.pointerId)
   if(curtain)moveCut((e.clientX-r.x)*100/r.width)
 }
 el.onpointermove=e=>{
   if(!drag){floating(e);return}
   if(drag.id!==e.pointerId)return
   if(drag.kind==='divide'){
    const r=el.getBoundingClientRect();moveCut((e.clientX-r.x)*100/r.width);return
   }
   const x=e.clientX-drag.px,y=e.clientY-drag.py
   if(Math.hypot(x,y)>4)drag.moved=true
   if(drag.moved&&k>1){dx=drag.x+x;dy=drag.y+y;shape()}
 }
 el.onpointercancel=el.onlostpointercapture=e=>{if(drag?.id===e.pointerId)drag=null}
 el.onpointerup=e=>{
   if(!drag||e.pointerId!==drag.id)return
   const old=drag
   drag=null
   if(old.kind==='point'&&!old.moved&&interactive)pickHere(point(e.clientX,e.clientY))
 }
 if(interactive){
   el.addEventListener('wheel',e=>{
    if(!e.ctrlKey&&k===1)return
    e.preventDefault()
    zoom(e.deltaY<0?1:-1,e.clientX,e.clientY)
   },{passive:false})
 }
 shape()
 return {moveCut,zoom,paint,anchors,shape,id,get pct(){return pct}}
}
function pointAt(px,py){
 const shot=DB.shots[currentStudy],k=py*W+px,buf=camMap.b
 const id=objectDB.maps[currentStudy].r[camMap.ids[k]]
 if(!id)return null
 const z=2**((256*buf[3*N+k]+buf[4*N+k])/3072-7)
 const pr=shot.pr,u=(px+.5)/W,v=(py+.5)/H
 const coords=[(2*u-1+pr[0][2])*z/pr[0][0],(1-2*v+pr[1][2])*z/pr[1][1],-z,1]
 const world=shot.eye.slice(0,3).map(row=>row.reduce((sum,x,i)=>sum+x*coords[i],0))
 const material=objectDB.materials[shot.master?'master':'standard'][buf[2*N+k]]
 return {x:px,y:py,id,world,material,z}
}
function pickHere(point){
 if(!camMap){tell(t('status'));return}
 if(pickMode==='measure'&&point){
   if(pickPoints.length>1)pickPoints=[]
   pickPoints.push(point)
   activeView.anchors(pickPoints)
   openPanel('components')
   updateMeasure()
   return
 }
 if(!point){
   if(pickMode==='pick')choosePart(0)
   else tell(tr('请点在模型上','Select the model surface','Bitte die Modelloberfläche wählen'))
   return
 }
 choosePart(point.id,point)
}
function choosePart(gid,data=null){
 if(!objectDB||!activeView)return
 pickMode='pick';pickPoints=[];selection=gid;partPoint=data
 activeView.paint(gid);activeView.anchors(data?[data]:[])
 drawPickControls()
 if(gid)openPanel('components')
 drawParts()
 pageChange('study/'+currentStudy+(selection?'/'+selection:''))
}
function clearStudy(){
 viewToken++;camMap=null;activeView=null
 currentStudy='';selection=0;partQuery='';pickPoints=[];partPoint=null;pickMode='pick'
 $('#studyBox').replaceChildren()
}
function distance(){
 const [a,b]=pickPoints
 return a&&b?Math.hypot(...a.world.map((v,i)=>v-b.world[i])):0
}
function updateMeasure(){
 drawParts()
 $('#objectControls .count').textContent=pickPoints.length===2?'≈ '+distance().toFixed(2)+' m':pickPoints.length?t('measureB'):t('measure')
}
function drawPickControls(){
 const go=$('#objectControls')
 const tools=['pick','measure'].map(k=>`<button class="smallmode" data-tool="${k}" aria-pressed="${pickMode===k}" title="${t(k)}" aria-label="${t(k)}">${ico(k==='pick'?'spot':'measure')}<span>${t(k)}</span></button>`).join('')
 go.innerHTML=tools+`<span class="count">${camMap?'':t('status')}</span>`+iconBtn('minus',t('reduce'),'data-zoom="-1"')+iconBtn('plus',t('zoom'),'data-zoom="1"')+iconBtn('target',t('reset'),'data-zoom="0"')
 activeView?.shape()
}
function changeTool(option){
 pickMode=option;selection=0;partPoint=null;pickPoints=[]
 activeView.paint(0);activeView.anchors([])
 drawPickControls();openPanel('components')
 if(option==='measure')updateMeasure()
 else drawParts()
 pageChange('study/'+currentStudy)
}
async function setupStudy(id,chosen){
 clearStudy();currentStudy=id
 const seq=viewToken
 activeView=makeSplit($('#studyBox'),id,54)
 drawPickControls()
 try{
  const [db,mesh]=await Promise.all([ensureObjects(),loadRaster(id)])
  if(seq!==viewToken)return
  camMap=mesh
  drawPickControls()
  if(chosen&&db.maps[id].top.some(([i])=>i===chosen))choosePart(chosen)
  else drawParts()
 }catch(error){
  if(seq!==viewToken)return
  const failure=tr('拾取数据不可用，请检查镜头档案和浏览器版本。','Part data unavailable. Check the media folder and browser version.','Bauteildaten nicht verfügbar. Medienordner und Browser prüfen.')
  $('#objectControls .count').textContent='—'
  $('#components').innerHTML=`<p>${failure}</p>`
  tell(failure)
 }
}
function drawParts(){
 const pane=$('#components')
 if(!currentStudy||!objectDB||!camMap){pane.innerHTML=`<p>${t('status')}</p>`;return}
 const shot=DB.shots[currentStudy]
 const xyz=pt=>pt.world.map(x=>x.toFixed(2)).join(' / ')+' m'
 const hint=tr('数值仅供估算。细边、重叠面和玻璃可能选到相邻构件。','Approximate. Edges, overlapping surfaces and glass can select a neighbour.','Näherungswerte. Bei Kanten, Überlagerungen und Glas können Nachbarflächen gewählt werden.')
 if(pickMode==='measure'){
  const mid=pickPoints.length===2?'≈ '+distance().toFixed(2)+' m':pickPoints.length?t('measureB'):tr('点选第一个位置','Choose the first point','Ersten Punkt wählen')
  pane.innerHTML=`<small class="refLabel">${currentStudy}　/　${t('measure')}</small><h3>${mid}</h3>`+pickPoints.map((pt,i)=>`<div class="annotation"><b>${'AB'[i]}</b><span>${esc(objectDB.objects[pt.id].n)}</span></div><p class="mono">${xyz(pt)}</p>`).join('')+
   `<button class="thin" data-tool="measure">${t('clear')}</button><p class="muted">${tr('两点间的空间直线距离。','Straight-line distance in 3D.','Räumliche Luftlinie.')} ${hint}</p>`
  return
 }
 if(selection){
  const root=objectDB.objects[selection]
  const x=shot.master&&root.rich?{...root,...root.rich}:root
  const jump=x.k?DB.steps[x.k-1]:null
  const related=shotsFor(selection).filter(([k])=>k!==currentStudy)
  const mat=partPoint?stats([[t('material'),esc(partPoint.material)],[t('depth'),partPoint.z.toFixed(2)+' m'],['X / Y / Z',xyz(partPoint)]]):''
  pane.innerHTML=`<button class="ghostArrow" data-part="0">${ico('back')}${t('parts')} · ${shot.visible}</button>
  <h3>${esc(x.n)}</h3>
  <small class="refLabel">${esc(x.g)}</small>
  ${selection>=2&&selection<=1992?`<div class="eventActions">${localEntry('guide','G'+pad(selection,4)+'　·　'+tr('单独看构件','Isolate in 3D','In 3D freistellen'),'part/'+selection)}</div>`:''}
  ${mat}
  ${stats([[t('date'),esc(x.t)], [t('mesh'),esc(x.m)],[t('points'),num(x.v)],[t('faces'),num(x.p)],x.f?[t('scene')+' 01',esc(x.f)]:null])}
  ${jump?`<h4>${t('step')} ${pad(jump.n)}</h4><div class="eventActions">${episodeLink(DB.shots[jump.key],undefined,'study')}<button class="thin" data-code="${jump.n}">${ico('source')}${t('source')}</button></div>`:''}
  ${related.length?`<h4>${t('moreShots')} · ${related.length}</h4><div class="related">${related.map(([key])=>`<button data-study="${key}" data-obj="${selection}" title="${esc(shotTitle(DB.shots[key]))}">${key}</button>`).join('')}</div>`:''}
  <p class="muted">${hint}</p>`
 }else{
  const db=objectDB.maps[currentStudy]
  pane.innerHTML=`<p class="hint">${tr('点图中的构件，或从列表选择。','Select a part in the picture or list.','Im Bild oder in der Liste ein Bauteil wählen.')}</p>
  <input type="search" id="objInput" class="filter" placeholder="${t('searchObj')}" aria-label="${t('searchObj')}" value="${esc(partQuery)}">
  <div id="hits"></div>`
  const match=()=>{
    partQuery=$('#objInput').value
    const v=partQuery.trim().toLowerCase()
    const rows=db.top.filter(([i])=>{
       const o=objectDB.objects[i]
       return [o.n,o.g,o.m].join(' ').toLowerCase().includes(v)
    })
    $('#hits').innerHTML=`<small class="refLabel">${rows.length} / ${db.top.length}</small>`+rows.map(([id,n])=>`<button data-part="${id}"><span>${esc(objectDB.objects[id].n)}</span><small>${num(n)} px</small></button>`).join('')
  }
  $('#objInput').oninput=match
  match()
 }
 pane.scrollTop=0
}
