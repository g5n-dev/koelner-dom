const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s))
const D=JSON.parse($('#db').textContent)
const languages=['zh','en','de'],preference=new URLSearchParams(location.search).get('lang')
const s={frame:1,cam:0,mode:0,cut:false,follow:false,solo:0,selected:0,hide:new Set(),material:-1}
const tabList=['read','parts','past'],modes=['plate','object','movie']
let lang=Math.max(0,languages.indexOf(preference)),tab='read',mode='plate',playing=false,speed=1,wide=false,camMan=false,grip=false,zoomScale=1,dx=0,dy=0
let renderer=null,pending=null,broken=false,modelData=null,gl=null,lastCut=-1,lastInfo='',dragging=false,seq=0,start=0,f0=1,rangeDrag=false,paintTick=0,lastPaint=0,toastTimer=0,urlTimer=0
const chapters=D.shots,order=[0,1,13,9,2,11,3,4,12,5,6,7,8,10],opened=new Set()
const movie=$('#film'),canvas=$('#model'),picture=$('#picture'),img=$('#image'),stage=$('#stage'),box=$('#box'),scr=$('#scroller')
const note=k=>D.notes[String(k)]?.[lang]||String(k)
const tri=(a,b,c)=>[a,b,c][lang]
const pad=(n,w=2)=>String(n).padStart(w,'0')
const esc=t=>String(t).replace(/[<>&"']/g,c=>'&#'+c.charCodeAt(0)+';')
const icon=k=>`<svg class="i" aria-hidden="true"><use href="#i-${k}"/></svg>`
const extra='target="_blank" rel="noopener"'
const home=(tail='')=>D.home+(lang?'?lang='+languages[lang]:'')+(tail?'#'+tail:'')
const link=(url,t,ico='enter')=>`<a href="${esc(url)}" ${extra}>${esc(t)}${icon(ico)}</a>`
const action=(key,t,i='',cl='')=>`<button type="button" data-act="${key}" class="${cl}">${i?icon(i):''}${esc(t)}</button>`
const nameOf=p=>lang?D.partsI18n[p.id-1][lang-1]:p.name
const matName=k=>lang?D.matI18n[k][lang-1]:D.palette[k][0]
const when=(f,ff=false)=>'00:'+pad(Math.floor((f-1)/24))+(ff?':'+pad((f-1)%24):'')
const cutAt=f=>D.cues.reduce((ix,[a],i)=>a<=f?i:ix,0)
const shotAt=k=>D.cues.findIndex(([,c])=>c===k)
const active=(b,on)=>{b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))}
function mark(b,id,key){
  b.innerHTML=icon(id)
  b.title=note(key);b.setAttribute('aria-label',note(key))
}
function toast(msg){
  clearTimeout(toastTimer);$('#toast').textContent=msg;$('#toast').hidden=false
  toastTimer=setTimeout(()=>{$('#toast').hidden=true},3500)
}
const reduced=()=>matchMedia('(prefers-reduced-motion:reduce)').matches
const narrow=()=>matchMedia('(max-width:760px),(max-width:960px) and (max-height:485px)').matches
function topPage(){
  if(narrow()&&!wide)window.scrollTo({top:0,behavior:reduced()?'instant':'smooth'})
}
function writeLocation(now=false){
  clearTimeout(urlTimer)
  function record(){
    const fragment=mode==='plate'?'plate/'+s.cam:mode==='movie'?'movie/'+s.frame:'view/'+s.cam+'/'+s.frame+'/'+(s.cut?1:0)+'/'+s.mode+'/'+s.selected
    const route='#'+fragment+'/'+tab
    const url=location.pathname+(lang?'?lang='+languages[lang]:'')+route
    try{history.replaceState(null,'',url)}catch(e){if(location.hash!==route)history.replaceState(null,'',route)}
  }
  if(now)record()
  else urlTimer=setTimeout(record,130)
}
function translate(){
  document.documentElement.lang=['zh-CN','en','de'][lang]
  document.title=note('page')
  $('#lang').value=languages[lang]
  $('#package').href=D.download
  $('#home').href=home('places')
  $('#home').title=note('origin')
  for(const el of $$('[data-i],[data-t]')){
    const k=el.dataset.t
    el.innerHTML=(el.dataset.i?icon(el.dataset.i):'')+(k?esc(note(k)):'')
    if(k)el.setAttribute('aria-label',note(k))
  }
  for(const el of $$('[data-tip]')){
    el.title=note(el.dataset.tip);el.setAttribute('aria-label',el.title)
  }
  $('#seek').setAttribute('aria-label',note('frame'))
  $('#model').setAttribute('aria-label',note('brand')+' · '+note('modelHelp'))
  $('#paint').innerHTML=['oak','white','coded'].map((k,i)=>`<option value="${i}">${note(k)}</option>`).join('')
  $('#paint').value=s.mode
  document.querySelector('[data-mode="movie"]:is(button)').title=note('filmHint')
  $('#ticks').innerHTML=D.cues.slice(1).map(([f])=>`<i style="left:${100*(f-1)/(D.frames-1)}%"></i>`).join('')
  $('#loading').textContent=note('load')
  lastInfo=''
  updateChrome()
  showTab(tab)
  filmTracks()
  buildRail()
  update()
}
function buildRail(){
  const track=$('#rail')
  const angles=mode==='object'&&s.follow?D.cues.map(q=>q[1]):order
  track.innerHTML=angles.map((k,i)=>{
    const byCut=mode==='object'&&s.follow
    const cap=byCut?when(D.cues[i][0])+' · '+chapters[i][lang+1]:'K'+k+' · '+note(k)
    return `<button data-${byCut?'chapter':'cam'}="${byCut?i:k}" title="${esc(cap)}" aria-label="${esc(cap)}"><img alt="" src="${D.images['T'+k]}"><b>${byCut?pad(i+1):'K'+k}</b></button>`
  }).join('')
  updateRail()
}
function updateRail(){
  const cut=cutAt(s.frame)
  let current
  for(const b of $$('#rail button')){
    const on=b.hasAttribute('data-cam')?+b.dataset.cam===s.cam:+b.dataset.chapter===cut
    if(on)current=b
    if(on!==b.classList.contains('active')||!b.hasAttribute('aria-pressed'))active(b,on)
  }
  if(current){
    const sc=$('#rail'),p=current.getBoundingClientRect(),rect=sc.getBoundingClientRect()
    if(p.left<rect.left-1||p.right>rect.right+1)sc.scrollLeft+=p.left-rect.left-(rect.width-p.width)*.5
  }
  $$('#chapters [data-chapter]').forEach(b=>active(b,+b.dataset.chapter===cut))
}
function updateChrome(){
  const plate=mode==='plate'
  document.body.dataset.mode=mode
  for(const b of $$('#switch button')){
    active(b,b.dataset.mode===mode)
    if(b.dataset.mode==='object')b.disabled=broken
  }
  active($('#cut'),s.cut);active($('#follow'),s.follow)
  $('#paint').value=s.mode
  $('#see3').disabled=broken
  $('#angles').innerHTML=icon('camera')+'<b>K'+s.cam+'</b><span>'+esc(note(s.cam))+'</span>'+icon('down')
  $('#angles').title=note('camera')
  $('#angles').setAttribute('aria-label',note('camera')+' · K'+s.cam+' '+note(s.cam))
  mark($('#wide'),wide?'unwide':'wide',wide?'exit':'wide')
  mark($('#back'),plate?'prev':'prevf',plate?'prev2':'prev')
  mark($('#next'),plate?'next':'nextf',plate?'next2':'next')
  mark($('#play'),playing?'pause':'play',playing?'stop':'play')
  $('#follow').title=note('snap')
  img.alt=note(s.cam)+' · K'+s.cam
  let plaque=''
  if(plate)plaque=`<b>${pad(order.indexOf(s.cam)+1)} / 14</b><span>${note('topic')}</span>`
  if(mode==='object'){
    if(s.selected){
      const p=D.parts[s.selected-1]
      plaque=`<b>${p.key}</b><span>${esc(nameOf(p))}</span><button class="sq" data-act="clear" aria-label="${note('clear')}">${icon('x')}</button>`
    }else if(s.mode===2){
      plaque=`<i style="background:#60c9ad"></i><i style="background:#ffca63"></i><i style="background:#e67738"></i><span>${note('coded')}</span>`
    }else plaque=`<span>${note('pick')}</span>`
  }
  $('#plaque').innerHTML=plaque
}
function useCamera(k,standardCut=true){
  const [code,label,center,location,width]=D.views[k],eye=sub(location,center)
  Object.assign(s,{cam:k,center:center.slice(),width,distance:norm(eye),yaw:Math.atan2(eye[0],-eye[1]),tilt:Math.asin(eye[2]/norm(eye))})
  if(standardCut)s.cut=![0,7].includes(k)
  camMan=false
}
function homePlate(){
  dx=dy=0;zoomScale=1;plateTransform()
}
function plateTransform(){
  const ratio=Math.min(picture.clientWidth/16,picture.clientHeight/10)
  const boundx=Math.max(0,(16*ratio*zoomScale-picture.clientWidth)/2+Math.min(80,(zoomScale-1)*60))
  const boundy=Math.max(0,(10*ratio*zoomScale-picture.clientHeight)/2+Math.min(80,(zoomScale-1)*60))
  dx=limit(dx,-boundx,boundx);dy=limit(dy,-boundy,boundy)
  img.style.transform=`translate(${dx}px,${dy}px) scale(${zoomScale})`
  picture.style.cursor=zoomScale>1?'grab':'zoom-in'
}
function assignPlate(k){
  s.cam=k;s.frame=D.framesAt[k];s.selected=0;s.material=-1
  img.src=D.images['K'+k]
  img.alt=note(k)
  homePlate()
}
function selectCam(k,keep=false,quiet=false){
  if(k<0||k>13)return
  if(mode==='plate')assignPlate(k)
  else if(mode==='object'){
    if(!keep)halt()
    useCamera(k);s.follow=false;s.selected=0;s.solo=0;s.hide.clear()
    if(!keep)s.frame=D.framesAt[k]
    buildRail()
  }
  lastInfo=''
  if(tab==='parts')showParts()
  updateChrome();update(true);writeLocation()
  if(!quiet)topPage()
}
function showTab(id,reset=true){
  if(!tabList.includes(id))return
  tab=id
  for(const b of $$('#tabs button'))active(b,b.dataset.tab===tab)
  for(const a of $$('article'))a.hidden=a.id!==tab
  if(id==='past')showPast()
  if(id==='parts')showParts()
  if(id==='read'){lastInfo='';showStory(true);updateRail()}
  if(reset)scr.scrollTop=0
  writeLocation()
}
function showPast(){
  const rows=['≈ 1360 — 1450','≈ 1520','1816 — 1819','04.09.1842','1868','1868 →']
  const years=[1360,1525,1816,1842,1868,1868]
  const data=rows.map((x,i)=>{
    const k=i===0?'H20':i===4?'H34':''
    return `<div class="event"><time>${x}</time><h3>${note('a'+i)}</h3><p>${note('b'+i)}</p>${k?`<a class="photo" href="${home('study/'+k)}" ${extra}><img loading="lazy" src="${D.images[k]}" alt="${note('a'+i)}"><small>${k} ↗</small></a>`:''}
    <div class="jump">${i===5?action('cam8',note('8'),'camera'):link(home('time/'+years[i]),note('pastLink')+' · '+years[i])}</div></div>`
  }).join('')
  $('#past').innerHTML=`<div class="ref">SÜDTURM  /  1360–1868</div><h1>${note('history')}</h1>${data}
     <h3>${note('reports')}</h3><div class="caption">${note('sourcetext')}</div>${D.sources.map(([url,credit],i)=>`<a class="cite" href="${esc(url)}" ${extra}><span>${note('source'+i)}<small>${esc(credit)}</small></span>${icon('enter')}</a>`).join('')}`
}
function showParts(){
  const groups=D.groups.map(([ix,title,detail],n)=>{
    const j=n+1,part=D.parts.filter(p=>p.group===j),unfold=opened.has(j)
    const show=!s.hide.has(j)&&(!s.solo||s.solo===j)&&!part.every(p=>s.cut&&p.omit)
    const ctrl=mode==='object'?`<button class="solo ${s.solo===j?'active':''}" aria-pressed="${s.solo===j}" data-solo="${j}" title="${note('solo')} · ${note('g'+j)}">${note('solo')}</button>
      <button class="sq ${show?'':'off'}" data-hide="${j}" title="${note(show?'hide':'show')}" aria-label="${note(show?'hide':'show')} · ${note('g'+j)}">${icon(show?'eye':'off')}</button>`:''
    const list=unfold?`<div class="part"><div class="caption">${note('s'+j)}</div>${part.map(p=>`<button class="row ${s.selected===p.id?'active':''}" data-id="${p.id}" ${broken?'disabled':''}><b>${p.key}</b>${esc(nameOf(p))}${icon('clamp')}</button>`).join('')}</div>`:''
    return `<div class="group"><div class="groupbar"><button class="${unfold?'open':''}" aria-expanded="${unfold}" data-group="${j}">${icon('next')}<b>${ix}</b>${note('g'+j)}</button>${ctrl}</div>${list}</div>`
  }).join('')
  $('#parts').innerHTML=`<div class="ref">K001 — K104</div><h1>${note('index')}</h1><div class="caption">${note(broken?'off':'pickInfo')}</div>
    <div class="actions">${mode==='object'?action('all',note('all'),'eye')+action('clear',note('clear'),'x'):broken?'':action('here',note('here'),'box')}</div>${groups}`
}
function showDetail(){
  const part=D.parts[s.selected-1]
  if(!part||mode!=='object'){$('#details').innerHTML='';return}
  const material=s.material>=0?' · '+esc(matName(s.material)):''
  $('#details').innerHTML=`<div class="sep"></div><div class="ref">${part.key}   /   ${note(part.animated?'keyframes':'fixed')}</div>
   <h3 style="margin:10px 0">${esc(nameOf(part))}</h3><p>${esc(lang?note('s'+part.group):part.label)}</p>
   <div class="caption"><b>${part.polygons.toLocaleString()} ${note('mesh')}</b>${material}</div>
   <div class="actions">${action('focus',note('detail'),'clamp','strong')}${action('group',note('parts'),'more')}${action('clear',note('clear'),'x')}</div>`
}
function showStory(force=false){
  const k=s.cam,local=mode==='plate'||(mode==='object'&&!s.follow)
  const n=local?(k===4&&s.frame>=685?9:shotAt(k)):cutAt(s.frame)
  const id=[lang,k,n,s.selected,s.material,mode,s.follow,s.mode].join('|')
  if(!force&&id===lastInfo)return
  lastInfo=id
  const heading=n>=0?note('h'+n):note(k),copy=n>=0?note('p'+n):note('p'+k+'a')
  const kicker=mode==='movie'?note('filmHint'):note('topic')+'  /  '+(local?'K'+k:pad(n+1)+' · '+chapters[n][lang+1])
  const primary=mode==='plate'?action('lift',note('go'),broken?'movie':'play','strong')+action('past',note('facts'),'next'):
     mode==='movie'?action('here',note('here'),'box')+action('past',note('facts'),'next'):action('watch',note('watch'),'movie')+action('past',note('facts'),'next')
  $('#story').innerHTML=`<div class="ref">${esc(kicker)}</div><h1>${esc(heading)}</h1>
   <p>${esc(copy)}</p>${s.mode===2&&mode==='object'?`<div class="callout">${note('colors')}</div>`:''}
   ${mode==='plate'&&k===0?`<div class="callout">${note('extraNote')}</div>`:''}
   <div class="actions">${primary}</div>`
  showDetail()
  if(!$('#values').childElementCount||force){
    const quantities=['height','pull','angle','drum','haul','sway']
    $('#values').innerHTML=`<div class="sep"></div><h3>${note('readings')}</h3>
     <svg class="meter" viewBox="0 0 320 56" aria-hidden="true"><g stroke="#c6c5bb" stroke-width=".7" fill="none"><path d="M2 1V51H318M81 1V51M160 1V51M239 1V51M318 1V51M2 27.6H318M2 4.2H318"/></g><g id="curves"></g><path id="marker" stroke="#18303c" stroke-width="1.5"/></svg>
     <div class="miniLine"><span>0 s</span><span>21 s</span><span>42 s</span></div>
     <div>${quantities.map((q,i)=>`<div class="measure"><span>${i<2?'<i class="sample c'+i+'"></i>':''}${note(q)}</span><b id="r${i}"></b><small>${['m','m','°',note('turns'),'m','°'][i]}</small></div>`).join('')}</div>
     <div class="caption">${note('purpose')}</div>`
    $('#curves').innerHTML=['#b15f2e','#28747c'].map((c,k)=>`<path fill="none" stroke="${c}" stroke-width="2" d="${D.readings.map((v,j)=>j%6?'':(j?'L':'M')+(2+316*j/1008).toFixed(2)+' '+(51-11.7*v[k]).toFixed(2)).join('')}"/>`).join('')
    $('#chapters').innerHTML=`<div class="sep"></div><h3 style="margin-bottom:12px">${note('tour')}</h3>${chapters.map(([f,...titles],i)=>`<button data-chapter="${i}" class="row"><b>${when(f)}</b>${esc(titles[lang])}${icon('next')}</button>`).join('')}
        <div class="sep"></div><h3>${note('extra')}</h3><div class="jump">${link(home('study/H20'),'H20 · 1449')}${link(home('study/H34'),'H34 · 1868')}</div>`
  }
  updateMeasures()
}
function updateMeasures(){
  if(tab!=='read'||!$('#r0'))return
  const a=D.readings[s.frame-1]
  for(let i=0;i<6;i++){
    const t=(Math.abs(a[i])<.005?0:a[i]).toFixed(2)
    $('#r'+i).textContent=lang===2?t.replace('.',','):t
  }
  $('#marker').setAttribute('d','M'+(2+316*(s.frame-1)/1008).toFixed(2)+' 1 v54')
}


