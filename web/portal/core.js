const DB=JSON.parse(document.getElementById('catalog').textContent)
const $=q=>document.querySelector(q)
const $$=(q,r=document)=>Array.from(r.querySelectorAll(q))
const byId=id=>document.getElementById(id)
const esc=s=>String(s).replace(/[<>'"&]/g,x=>'&#'+x.charCodeAt(0)+';')
const pad=(v,d=2)=>String(v).padStart(d,'0')
const num=v=>Number(v).toLocaleString('en-US')
const clamp=(x,a,b)=>Math.min(Math.max(x,a),b)
const exists=(ob,k)=>Object.prototype.hasOwnProperty.call(ob,k)
const reduced=()=>matchMedia('(prefers-reduced-motion:reduce)').matches
const motion=()=>reduced()?'instant':'smooth'
const ico=(name)=>`<svg viewBox="0 0 24 24" aria-hidden="true" class="ico" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><use href="#${name}"/></svg>`
const iconBtn=(name,label,extra='')=>`<button type="button" class="icbtn" title="${esc(label)}" aria-label="${esc(label)}" ${extra}>${ico(name)}</button>`
const setIcon=(btn,k,label)=>{btn.innerHTML=ico(k);btn.title=label;btn.setAttribute('aria-label',label)}
const img=(key,folder='art')=>DB.archive+'/'+folder+'/'+key+'.webp'
const picture=(key,alt='',folder='art')=>`<img loading="lazy" decoding="async" draggable="false" src="${img(key,folder)}" alt="${esc(alt)}">`
const newTab='target="_blank" rel="noopener"'
const remote=(url,tag,css='')=>`<a href="${esc(url)}" ${newTab} class="${css}">${tag}${ico('external')}</a>`
const join=(a,b)=>a&&b?a+'　·　'+b:a||b
const ALPHA=['zh','en','de']
let locale=0
const t=k=>DB.labels[k]?.[locale]||k
const tr=(zh,en,de)=>[zh,en,de][locale]
const timecode=v=>[Math.floor((v-1)/1440),Math.floor((v-1)/24)%60,(v-1)%24].map(i=>pad(i)).join(':')
const keyOf=(r,j)=>r+pad(j)
const shotTitle=s=>locale?s.tr[locale-1][1]:s.name
const shotCaption=s=>locale?s.tr[locale-1][2]:s.text
const shotLabel=s=>locale?s.tr[locale-1][0]:s.date
const yearOf=y=>DB.events.find(q=>q.y===Number(y))
const yTitle=e=>locale?e.tr[locale-1][1]:e.title
const yTime=e=>locale?e.tr[locale-1][0]:e.time
const yText=e=>locale?e.tr[locale-1][2]:e.text
const slideTitle=p=>p[[1,3,4][locale]]
const clip=r=>Object.values(DB.shots).filter(s=>s.r===r)
const frameAt=(r,f)=>clip(r).find(x=>x.b>=f)||clip(r).at(-1)
const titleOf=r=>t(r==='H'?'historyFilm':'assembly')
const episodeLink=(s,label=shotTitle(s),mode='play')=>`<button class="thin" data-${mode}="${s.id}">${ico(mode==='play'?'play':'split')}<b>${s.id}</b> ${esc(label)}</button>`
const github=DB.repo
const release=github+'/releases/download/'+DB.tag+'/'
const onlineNames={
 base:'Koelner_Dom.blend',master:'Koelner_Dom_Master.blend',navigator:'Koelner_Dom_Navigator.zip',edit:'Koelner_Dom_Edit.zip',
 H:'Koelner_Dom_History.mp4',A:'Koelner_Dom_Assembly.mp4',
 handbook:'Koelner_Dom_Handbook.pdf',atlas:'Koelner_Dom_Atlas.pdf',
 guide:'Koelner_Dom_Guide.zip',figures:'Koelner_Dom_Choir.zip',panorama:'Koelner_Dom_Panorama.zip',
 archive:'Koelner_Dom_Archive.zip',plates:'Koelner_Dom_Stills.zip',index:'Koelner_Dom_Index.zip',
 study:'Koelner_Dom_Study.glb',models:'Koelner_Dom_glTF.zip',cad:'Koelner_Dom_Drawings.zip',crane:'Koelner_Dom_Crane.zip'
}
const localNames={
 base:onlineNames.base,master:onlineNames.master,navigator:onlineNames.navigator,edit:'Koelner_Dom_Edit.blend',H:'科隆大教堂_营建史.mp4',A:'科隆大教堂_分步装配.mp4',
 handbook:'科隆大教堂_营建史与建模手册.pdf',atlas:'科隆大教堂_建筑图集_A2.pdf',
 guide:'科隆大教堂_互动导览.html',figures:'科隆大教堂_柱像图鉴.html',panorama:'科隆大教堂_时光全景.html',
 study:'通用模型/Dom_Study.glb',models:'通用模型/',plates:'建筑图像/',sculpt:'精雕选图/',index:'重建与索引/',cad:'矢量图纸/index.html',drawing:'矢量图纸/index.html',crane:'科隆大教堂_南塔吊机.html',K:'科隆大教堂_南塔吊运.mp4',kran:'Koelner_Dom_Kran.blend'
}
const getFile=k=>DB.local?localNames[k]:release+onlineNames[k]
const media=r=>DB.local?localNames[r]:'media/'+(r==='H'?'history':'assembly')+'.mp4'
const site=(k,hash='')=>(DB.local?localNames[k]:k+'/index.html')+(k==='crane'&&locale?'?lang='+ALPHA[locale]:'')+(hash?'#'+hash:'')
const readingRoom=(n=1,kind='handbook')=>(DB.local?'阅览室':'reader')+'/index.html#'+kind+'/'+n
const pageRef=(n,kind='handbook',txt='')=>`<a class="thin" href="${readingRoom(n,kind)}" ${newTab}>${ico('book')}${txt||t(kind==='handbook'?'guidePg':'atlas')} <b>p. ${n}</b></a>`
const localEntry=(id,label,hash='')=>remote(site(id,hash),label,'thin')
const craneAt=(y,label=t('crane'))=>[1360,1449,1525,1816,1842,1848,1868].includes(y)?localEntry('crane',label,y===1449||y===1525?'plate/0/read':'plate/0/past'):''
const stageRef=(target,label=tr('三维模型','3D model','3D-Modell'))=>localEntry('guide',label,target)
const sheetRef=id=>id?localEntry('drawing',join(tr('线稿','Drawing','Zeichnung'),id),id):''
const detailBtn=(k,label)=>`<button class="thin" data-read="${k}">${ico('book')}${label}</button>`
function sourceList(tags){
 return '<ul class="sources">'+tags.map(k=>{
   const [name,href,page]=DB.sources[k]
   return `<li><b>${esc(k)}</b>${remote(href,esc(name))}${pageRef(page,'handbook',' ')}</li>`
 }).join('')+'</ul>'
}
const stats=entries=>`<dl class="facts">${entries.filter(Boolean).map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`
const drawer=(label,body,expanded=false)=>`<details${expanded?' open':''}><summary>${label}${ico('plus')}</summary><div>${body}</div></details>`
const fileSize=()=>DB.local?'2560 × 1440':'1280 × 720'
const tm=id=>byId(id)
const pageChange=(path,insert=false)=>{
 try{
   const url=new URL(window.location.href)
   url.hash=path
   history[insert?'pushState':'replaceState'](null,'',url)
 }catch{}
}
const toSection=(id,instant=false)=>byId(id)?.scrollIntoView({behavior:instant?'instant':motion(),block:'start'})
const openDlg=()=>{
 const list=$$('dialog[open]')
 return list.find(e=>e.contains(document.activeElement))||list.at(-1)
}
const inCinema=()=>byId('cinema').open
const hideDialog=el=>{if(el?.open)el.close()}
function lift(el,focus){
 if(!el.open)el.showModal()
 if(focus)focus.focus({preventScroll:true})
}
let tipId
function tell(body){
 let toast=$('#message')
 const target=openDlg()||document.body
 if(toast.parentElement!==target)target.appendChild(toast)
 toast.textContent=body
 toast.classList.add('show')
 clearTimeout(tipId)
 tipId=setTimeout(()=>toast.classList.remove('show'),2400)
}
async function copyText(str){
 try{
   if(!navigator.clipboard)throw Error('clipboard')
   await navigator.clipboard.writeText(str)
   tell(t('copied'))
 }catch{
   const area=document.createElement('textarea')
   area.value=str;area.readOnly=true;area.style.cssText='position:fixed;left:0;top:0;opacity:0'
   ;(openDlg()||document.body).append(area)
   area.select()
   let success=false
   try{success=document.execCommand('copy')}catch{}
   area.remove()
   if(success)tell(t('copied'))
   else window.prompt(t('sharing'),str)
 }
}
function initLabels(){
 document.documentElement.lang=['zh-Hans','en','de'][locale]
 document.body.dataset.lang=ALPHA[locale]
 document.title=t('title')+' · '+t('brand')
 $('#lang').value=$('#captionLanguage').value=ALPHA[locale]
 $$('[data-l]').forEach(b=>b.textContent=t(b.dataset.l))
 $$('[data-icon]').forEach(b=>b.innerHTML=ico(b.dataset.icon))
 $$('[data-label]').forEach(b=>{
   const a=t(b.dataset.label)
   b.setAttribute('aria-label',a);b.title=a
 })
 $('#needle').placeholder=t('needle')
 $('#needle').setAttribute('aria-label',t('needle'))
}
function renderLang(n=0){
 locale=clamp(n,0,2)
 initLabels()
 initHome()
 if(inCinema())deskLanguage()
}
function labelShot(x){
 return `<em>${esc(shotLabel(x))}</em> <span>${esc(shotTitle(x))}</span>`
}
