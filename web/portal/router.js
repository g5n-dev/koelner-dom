// Both the local archive and the static edition support links to specific frames.
function gotoSection(id,anchor=id,instant=false){
 for(const el of $$('dialog[open]'))el.close()
 pageChange(anchor)
 toSection(id,instant)
}
function route(instant=false){
 const [where,key,extra]=location.hash.slice(1).split('/')
 if(where==='study'&&exists(DB.shots,key)){
   openDesk(key,'study',0,false,Number(extra)?'components':'facts',Number(extra)||0)
 }else if(where==='film'&&['H','A'].includes(key)){
   const f=clamp(Math.floor(Number(extra)||1),1,DB.frames[key].length)
   openDesk(frameAt(key,f).id,'film',f)
 }else if(where==='gallery'){
   if(inCinema())hideDialog(cinema)
   galleryAt(Math.max(0,DB.gallery.findIndex(p=>p[0]===key)),false)
 }else if(where==='time'&&key){
   const i=DB.events.findIndex(e=>e.y===Number(key))
   if(i>=0)eventAt(i)
   gotoSection('time',location.hash.slice(1),instant)
 }else if(where==='build'&&key){
   workIx=clamp(Math.floor(Number(key)||1),1,26)
   drawStep()
   gotoSection('build','build/'+workIx,instant)
 }else if(where==='home'||chapters.includes(where))gotoSection(where,where,instant)
 else if(!where){for(const el of $$('dialog[open]'))el.close()}
}
function dispatch(e){
 const b=e.target.closest('button,a')
 if(!b||b.disabled)return
 const d=b.dataset
 if($('#mast').classList.contains('menuOpen')&&b!==$('#hamb'))menu(false)
 if(b.closest('#found')&&!d.keyword)hideDialog($('#lookup'))
 if(d.exit!==undefined)hideDialog(b.closest('dialog'))
 else if(b.tagName==='A'){
   if(b.getAttribute('href')?.startsWith('#')){
    e.preventDefault()
    const id=b.getAttribute('href').slice(1)
    if(id.startsWith('gallery/'))galleryAt(0)
    else if(id==='home'||chapters.includes(id))gotoSection(id)
   }
   return
 }else if(d.time){
   eventAt(DB.events.findIndex(e=>e.y===Number(d.time)))
   gotoSection('time','time/'+d.time)
 }else if(d.era!==undefined)eventAt(DB.events.findIndex(e=>e.part===Number(d.era)))
 else if(d.pic!==undefined){closeView=Number(d.pic)===1;drawEvent()}
 else if(d.art)openArt(d.art)
 else if(d.ix!==undefined)galleryAt(Number(d.ix))
 else if(d.gallery)galleryAt(DB.gallery.findIndex(p=>p[0]===d.gallery))
 else if(d.demo){demo=d.demo;drawDemo()}
 else if(d.study)openDesk(d.study,'study',0,false,d.obj?'components':'facts',Number(d.obj)||0)
 else if(d.play)openDesk(d.play,'film',0,true)
 else if(d.step){
   workIx=Number(d.step);drawStep(false)
   pageChange('build/'+workIx)
 }else if(d.code)sourceCode(Number(d.code))
 else if(d.fn)sourceCode(Number(d.n),Number(d.fn))
 else if(d.read){
   if(mode==='film'&&inCinema())movie.pause()
   if(d.read==='sources')sourcesDialog()
   else if(d.read==='about')about()
   else if(d.read.startsWith('e'))readEvent(d.read.slice(1))
 }else if(d.keyword){
   $('#needle').value=d.keyword;$('#needle').focus();findNeedle()
 }else if(d.pane)openPanel(d.pane)
 else if(d.reel&&d.reel!==reel)openDesk(d.reel+'01',mode,1,mode==='film'&&!movie.paused,panelKey)
 else if(d.shot)goShot(d.shot)
 else if(d.mode&&d.mode!==mode)setMode(d.mode)
 else if(d.delta)setPlaybackFrame(filmFrame+Number(d.delta))
 else if(d.zoom!==undefined)activeView?.zoom(Number(d.zoom))
 else if(d.tool)changeTool(d.tool)
 else if(d.part!==undefined)choosePart(Number(d.part))
 else if(d.full)fitScreen()
}
document.addEventListener('click',dispatch)
for(const id of ['lang','captionLanguage'])byId(id).onchange=e=>{
 let code=ALPHA.indexOf(e.target.value)
 if(code<0)return
 try{localStorage.setItem('KD.atlas.language',ALPHA[code])}catch{}
 renderLang(code)
}
document.addEventListener('keydown',e=>{
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'&&!openDlg()){
   e.preventDefault();search();return
 }
 const dialog=openDlg()
 if(dialog===cinema){
  if(cinema.classList.contains('wide')&&e.key==='Escape'){e.preventDefault();fitScreen()}
  else deskKeys(e)
  return
 }
 if(dialog===$('#lightbox')&&galleryPos>=0){
   if(['ArrowLeft','ArrowRight'].includes(e.key)){
     galleryAt(galleryPos+(e.key==='ArrowLeft'?-1:1));e.preventDefault()
   }
   return
 }
 if(dialog)return
 if(e.key==='Escape'){menu(false);autoTime(false)}
 if(e.target.matches('input,select,textarea,button,[role="slider"]'))return
 if(e.key==='/'){e.preventDefault();search()}
})
for(const dlg of $$('dialog')){
 dlg.addEventListener('click',e=>{
   if(e.target!==dlg||dlg===cinema)return
   const r=dlg.getBoundingClientRect()
   if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dlg.close()
 })
}
$('#lightbox').onclose=()=>{if(location.hash.startsWith('#gallery/'))pageChange('places')}
$('#stripWindow').onwheel=e=>{
 if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){e.preventDefault();$('#stripWindow').scrollLeft+=e.deltaY}
}
window.addEventListener('resize',()=>{
 activeView?.shape()
 if(inCinema())activeStrip(true)
 if(window.innerWidth>890)menu(false)
})
window.addEventListener('hashchange',()=>route(false))
let preferred=''
try{preferred=localStorage.getItem('KD.atlas.language')}catch{}
const langParam=new URLSearchParams(location.search).get('lang')
renderLang(Math.max(0,ALPHA.indexOf(langParam||preferred)))
if(location.hash)route(true)
if(DB.preview){
 const el=document.createElement('b')
 el.className='draft'
 el.textContent='LOCAL PROOF'
 document.body.appendChild(el)
}