let gate=null,queued=false,afterZoom=0,storedSeek=null,videoInit=false
function fail3D(e){
  console.warn('Live 3D unavailable',String(e))
  broken=true;pending=null;renderer=null;gate=null;halt()
  $('#loading').hidden=true
  if(mode==='object'){mode='plate';assignPlate(s.cam)}
  translate();toast(note('off'))
}
async function ensure3D(){
  if(renderer)return renderer
  if(pending)return pending
  if(broken)return null
  $('#loading').hidden=false
  pending=(async()=>{
    gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false,preserveDrawingBuffer:true})
    if(!gl)throw Error('WebGL 2')
    if(!modelData)modelData=await readGeometry(D)
    renderer=craneRenderer(gl,D,modelData)
    return renderer
  })()
  try{return await pending}
  catch(e){fail3D(e);return null}
  finally{pending=null;$('#loading').hidden=true}
}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();fail3D('Context lost')})
canvas.addEventListener('webglcontextrestored',()=>{broken=false;updateChrome()})
function repaint(){
  if(mode!=='object'||!renderer||paintTick)return
  paintTick=requestAnimationFrame(()=>{
    paintTick=0
    if(mode!=='object'||!renderer)return
    const moving=playing||dragging||rangeDrag||performance.now()<afterZoom
    if(gate){
      const state=gl.clientWaitSync(gate,0,0)
      if(state===gl.TIMEOUT_EXPIRED){repaint();return}
      gl.deleteSync(gate);gate=null
    }
    try{
      renderer.render(s,moving)
      gate=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0)
      gl.flush()
      lastPaint=s.frame
    }catch(e){fail3D(e)}
  })
}
function update(force=false){
  const j=cutAt(s.frame)
  if(mode==='object'&&s.follow&&(j!==lastCut||s.cam!==D.cues[j][1])){useCamera(D.cues[j][1]);force=true}
  if(mode==='movie'&&j!==lastCut)force=true
  if(force||j!==lastCut){
    updateChrome();updateRail();lastCut=j
  }
  if(tab==='read'){showStory();updateMeasures()}
  if(mode==='movie')nowText()
  if(mode==='plate'){
    $('#clock').innerHTML=`<b>K${s.cam}</b><span>　/　${note('frame')} ${s.frame}</span>`
    plateTransform()
  }else{
    $('#clock').innerHTML=`<b>${when(s.frame,true)}</b><span>　/　${note('frame')} ${pad(s.frame,4)}</span>`
    $('#seek').value=s.frame
    $('#seek').setAttribute('aria-valuetext',note('frame')+' '+s.frame)
    $('#ticks').style.setProperty('--at',100*(s.frame-1)/(D.frames-1)+'%')
  }
  repaint()
}
function halt(){
  playing=false;seq++
  if(!movie.paused)movie.pause()
  mark($('#play'),'play','play')
  if(renderer&&mode==='object')repaint()
}
function play(){
  if(mode!=='object'||!renderer)return
  if(playing){halt();writeLocation();return}
  if(s.frame>=D.frames)s.frame=1
  const key=++seq
  start=performance.now();f0=s.frame;playing=true
  mark($('#play'),'pause','stop')
  function tick(now){
    if(key!==seq||!playing||mode!=='object')return
    const f=limit(f0+Math.floor((now-start)*24*speed/1000),f0,D.frames)
    if(f!==s.frame||now===start){s.frame=f;update()}
    if(f>=D.frames){halt();writeLocation();update(true)}
    else requestAnimationFrame(tick)
  }
  tick(start)
}
function setFollow(yes){
  s.follow=yes
  if(yes){
    useCamera(D.cues[cutAt(s.frame)][1])
    s.selected=0;s.material=-1;s.hide.clear();s.solo=0
  }
  buildRail();update(true);writeLocation()
}
function free(){
  if(s.follow)setFollow(false)
  camMan=true
}
function jump(frame){
  halt()
  s.frame=limit(Math.round(frame),1,D.frames)
  update();writeLocation()
}
function chapter(j){
  if(!chapters[j])return
  halt()
  if(mode==='movie'){
    s.frame=chapters[j][0]
    seekMovie(s.frame)
  }else if(mode==='plate'){
    if(broken){assignPlate(D.cues[j][1])}
    else {void enter('object',{frame:chapters[j][0],follow:true});return}
  }else{
    s.frame=chapters[j][0];setFollow(true)
  }
  update(true);writeLocation();topPage()
}
function nowText(){
  const line=D.captions.reduce((last,q)=>q[0]<=s.frame?q:last,D.captions[0])
  const txt=line[lang+1]
  if($('#live').textContent!==txt)$('#live').textContent=txt
}
function filmTracks(){
  if(!movie.querySelector('track')){
    for(const [i,langID] of languages.entries()){
      const track=document.createElement('track')
      const format=f=>when(f)+'.'+pad(Math.round((f-1)%24*1000/24),3)
      const cues=D.captions.map(([f,...text],j)=>format(f)+' --> '+format(D.captions[j+1]?.[0]||D.frames)+' line:79% size:85%\n'+text[i]).join('\n\n')
      track.kind='subtitles';track.srclang=langID;track.label=['中文','English','Deutsch'][i]
      track.src='data:text/vtt;charset=utf-8,'+encodeURIComponent('WEBVTT\n\n'+cues+'\n\n')
      movie.append(track)
    }
  }
  const fullScreen=document.fullscreenElement===movie||movie.webkitDisplayingFullscreen
  for(const track of movie.querySelectorAll('track')){
    track.track.mode=fullScreen&&lang&&track.srclang===languages[lang]?'showing':'disabled'
  }
  nowText()
}
document.addEventListener('fullscreenchange',filmTracks)
movie.addEventListener('webkitbeginfullscreen',filmTracks)
movie.addEventListener('webkitendfullscreen',filmTracks)
function seekMovie(f){
  storedSeek=limit((f-1)/24,0,41.959)
  if(movie.readyState>=1){
    movie.currentTime=storedSeek;storedSeek=null
  }
}
movie.addEventListener('loadedmetadata',()=>{
  if(storedSeek!==null)movie.currentTime=storedSeek
  storedSeek=null;filmTracks()
})
movie.addEventListener('error',()=>{if(mode==='movie'){toast(note('failed'));$('#details').innerHTML=`<div class="callout">${note('failed')}</div>`}})
movie.addEventListener('timeupdate',()=>{
  if(mode!=='movie'||storedSeek!==null)return
  s.frame=limit(1+Math.floor(movie.currentTime*24+1e-5),1,D.frames)
  update();writeLocation()
})
movie.addEventListener('pause',()=>{if(mode==='movie')writeLocation()})
async function enter(target,options={}){
  if(!modes.includes(target))return
  if(target==='object'&&broken){toast(note('off'));return}
  halt()
  const previous=mode
  if(target==='object'){
    const token=seq
    const r=await ensure3D()
    if(!r||token!==seq)return
    mode='object';s.solo=0;s.hide.clear();s.selected=0;s.material=-1
    s.frame=options.frame??s.frame
    const following=options.follow??(previous==='movie')
    s.follow=following
    const k=following?D.cues[cutAt(s.frame)][1]:options.cam??s.cam
    useCamera(k)
    if(options.cut!==undefined)s.cut=options.cut
    if(options.paint!==undefined)s.mode=options.paint
    if(options.selected){
      s.selected=options.selected
      if(D.parts[s.selected-1].omit)s.cut=false
    }
    if(broken)return
  }else if(target==='plate'){
    const k=options.cam??(mode==='movie'?D.cues[cutAt(s.frame)][1]:s.cam)
    mode=target;assignPlate(k)
  }else{
    mode=target
    s.frame=options.frame??1
    if(!videoInit){
      movie.src=D.movie;movie.poster=D.images.K0
      movie.addEventListener('loadeddata',filmTracks,{once:true})
      videoInit=true;movie.preload='metadata'
    }
    seekMovie(s.frame)
    if(options.autoplay)movie.play().catch(()=>{})
  }
  document.body.dataset.mode=mode;lastInfo='';lastCut=-1
  updateChrome();buildRail();showTab(options.tab||'read');update(true);writeLocation()
  if(options.top!==false)topPage()
  if(options.autoplay&&target==='object')play()
}
function selectId(id,mat=-1,focus=false){
  if(mode!=='object'||!renderer||id<0||id>D.parts.length)return
  const p=D.parts[id-1]
  s.selected=id;s.material=mat
  if(p&&s.cut&&p.omit)s.cut=false
  if(p){s.hide.delete(p.group);if(s.solo!==p.group)s.solo=0}
  if(s.follow)setFollow(false)
  if(focus&&id){
    const target=renderer.focus(s.frame,id)
    s.width=target.width;s.center=target.center
    s.distance=limit(s.width*1.04,.65,38)
    camMan=true
  }
  if(tab==='parts')showParts()
  if(tab==='read'&&p&&!narrow())scr.scrollTop=0
  update(true);writeLocation()
}
function groupVisibility(id,only){
  free()
  if(only){
    s.solo=s.solo===id?0:id
    s.hide.delete(id)
    if(s.solo===3)s.cut=false
  }else if(s.hide.has(id)||(s.solo&&s.solo!==id)||(id===3&&s.cut)){
    s.hide.delete(id);s.solo=0
    if(id===3)s.cut=false
  }else{
    if(s.solo===id)s.solo=0
    if(!D.parts.some(p=>p.group!==id&&!s.hide.has(p.group)&&(!s.cut||!p.omit)))return
    s.hide.add(id)
  }
  if(!D.parts.some(p=>renderer.visible(p,s)))s.hide.clear()
  if(s.selected&&!renderer.visible(D.parts[s.selected-1],s))s.selected=0
  showParts();update(true);writeLocation()
}
function resetView(){
  if(mode==='plate')homePlate()
  if(mode==='object'){
    useCamera(s.cam,false);s.selected=0;s.material=-1
    update(true)
  }
  writeLocation()
}
function wideView(){
  wide=!wide;document.body.classList.toggle('wide',wide)
  window.scrollTo(0,0)
  update(true)
}
function controlsHelp(){
  const a=[['plate','paperHelp'],['object','modelHelp'],['tour','trackHelp'],['download',D.online?'onlineHelp':'offlineHelp']]
  openBox(note('help'),`<div class="helpgrid">${a.map(([k,text])=>`<div><h3>${note(k)}</h3><p>${note(text)}</p></div>`).join('')}</div>
  <div class="sep"></div><p>${note('extraNote')}</p>
  <div class="jump">${link(D.download,note('download'),'dl')}${link(home('places'),note('origin'))}
  ${link('https://github.com/g5n-dev/koelner-dom','GitHub')}</div>`)
}
function openBox(header,body){
  halt()
  $('#inside').innerHTML=body;$('.dialog-head h2').textContent=header
  box.showModal();box.scrollTop=0
}
$('#angles').onclick=()=>{
  openBox(note('camera'),`<div class="cards">${order.map(k=>`<button data-cam="${k}"><span class="tile ${s.cam===k?'active':''}"><img alt="" src="${D.images['T'+k]}"><b>K${k}</b></span>${note(k)}</button>`).join('')}</div>`)
}
$('.dialog-head button').onclick=()=>box.close()
box.addEventListener('click',e=>{
  const b=box.getBoundingClientRect()
  if(e.clientX<b.x||e.clientX>b.right||e.clientY<b.y||e.clientY>b.bottom)box.close()
})
$('#lang').onchange=e=>{lang=Math.max(0,languages.indexOf(e.target.value));translate();writeLocation(true)}
$('#paint').onchange=e=>{s.mode=+e.target.value;update(true);writeLocation()}
$('#help').onclick=controlsHelp
$('#wide').onclick=wideView
$('#reset').onclick=resetView
$('#cut').onclick=()=>{
  free();s.cut=!s.cut
  if(s.selected&&D.parts[s.selected-1].omit&&s.cut)s.selected=0
  if(s.solo===3&&s.cut)s.solo=0
  if(!D.parts.some(p=>renderer.visible(p,s)))s.hide.clear()
  if(tab==='parts')showParts()
  update(true);writeLocation()
}
$('#see3').onclick=()=>enter('object')
$('#follow').onclick=()=>setFollow(!s.follow)
$('#play').onclick=play
$('#speed').onchange=e=>{
  const resume=playing;halt();speed=Number(e.target.value)
  if(resume)play()
}
$('#seek').oninput=e=>jump(+e.target.value)
$('#seek').addEventListener('pointerdown',()=>{rangeDrag=true;halt()})
window.addEventListener('pointerup',()=>{if(rangeDrag){rangeDrag=false;repaint()}})
window.addEventListener('pointercancel',()=>{rangeDrag=false;dragging=false;repaint()})
function step(dir){
  if(mode==='plate')selectCam(order[(order.indexOf(s.cam)+dir+order.length)%order.length],false,true)
  if(mode==='object')jump(s.frame+dir)
}
$('#back').onclick=()=>step(-1)
$('#next').onclick=()=>step(1)
function save(){
  const a=document.createElement('a')
  if(mode==='plate'){
    a.href=D.images['K'+s.cam];a.download='Domkran_K'+s.cam+'_'+D.framesAt[s.cam]+'.webp'
  }else if(mode==='object'&&renderer){
    halt()
    renderer.render(s,false)
    a.href=canvas.toDataURL('image/png')
    a.download='Domkran_K'+s.cam+'_'+pad(s.frame,4)+'.png'
  }else return
  document.body.append(a);a.click();a.remove()
}
$('#save').onclick=save
document.addEventListener('click',async e=>{
  const b=e.target.closest('button')
  if(!b||b.disabled)return
  const d=b.dataset
  if(d.mode){if(mode!==d.mode)await enter(d.mode);return}
  if(d.tab){showTab(d.tab);return}
  if(d.chapter!==undefined){chapter(+d.chapter);return}
  if(d.cam!==undefined){
    if(box.open)box.close()
    selectCam(+d.cam)
    return
  }
  if(d.group){
    const id=+d.group
    if(opened.has(id))opened.delete(id);else opened.add(id)
    showParts()
    const btn=$('[data-group="'+id+'"]')
    if(btn)btn.focus({preventScroll:true})
    return
  }
  if(d.hide)return groupVisibility(+d.hide,false)
  if(d.solo)return groupVisibility(+d.solo,true)
  if(d.id){
    const p=D.parts[+d.id-1]
    if(mode!=='object')await enter('object',{cam:[0,7,1,0,8,2,1,2,6,4,1][p.group],top:false})
    if(mode!=='object')return
    halt()
    showTab('read');selectId(p.id,-1,true);topPage()
    return
  }
  if(!d.act)return
  switch(d.act){
    case 'clear':selectId(0);break
    case 'focus':halt();selectId(s.selected,s.material,true);topPage();break
    case 'all':s.hide.clear();s.solo=0;s.cut=false;s.selected=0;free();showParts();update(true);writeLocation();break
    case 'group':{
      const id=D.parts[s.selected-1].group
      opened.add(id);showTab('parts')
      const el=$('[data-id="'+s.selected+'"]')
      if(el)el.scrollIntoView({block:'center',behavior:reduced()?'instant':'smooth'})
      break
    }
    case 'past':showTab('past');break
    case 'here':await enter('object');break
    case 'cam8':await enter('plate',{cam:8});break
    case 'lift':await enter(broken?'movie':'object',{frame:1,follow:true,autoplay:true});break
    case 'watch':await enter('movie',{frame:1,autoplay:true});break
  }
})

