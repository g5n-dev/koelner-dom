// Film time is counted from zero, scene frames from one. Display actual decoded
// timestamps when available. The source frame index comes from frame.py.
const cinema=$('#cinema'),movie=$('#movie'),screenBox=$('#screen')
let reel='H',filmFrame=1,mode='film',shotNow='H01',panelKey='facts',loaded='',waitingSeek=0
let fromPath='',playCallback=null,wantsPlay=false
const currentShot=()=>DB.shots[shotNow]
const maxFrame=()=>DB.frames[reel].length
const sourceF=()=>DB.frames[reel][filmFrame-1]
function matchModel(){
 const shot=currentShot()
 if(shot.src==='01')return 'history/'+sourceF()
 if(shot.src==='02')return 'assembly/'+sourceF()
 if(shot.src==='06')return shot.id==='H25'?'view/F2':'view/F1'
 return 'view/A1'
}
const atTime=t0=>clamp(Math.floor(t0*24+.0002)+1,1,maxFrame())
function drawControls(){
 $('#reels').innerHTML=['H','A'].map(k=>`<button data-reel="${k}" aria-pressed="${k===reel}">${titleOf(k)}</button>`).join('')
 $('#cinemaModes').innerHTML=['film','study'].map(k=>`<button data-mode="${k}" aria-pressed="${mode===k}">${ico(k==='film'?'film':'split')}${t(k==='film'?'watchMode':'studyMode')}</button>`).join('')+`<button id="fit" class="icbtn" data-full="1"></button>`
 $('#playControls').innerHTML=iconBtn('play',t('play'),'id="togglePlay"')+
 `<input id="seek" aria-label="${t('timeline')}" type="range" min="1" step="1" max="${maxFrame()}" value="${filmFrame}">
 <output id="duration"></output><span class="stepKeys">${iconBtn('prevframe',t('prevFrame'),'data-delta="-1"')}${iconBtn('nextframe',t('nextFrame'),'data-delta="1"')}</span>`+
 iconBtn('speaker',t('mute'),'id="sound"')+
 `<select id="pace" aria-label="${tr('速度','Speed','Geschwindigkeit')}">${[.25,.5,.75,1,1.25,1.5,2].map(k=>`<option value="${k}">${k}×</option>`).join('')}</select>`+
 iconBtn('full',t('full'),'data-full="1"')
 $('#pace').value=String(movie.playbackRate)
 $('#pace').onchange=e=>{movie.playbackRate=Number(e.target.value)}
 $('#togglePlay').onclick=togglePlay
 $('#sound').onclick=()=>movie.muted=!movie.muted
 $('#seek').oninput=e=>setPlaybackFrame(Number(e.target.value),false)
 $('#seek').onchange=syncAddress
 $('#seek').onpointerdown=()=>{wantsPlay=!movie.paused;movie.pause()}
 $('#seek').onpointerup=()=>{if(wantsPlay)play();wantsPlay=false}
 $('#seek').onpointercancel=()=>{wantsPlay=false}
 $('#inspectorTabs').innerHTML=[['facts','information'],['listBox','shotlist'],['components','parts']].map(([k,l])=>`<button data-pane="${k}" aria-pressed="${panelKey===k}">${t(l)}</button>`).join('')
 audioState();playState();fitState()
}
function stripContent(){
 const shots=clip(reel)
 $('#stripWindow').innerHTML=shots.map(s=>`<button data-shot="${s.id}" aria-label="${esc(s.id+' '+shotTitle(s))}" title="${esc(shotTitle(s))}">${picture(s.id,'','thumb')}<i>${s.id}</i></button>`).join('')
 let chap=0
 $('#listBox').innerHTML=shots.map(s=>{
   let head=''
   if(reel==='H'&&chap!==s.chapter){
    head=`<h4>${pad(s.chapter)}<span>${esc(locale?shotLabel(s):s.section)}</span></h4>`
    chap=s.chapter
   }
   return head+`<button data-shot="${s.id}"><b>${s.id}</b><span>${esc(shotTitle(s))}</span><small>${timecode(s.a).slice(0,5)}</small></button>`
 }).join('')
 activeStrip(true)
}
function activeStrip(center){
 for(const e of $$('#cinema [data-shot]')){
   const curr=e.dataset.shot===shotNow
   e.setAttribute('aria-pressed',curr)
   if(!curr)continue
   const sc=e.parentNode
   if(sc.id==='stripWindow'){
     if(center||e.offsetLeft<sc.scrollLeft||e.offsetLeft+e.clientWidth>sc.scrollLeft+sc.clientWidth-10)
       sc.scrollLeft=e.offsetLeft-sc.clientWidth*.5+e.clientWidth*.5
   }else if(sc.id==='listBox'&&panelKey==='listBox'){
     if(center||e.offsetTop<sc.scrollTop||e.offsetTop+e.clientHeight>sc.scrollTop+sc.clientHeight)
       sc.scrollTop=e.offsetTop-sc.clientHeight*.45
   }
 }
 $('#prevShot').disabled=currentShot().n===1
 $('#nextShot').disabled=currentShot().b===maxFrame()
}
function drawShot(){
 const s=currentShot(),e=yearOf(s.year),info=$('#facts')
 const x=reel==='A'&&s.n>1&&s.n<28?DB.steps[s.n-2]:null
 const refs=e.refs.slice()
 const file=s.master?'Koelner_Dom_Master.blend':'Koelner_Dom.blend'
 const label=tr('在工程内定位','Find this frame','Bild im Projekt')
 const note=s.note?`<div lang="zh-Hans" class="notebox">${esc(s.note)}</div>`:''
 const projectLink=`<a href="${getFile(s.master?'master':'base')}" ${newTab} class="blend">${ico('model')}${file} ${ico('external')}</a>`
 const interactive=mode==='film'?`<button class="thin" data-mode="study">${ico('split')}${t('viewFrame')}　${s.study}</button>`:`<button class="thin" data-mode="film">${ico('play')}${t('filmHere')}</button>`
 const methods=x?`<h4>${t('step')} ${pad(x.n)}　/　26</h4><p lang="zh-Hans">${esc(x.how)}</p><div class="eventActions"><button class="thin" data-code="${x.n}">${ico('source')}${t('source')}</button>${pageRef(x.detail)}</div>`:''
 const pano=e.photos.length?localEntry('panorama',t('visit'),e.photos[0]):''
 const artist=s.id==='H16'?localEntry('figures',t('figures'),'F05-body'):''
 $('#cinemaTitle').textContent=s.id+'　/　'+shotTitle(s)
 info.innerHTML=`<div class="titleBlock"><small class="dateCode">${esc(shotLabel(s))}</small>
 <h3>${esc(shotTitle(s))}</h3><p>${esc(shotCaption(s))}</p></div>
 <div class="eventActions">${interactive}${pageRef(s.page)}${reel==='H'?craneAt(e.y):''}</div>
 <h4>${label}</h4>${projectLink}
 <dl class="facts">
 <dt>${t('scene')} ${s.sc}</dt><dd>
 <form id="goto" class="goto"><label for="frameNumber">${t('frame')}</label><input id="frameNumber" inputmode="numeric" type="number" min="1" max="${maxFrame()}" value="${filmFrame}" required>${iconBtn('pointer',t('go'),'type="submit"').replace('type="button" ','')}</form></dd>
 <dt>${t('picture')} ${s.src}</dt><dd>${t('frame')} <b id="underFrame">${sourceF()}</b></dd>
 <dt>${s.id} · IN / OUT</dt><dd>${s.a}–${s.b}</dd>
 <dt>${t('viewFrame')}</dt><dd>${s.study} · ${s.lens.toFixed(2)} mm</dd></dl>
 <div class="eventActions"><a id="modelFrame" class="thin" ${newTab} href="${esc(site('guide',matchModel()))}">${ico('model')}${['01','02'].includes(s.src)?tr('在三维导览中查看此帧','Open this frame in 3D','Dieses Bild in 3D öffnen'):t('guide')} ${ico('external')}</a>${sheetRef(x?x.drawing:e.drawing)}</div>
 ${note}${methods}
 <h4>${t('real')}　/　${esc(yTime(e))}</h4>
 <p>${esc(yText(e))}</p><div class="eventActions">${detailBtn('e'+s.year,t('more'))}${pano}${artist}</div>
 ${drawer(t('references')+' · '+refs.length,sourceList(refs))}`
 $('#frameNumber').onfocus=()=>{if(mode==='film'&&!movie.paused)togglePlay()}
 $('#goto').onsubmit=event=>{
   event.preventDefault()
   const f=Number($('#frameNumber').value)
   if(mode==='study')setMode('film',f)
   else setPlaybackFrame(f,true)
   $('#frameNumber').blur()
 }
 info.scrollTop=0
 const txt=$('#translation')
 txt.hidden=!locale
 txt.innerHTML=locale?`<span>${esc(shotCaption(s))}</span>`:''
 activeStrip(false)
 drawNote()
}
function drawNote(){
 const s=currentShot()
 const description=mode==='study'?tr('拖动分界线，点选构件。放大后可拖动画面。','Drag to compare. Pick a part. Pan when zoomed.','Trennlinie ziehen, Bauteil wählen. Vergrößerte Ansicht verschieben.'):
  tr('方向键逐帧查看　·　空格播放或暂停','Arrow keys step one frame · Space plays or pauses','Pfeiltasten für Einzelbilder · Leertaste für Start und Pause')
 $('#filmNote').innerHTML=`<div><b>${s.id}</b>　${esc(shotTitle(s))}</div><span id="frameAt"></span><small>${description}</small>`
}
function updateFrame(f,redraw=false){
 filmFrame=clamp(Math.round(f),1,maxFrame())
 const s=currentShot()
 if(redraw||filmFrame<s.a||filmFrame>s.b||s.r!==reel){
   shotNow=frameAt(reel,filmFrame).id
   drawShot()
 }
 if(!$('#seek'))return
 const seen=currentShot(),at=timecode(filmFrame)
 $('#frameAt').textContent=t('scene')+' '+seen.sc+'　·　'+t('frame')+' '+filmFrame+'　/　'+at
 $('#underFrame').textContent=sourceF()
 const link=$('#modelFrame'),dest=site('guide',matchModel())
 if(link.getAttribute('href')!==dest)link.setAttribute('href',dest)
 if(document.activeElement!==$('#frameNumber'))$('#frameNumber').value=filmFrame
 $('#duration').textContent=at
 $('#seek').value=filmFrame
 $('#seek').setAttribute('aria-valuetext',at)
 $('#seek').style.setProperty('--progress',(filmFrame-1)*100/(maxFrame()-1)+'%')
}
function setPlaybackFrame(f,pausing=true){
 f=clamp(Math.round(f),1,maxFrame())
 if(pausing)movie.pause()
 waitingSeek=f
 updateFrame(f)
 if(movie.readyState>0&&loaded===reel){
   movie.currentTime=f===1?0:(f-1+.2)/24
   if(!movie.seeking)waitingSeek=0
 }
 if(pausing)syncAddress()
}
function syncAddress(){
 if(inCinema())pageChange(mode==='film'?`film/${reel}/${filmFrame}`:`study/${shotNow}${selection?'/'+selection:''}`)
}
function playState(){
 if(!$('#togglePlay'))return
 const name=movie.paused?'play':'pause'
 setIcon($('#togglePlay'),name,t(name))
 $('#bigPlay').hidden=!movie.paused||movie.error!=null
 $('#movieBox').classList.toggle('playing',!movie.paused)
}
function audioState(){
 if(!$('#sound'))return
 setIcon($('#sound'),movie.muted?'mute':'speaker',t(movie.muted?'speaker':'mute'))
}
function watchFrame(){
 if(playCallback!==null||!movie.requestVideoFrameCallback)return
 const bind=(dt,meta)=>{
   playCallback=null
   if(mode==='film'&&inCinema()&&!waitingSeek&&!movie.paused&&!movie.seeking)
     updateFrame(atTime(meta.mediaTime))
   if(!movie.paused&&mode==='film'&&inCinema())watchFrame()
 }
 playCallback=movie.requestVideoFrameCallback(bind)
}
function stopWatch(){
 if(playCallback!==null&&movie.cancelVideoFrameCallback)movie.cancelVideoFrameCallback(playCallback)
 playCallback=null
}
function play(){
 if(!inCinema()||mode!=='film')return
 if(movie.ended&&filmFrame>=maxFrame())setPlaybackFrame(1,false)
 movie.play().catch(e=>{if(e.name!=='AbortError')playState()})
}
function togglePlay(){
 if(movie.paused)play()
 else{
   // The playback clock can lead the last frame sent to the compositor.
   // Snap to that displayed frame before accepting the next frame command.
   const freeze=filmFrame
   stopWatch()
   setPlaybackFrame(freeze)
   playState()
 }
}
function videoError(){
 $('#movieError').textContent=tr('影片未能载入。仍可打开同机位对照。','The film could not load. Camera comparisons remain available.','Film konnte nicht geladen werden. Der Bildvergleich bleibt verfügbar.')
 $('#movieError').hidden=false
 $('#bigPlay').hidden=true
}
function ensureFilm(f,start){
 if(loaded!==reel){
  movie.pause()
  $('#movieError').hidden=true
  movie.controls=false
  movie.poster=img(shotNow,'color')
  loaded=reel
  movie.preload='auto'
  movie.src=media(reel)
  movie.load()
 }
 setPlaybackFrame(f)
 if(start)play()
}
function setMode(kind,f=0,start=false,chosen=0){
 const s=currentShot()
 if(mode==='film')movie.pause()
 mode=kind
 const fil=mode==='film'
 cinema.classList.toggle('still',!fil)
 $('#studyBox').hidden=$('#objectControls').hidden=fil
 $('#movieBox').hidden=$('#playControls').hidden=!fil
 for(const b of $$('[data-mode]',$('#cinemaModes')))b.setAttribute('aria-pressed',b.dataset.mode===kind)
 if(fil){
  clearStudy()
  const where=f||filmFrame
  updateFrame(where,true)
  ensureFilm(where,start)
  if(panelKey==='components')openPanel('facts')
 }else{
  updateFrame(s.study,true)
  setupStudy(s.id,chosen)
  if(panelKey==='components')drawParts()
 }
 syncAddress()
}
function openPanel(name){
 if(name==='components'&&mode==='film')setMode('study')
 panelKey=name
 for(const b of $$('#inspectorTabs button')){
   const active=b.dataset.pane===name
   b.setAttribute('aria-pressed',active)
   byId(b.dataset.pane).hidden=!active
 }
 if(name==='listBox')activeStrip(true)
}
function goShot(k,playNow=false,obj=0){
 const s=DB.shots[k]
 if(!s)return
 if(s.r!==reel){openDesk(k,mode,0,playNow,'facts',obj);return}
 if(mode==='study'){
    shotNow=k
    setMode('study',s.study,false,obj)
 }else{
   const run=!movie.paused||playNow
   setPlaybackFrame(s.a)
   if(run)play()
 }
 activeStrip(true)
 if(matchMedia('(max-width:950px)').matches)$('#desk').scrollTop=0
}
function deskLanguage(){
 drawControls();stripContent()
 updateFrame(filmFrame,true)
 if(mode==='study'){
   const pct=activeView?.pct||54
   activeView=makeSplit($('#studyBox'),shotNow,pct)
   drawPickControls()
   activeView.paint(selection)
   activeView.anchors(pickMode==='measure'?pickPoints:partPoint?[partPoint]:[])
   drawParts()
 }
 openPanel(panelKey)
}
function openDesk(k,kind='film',f=0,playNow=false,panel='facts',obj=0){
 const s=DB.shots[k]
 if(!s)return
 menu(false);autoTime(false)
 hideDialog($('#lookup'));hideDialog($('#library'));hideDialog($('#lightbox'))
 const before=inCinema()
 if(!before)fromPath=location.hash.slice(1).match(/^(?:film|study)\//)?'lab':location.hash.slice(1)
 else movie.pause()
 lift(cinema)
 shotNow=k;reel=s.r
 filmFrame=kind==='study'?s.study:(f||s.a)
 drawControls();stripContent()
 panelKey=panel
 setMode(kind,filmFrame,playNow,obj)
 openPanel(panel)
 $('#desk').scrollTop=0;activeStrip(true)
}
function fitState(){
 const big=!!(document.fullscreenElement||document.webkitFullscreenElement||cinema.classList.contains('wide'))
 for(const e of $$('#cinema [data-full]'))setIcon(e,big?'shrink':'full',t(big?'shrink':'full'))
 setIcon($('#fit'),big?'shrink':'full',t(big?'shrink':'full'))
 if(activeView)requestAnimationFrame(activeView.shape)
}
async function fitScreen(){
 try{
   if(cinema.classList.contains('wide'))cinema.classList.remove('wide')
   else if(document.fullscreenElement)await document.exitFullscreen()
   else if(document.webkitFullscreenElement)document.webkitExitFullscreen()
   else if(screenBox.requestFullscreen)await screenBox.requestFullscreen()
   else if(screenBox.webkitRequestFullscreen)screenBox.webkitRequestFullscreen()
   else cinema.classList.add('wide')
 }catch{cinema.classList.toggle('wide')}
 fitState()
}
function deskKeys(e){
 if(e.ctrlKey||e.altKey||e.metaKey||e.target.matches('input,select,textarea,[role="slider"]'))return
 const k=e.key.toLowerCase()
 if(k===' '&&e.target.tagName==='BUTTON'&&e.target.closest('#inspector'))return
 if(k==='f')fitScreen()
 else if(k==='m'&&mode==='film')movie.muted=!movie.muted
 else if(k==='c')setMode(mode==='film'?'study':'film')
 else if(k===' '&&mode==='film')togglePlay()
 else if(['arrowright','arrowleft',',','.'].includes(k)){
  const dir=['arrowright','.'].includes(k)?1:-1
  if(e.shiftKey||mode==='study')goShot(keyOf(reel,currentShot().n+dir))
  else setPlaybackFrame(filmFrame+dir)
 }else return
 e.preventDefault()
}
movie.addEventListener('loadedmetadata',()=>{
 if(mode==='film'&&loaded===reel&&waitingSeek)setPlaybackFrame(waitingSeek,false)
})
movie.addEventListener('seeked',()=>{
 if(mode!=='film'||!inCinema()||movie.seeking||loaded!==reel)return
 const live=atTime(movie.currentTime)
 if(waitingSeek&&Math.abs(live-waitingSeek)>1)return
 const f=waitingSeek||live
 waitingSeek=0;updateFrame(f)
 if(movie.paused)syncAddress()
})
movie.addEventListener('timeupdate',()=>{
 if(!movie.requestVideoFrameCallback&&mode==='film'&&!movie.paused&&!waitingSeek&&!movie.seeking&&inCinema())updateFrame(atTime(movie.currentTime))
})
movie.addEventListener('play',()=>{playState();watchFrame()})
movie.addEventListener('pause',()=>{
 stopWatch();playState()
 if(!inCinema()||mode!=='film')return
 if(!waitingSeek&&!movie.seeking&&!movie.ended&&loaded===reel)updateFrame(atTime(movie.currentTime))
 syncAddress()
})
movie.addEventListener('ended',()=>{
 if(mode==='film'&&inCinema()){updateFrame(maxFrame());syncAddress()}
})
movie.addEventListener('volumechange',audioState)
movie.addEventListener('error',videoError)
movie.onclick=$('#bigPlay').onclick=togglePlay
$('#prevShot').onclick=()=>goShot(keyOf(reel,currentShot().n-1))
$('#nextShot').onclick=()=>goShot(keyOf(reel,currentShot().n+1))
$('#copy').onclick=()=>{syncAddress();copyText(location.href)}
document.addEventListener('fullscreenchange',fitState)
document.addEventListener('webkitfullscreenchange',fitState)
cinema.addEventListener('close',()=>{
 stopWatch();movie.pause();clearStudy()
 cinema.classList.remove('wide')
 if(/^(#film|#study)\//.test(location.hash))pageChange(fromPath||'home')
})