let zoomTimer=0
function zoom(factor,px=0,py=0){
  if(mode==='plate'){
    const z=zoomScale;zoomScale=limit(z*factor,1,9)
    dx=px-(px-dx)*zoomScale/z;dy=py-(py-dy)*zoomScale/z
    plateTransform();return
  }
  if(!renderer||mode!=='object')return
  free()
  const w=s.width;s.width=limit(w/factor,.127,125)
  if(lastPaint)s.center=add(s.center,mul(renderer.screenShift(px,py),s.width/w-1))
  afterZoom=performance.now()+115
  repaint()
  clearTimeout(zoomTimer);zoomTimer=setTimeout(repaint,156)
}
$('#plus').onclick=()=>zoom(1.25)
$('#minus').onclick=()=>zoom(.8)
const points=new Map()
let lastPointer=null,firstPointer=null,lastTap=null,hasMoved=false,skipPick=false
function values(pt){
  const v=Array.from(points.values())
  if(v.length<2)return {x:pt.x,y:pt.y,r:0}
  const [a,b]=v
  return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,r:Math.hypot(a.x-b.x,a.y-b.y)}
}
function local(x,y){
  const r=stage.getBoundingClientRect();return [x-r.left-r.width/2,y-r.top-r.height/2]
}
function pauseFocus(id,material){
  halt()
  if(tab!=='read')showTab('read')
  selectId(id,material,true)
}
for(const zone of [picture,canvas]){
  zone.addEventListener('wheel',e=>{
    e.preventDefault()
    zoom(Math.exp(-limit(e.deltaY*(e.deltaMode?15:1),-164,164)*.00187),...local(e.clientX,e.clientY))
  },{passive:false})
  zone.oncontextmenu=e=>e.preventDefault()
  zone.addEventListener('pointerdown',e=>{
    if(e.button>2)return
    zone.setPointerCapture(e.pointerId)
    if(!points.size){
      hasMoved=false;firstPointer={x:e.clientX,y:e.clientY};skipPick=e.button!==0||e.shiftKey
    }
    points.set(e.pointerId,{x:e.clientX,y:e.clientY})
    if(points.size>1)skipPick=true
    lastPointer=values({x:e.clientX,y:e.clientY})
  })
  zone.addEventListener('pointermove',e=>{
    if(!points.has(e.pointerId))return
    points.set(e.pointerId,{x:e.clientX,y:e.clientY})
    const p=values({x:e.clientX,y:e.clientY}),u=p.x-lastPointer.x,v=p.y-lastPointer.y
    if(!hasMoved&&points.size===1&&Math.hypot(firstPointer.x-p.x,firstPointer.y-p.y)<4)return
    hasMoved=true;dragging=true;zone.classList.add('grabbing')
    if(p.r>1&&lastPointer.r>1)zoom(p.r/lastPointer.r,...local(p.x,p.y))
    if(mode==='plate'){dx+=u;dy+=v;plateTransform()}
    if(mode==='object'&&renderer&&lastPaint){
      free()
      if(points.size>1||e.shiftKey||e.buttons===2||e.buttons===4)s.center=add(s.center,renderer.screenShift(u,v))
      else{
        s.yaw-=u*.0075;s.tilt=limit(s.tilt+v*.006,-1.557,1.557)
        s.distance=Math.max(s.distance,s.width*1.11,2.)
      }
      repaint()
    }
    lastPointer=p
  })
  function release(e){
    if(!points.delete(e.pointerId))return
    if(points.size){
      lastPointer=values(points.values().next().value);return
    }
    dragging=false;zone.classList.remove('grabbing')
    if(!hasMoved&&!skipPick&&e.type==='pointerup'){
      const x=e.clientX,y=e.clientY
      const now=performance.now()
      const second=lastTap&&now-lastTap.t<370&&Math.hypot(x-lastTap.x,y-lastTap.y)<22
      lastTap={t:now,x,y}
      if(mode==='plate'){
        if(zoomScale<=1)zoom(2.1,...local(x,y))
        else if(second)homePlate()
      }else if(renderer){
        halt()
        const h=renderer.pick(x,y)
        if(h&&second)pauseFocus(h.id,h.material)
        else{
          if(h&&tab==='past')showTab('read')
          selectId(h?.id||0,h?.material??-1)
        }
      }
    }
    repaint()
  }
  zone.addEventListener('pointerup',release)
  zone.addEventListener('pointercancel',release)
  zone.addEventListener('lostpointercapture',release)
}
new ResizeObserver(()=>{repaint();plateTransform()}).observe(stage)
document.addEventListener('visibilitychange',()=>{if(document.hidden)halt()})
window.addEventListener('keydown',e=>{
  if(box.open||e.altKey||e.metaKey||e.ctrlKey||e.target.matches('input,select,video'))return
  if(e.key==='Escape'){
    if(wide)wideView()
    else if(s.selected)selectId(0)
    return
  }
  if(mode==='movie')return
  if(e.code==='Space'&&mode==='object'&&(!e.target.closest('button,a')||e.target.closest('#rail,#play,#back,#next,#switch'))){e.preventDefault();play();return}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();step(e.key==='ArrowRight'?1:-1)}
  if(e.key==='+'||e.key==='=')zoom(1.25)
  if(e.key==='-')zoom(.8)
  if(e.key==='r'||e.key==='R')resetView()
  if(e.key==='f'||e.key==='F')wideView()
})
async function route(){
  const parts=location.hash.slice(1).split('/')
  function val(i,lo,hi,defaultValue){
    const v=Number(parts[i])
    return Number.isInteger(v)&&v>=lo&&v<=hi?v:defaultValue
  }
  const tab=tabList.includes(parts.at(-1))?parts.at(-1):'read'
  if(parts[0]==='part'){
    const id=val(1,1,104,1),p=D.parts[id-1]
    const cam=id>90?12:id>76?1:id>62?13:id>44?4:id>42?12:id>41?4:id>39?6:id>=27&&id<=30?11:
      id>30?([1,2,3][(id-31)%3]):id===21?10:id===22?11:id===20||id===17?9:[0,7,1,0,8,2,1,2,6,4,1][p.group]
    assignPlate(cam)
    await enter('object',{cam,frame:D.framesAt[cam],top:false,selected:id})
    if(renderer){selectId(id,-1,true);writeLocation(true)}
    else if(broken){opened.add(p.group);showTab('parts')}
  }else if(parts[0]==='view'){
    const cam=val(1,0,13,0)
    assignPlate(cam)
    await enter('object',{tab,cam,frame:val(2,1,D.frames,D.framesAt[cam]),cut:!!val(3,0,1,![0,7].includes(cam)),
         paint:val(4,0,2,0),selected:val(5,0,104,0),top:false})
  }else if(parts[0]==='movie')await enter('movie',{frame:val(1,1,1009,1),tab,top:false})
  else await enter('plate',{cam:val(1,0,13,0),tab,top:false})
}
window.addEventListener('hashchange',route)
translate()
route()

