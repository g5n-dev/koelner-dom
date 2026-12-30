const chapters=['time','lab','places','build','files']
const featured=['H20','H08','H16','H33','H44','A16']
let ev=7,closeView=false,interval=0,demo='H20',workIx=15
function initHome(){
 $('#nav').innerHTML=chapters.map((id,i)=>`<a href="#${id}">${t(['navH','navS','navP','navB','navD'][i])}</a>`).join('')
 $('#watchButtons').innerHTML=`<button class="goldBtn" data-play="H01">${ico('play')}${t('watch')}<small>04:15</small></button><button class="outlineBtn" data-play="A01">${ico('play')}${t('assembly')}<small>01:52</small></button>`
 changeLight($('#home').classList.contains('daytime'))
 const groups=[DB.parts,['The early churches','The Gothic choir','An unfinished cathedral','Back to work','War and repair','A living cathedral'],['Die frühen Kirchen','Der gotische Chor','Der unfertige Dom','Der Weiterbau','Krieg und Wiederaufbau','Der Dom heute']][locale]
 $('#eras').innerHTML=groups.map((x,i)=>`<button data-era="${i}"><em>${pad(i+1)}</em>${x}</button>`).join('')
 $('#ticks').innerHTML=DB.events.map(e=>`<b class="${DB.events.find(a=>a.part===e.part)===e?'big':''}"></b>`).join('')
 drawEvent()
 $('#complete').innerHTML=t('seeAll')+ico('pointer')
 $('#openGallery').innerHTML=t('gallery')+'　42 '+ico('pointer')
 $('#aFilm').innerHTML=t('stepFilm')+'　01:52 '+ico('play')
 drawDemo()
 drawPortals()
 drawStep()
 drawFiles()
 highlightNav()
}
function changeLight(day){
 const b=$('#light')
 if(day&&!$('#day').getAttribute('src'))$('#day').src=$('#day').dataset.src
 $('#home').classList.toggle('daytime',day)
 b.setAttribute('aria-pressed',day)
 b.innerHTML=ico(day?'moon':'sun')+t(day?'moon':'sun')
}
function highlightNav(){
 $('#mast').classList.toggle('pinned',window.scrollY>24)
 const active=chapters.filter(id=>byId(id).getBoundingClientRect().top<=110).at(-1)
 for(const a of $$('#nav a'))a.classList.toggle('here',a.hash==='#'+active)
}
function menu(open){
 $('#nav').classList.toggle('mobileMenu',open)
 $('#mast').classList.toggle('menuOpen',open)
 $('#hamb').setAttribute('aria-expanded',open)
 setIcon($('#hamb'),open?'closer':'menu',t(open?'close':'menu'))
}
function autoTime(doIt){
 clearInterval(interval);interval=0
 if(doIt)interval=setInterval(()=>{
   if(document.hidden||openDlg())return
   if(ev>=47){autoTime(false);return}
   eventAt(ev+1,false)
 },5500)
 $('#autotime').innerHTML=ico(interval?'pause':'play')+t(interval?'pause':'auto')
}
function eventAt(v,manual=true){
 if(manual)autoTime(false)
 ev=clamp(Math.round(v),0,47)
 drawEvent()
 if(manual&&!openDlg())pageChange('time/'+DB.events[ev].y)
}
function drawEvent(){
 const e=DB.events[ev],imgEl=$('#evImage')
 $('#year').value=ev
 $('#year').setAttribute('aria-valuetext',yTime(e)+' '+yTitle(e))
 $('#yearControl').style.setProperty('--x',ev*100/47+'%')
 $('#eventCounter').textContent=pad(ev+1)+' / 48'
 $('#prevYear').disabled=ev===0
 $('#nextYear').disabled=ev===47
 $('#autotime').innerHTML=ico(interval?'pause':'play')+t(interval?'pause':'auto')
 const mark=$('[data-era="'+e.part+'"]')
 $$('#eras button').forEach(k=>k.setAttribute('aria-pressed',k===mark))
 if(mark&&$('#eras').scrollWidth>$('#eras').clientWidth){
  const bar=$('#eras')
  const x=mark.getBoundingClientRect().x-bar.getBoundingClientRect().x+bar.scrollLeft
  bar.scrollLeft=x-bar.clientWidth*.5+mark.clientWidth*.5
 }
 $('#pictureMode').innerHTML=e.detail?['site','detail'].map((k,v)=>`<button type="button" data-pic="${v}" aria-pressed="${!!v===closeView}">${t(k)}</button>`).join(''):''
 $('#pictureMode').hidden=!e.detail
 const art=(closeView&&e.detail?'j':'h')+e.y
 imgEl.src=img(art);imgEl.alt=yTitle(e)
 $('#largeEvent').dataset.art=art
 const notes=locale?e.tr[locale-1][2]:e.text
 const first=DB.shots[e.shots[0]]
 $('#eventText').innerHTML=`<small class="dateCode">${esc(yTime(e))}</small>
 <h3>${esc(yTitle(e))}</h3>
 <p>${esc(notes)}</p>
 <div class="eventActions">${detailBtn('e'+e.y,t('more'))}${stageRef('year/'+e.y,'3D')}${first?episodeLink(first,t('openfilm')):''}${e.photos.length?localEntry('panorama',t('visit'),e.photos[0]):''}${craneAt(e.y)}</div>
 <div class="refLabel">${t('scene')} 01 / 07　·　${t('frame')} ${e.rec}　·　${t('yearHint')} ${e.y}</div>`
}
function drawDemo(){
 const s=DB.shots[demo]
 $('#demoBox').replaceChildren()
 makeSplit($('#demoBox'),demo,42,false)
 $('#demoArticle').innerHTML=`<div class="refLabel">${demo}　 /　 ${timecode(s.study)}　 /　 ${s.lens.toFixed(1)} mm</div>
 <h3>${esc(shotTitle(s))}</h3><p>${tr('左右拉动分界线，看相同机位下的素模与成片。进入镜头后，点一块石头就能找到它在 Blender 里的名字。','Drag the line between the solid model and the rendered frame. Open the shot and select a stone to find its name in Blender.','Ziehen Sie die Trennlinie zwischen Modell und Filmbild. Öffnen Sie die Aufnahme und wählen Sie einen Stein, um seinen Namen in Blender zu erfahren.')}</p>
 <div class="buttons"><button class="goldBtn" data-study="${demo}">${ico('spot')}${t('pick')}</button><button class="textlink" data-play="${demo}">${ico('play')}${t('openfilm')}</button></div>`
 $('#demos').innerHTML=featured.map(k=>`<button data-demo="${k}" aria-pressed="${demo===k}">${picture(k,shotTitle(DB.shots[k]),'thumb')}<span>${k}</span></button>`).join('')
}
function drawPortals(){
 const items=[
 ['guide','r13',tr('绕行双塔，剖开屋架，按年代给石材着色。','Orbit the towers, make a section and colour the masonry by date.','Türme umkreisen, Schnitte legen und Bauphasen einfärben.'),'3D　 /　WEBGL'],
 ['panorama','r04',tr('站在同一个位置，看唱诗班与中殿如何接通。','Stand in one spot as the choir and nave finally meet.','Von derselben Stelle sehen, wie Chor und Langhaus zusammenfinden.'),'360°　 /　22 '+tr('站 · 76 幅','STOPS · 76 VIEWS','ORTE · 76 BILDER')],
 ['figures','s03',tr('近看十四尊柱像，分解彼得手中的钥匙与衣褶。','Study fourteen figures and take apart the model of Peter.','14 Figuren betrachten und das Modell des Petrus zerlegen.'),'14　 /　112 '+tr('图版','PLATES','TAFELN')],
 ['drawing','r27',tr('对齐八个年代的南立面，分层查构件和尺寸。','Align eight historic south elevations and isolate the elements.','Acht Südansichten vergleichen und einzelne Bauteile isolieren.'),'24　 /　SVG + DXF']]
 $('#portals').innerHTML=items.map(([k,im,desc,n])=>`<a class="portal ${k}" href="${esc(site(k))}" ${newTab}>
 <div>${picture(im,t(k))}<b>${ico('external')}</b></div><small class="refLabel">${n}</small>
 <h3>${t(k)}</h3><p>${desc}</p></a>`).join('')
 const movie=esc(site('crane','movie/1/read'))
 $('#rig').innerHTML=`<a class="rigArt" href="${esc(site('crane','plate/13/read'))}" ${newTab}>${picture('domkran',t('crane'))}<span>K13　 /　${tr('踏轮内侧','Inside the wheel','Im Tretrad')}</span></a>
   <div class="rigText"><small class="refLabel">SÜDTURM　·　${t('crane')}</small>
   <h3>${tr('一块石料如何上塔？','How did the stone get up there?','Wie kam der Stein auf den Turm?')}</h3>
   <p>${tr('跟着工人的脚步走进踏轮。剖开木架，看卷筒收绳，再换到臂端，观察石块怎样落到垫木上。传动和人物动作按史料线索推演。','Step inside a treadwheel. Open up the frame, follow the rope to the boom and watch the stone land. This reconstruction proposes one possible drive and sequence of movements.','Ins Tretrad steigen, das Gerüst öffnen und das Seil bis zur Spitze verfolgen. Antrieb und Bewegungsablauf im Modell sind eine mögliche Rekonstruktion.')}</p>
   <div class="buttons"><a href="${esc(site('crane','view/0/1/0/0/0/read'))}" class="goldBtn" ${newTab}>${ico('model')}${tr('打开三维吊机','Open the 3D crane','3D-Kran öffnen')}</a>
   <a href="${movie}" ${newTab} class="textlink">${ico('play')}${tr('看吊运','Watch the lift','Den Hub ansehen')}<small>00:42</small></a></div></div>`
}
function drawStep(scroll=true){
 const x=DB.steps[workIx-1],s=DB.shots[x.key],list=$('#stepList')
 if(list.dataset.locale!==String(locale)){
   list.dataset.locale=locale
   list.innerHTML=DB.steps.map(v=>`<button data-step="${v.n}"><i>${pad(v.n)}</i><span>${esc(shotTitle(DB.shots[v.key]))}</span>${ico('next')}</button>`).join('')
 }
 $$('button',list).forEach((b,i)=>b.setAttribute('aria-pressed',i===workIx-1))
 if(scroll){
  const el=list.children[workIx-1]
  if(list.scrollHeight>list.clientHeight)list.scrollTop=el.offsetTop-list.clientHeight/2+el.clientHeight/2
  else list.scrollLeft=el.offsetLeft-list.clientWidth/2+el.clientWidth/2
 }
 $('#stepText').innerHTML=`<div class="stepArt"><button data-study="${s.id}" aria-label="${t('studyMode')}">${picture(s.id,shotTitle(s),'color')}<b>${ico('split')}${t('studyMode')}</b></button></div>
 <article><small class="refLabel">${t('step')} ${pad(workIx)} / 26　 ·　 ${num(x.number)} ${t('number')}</small>
 <h3>${esc(locale?shotTitle(s):x.title)}</h3>
 <p>${esc(locale?shotCaption(s):x.how)}</p>
 <div class="eventActions"><button class="thin" data-code="${x.n}">${ico('source')}${t('source')}</button>${stageRef('step/'+x.n,'3D')}${episodeLink(s,t('openfilm'))}${pageRef(x.page)}</div></article>`
}
function drawFiles(){
 const m=$('#method')
 m.innerHTML=`<div class="opening">${tr('两部短片从不同的顺序看这座教堂。','Two films follow different orders.','Zwei Filme, zwei Reihenfolgen.')}</div>
 <p>${tr('营建史跟随史料，分步装配跟随模型。后者用 26 步搭起今天的教堂，没有照搬中世纪的施工次序。','The first follows the evidence through time. The second builds today’s cathedral in 26 modelling steps. The medieval builders worked in a different sequence.','Der erste Film folgt den historischen Quellen. Der zweite baut den heutigen Dom in 26 Modellschritten auf. Im Mittelalter war die Baufolge anders.')}</p>
 <p>${tr('工程以米为单位。早期建筑、施工现场、人物、彩窗和部分战损为推演。尺寸适合研究模型，不能代替现场测绘。','The model uses metres. Early structures, building sites, sculpture, glazing and parts of the war damage are interpretations. Consult measured surveys for actual dimensions.','Das Modell verwendet Meter. Frühe Bauten, Baustellen, Figuren, Verglasung und Teile der Kriegsschäden sind Annäherungen. Für genaue Maße ist ein Bauaufmaß erforderlich.')}</p>
 <div class="eventActions">${remote(readingRoom(3),tr('翻阅手册','Read handbook · 中文','Handbuch lesen · 中文'),'thin')}${remote(readingRoom(2,'atlas'),tr('翻阅图集','View plates · 中文','Tafeln ansehen · 中文'),'thin')}${detailBtn('sources',t('sources')+' · 95')}${detailBtn('about',t('comment'))}</div>`
 const main=[
 ['base',tr('基础版工程','Standard project','Standardprojekt'),'14 '+tr('场景','scenes','Szenen')],
 ['master',tr('精雕版工程','Master project','Detailfassung'),'17 '+tr('场景','scenes','Szenen')],
 ['navigator',tr('Blender 侧栏 · 年份与构件','Blender panel · dates and parts','Blender-Leiste · Zeiten und Bauteile'),'ZIP'],
 ['study',tr('教堂双时间线 · 轻量版','Cathedral · two tracks, compact','Dom · zwei Sequenzen, kompakt'),'GLB'],
 ['models',tr('营建史、装配与吊机','History, assembly and crane','Baugeschichte, Aufbau & Kran'),'GLB · 3D'],
 ['edit',tr('剪辑工程与字幕','Film edit and titles','Schnitt und Titel'),'VSE'],
 ['H',t('historyFilm'),'04:15 · MP4'],
 ['A',t('assembly'),'01:52 · MP4'],
 ...(DB.local?[['kran',t('crane'),'BLEND'],['K',tr('南塔吊运','The lift','Der Hub'),'00:42 · MP4'],['crane',tr('吊机互动图版','Crane study','Kranstudie'),'3D · HTML']]:[['crane',t('crane'),'BLEND · 3D · MP4']]),
 ['handbook',t('handbook'),'235 p. · PDF'],
 ['atlas',t('atlas'),'24 × A2 · PDF'],
 ['cad',t('drawing'),'24 × A1 · DXF'],
 ['guide',t('guide'),'3D · HTML'],
 ['figures',t('figures'),'3D · HTML'],
 ['panorama',t('panorama'),'360° · 8K'],
 ['plates',tr('建筑图像','Architecture','Architektur'),(DB.local?'34':'42')+' × PNG'],
 ...(DB.local?[['sculpt',tr('精雕选图','Choir sculptures','Chorfiguren'),'8 × PNG']]:[]),
 ['index',tr('重建与索引','Scripts and indexes','Skripte und Register'),'PY · CSV · SRT'],
 ...(DB.local?[]:[['archive',tr('离线放映与镜头档案','Offline film atlas','Filmatlas für unterwegs'),'HTML · ZIP']])]
 $('#downloads').innerHTML=main.map(([k,title,desc])=>`<a href="${esc(getFile(k))}" ${newTab} class="fileRow"><span>${esc(title)}</span><b>${desc}</b>${ico(DB.local?'external':'get')}</a>`).join('')
 $('#repo').href=github;$('#repo').innerHTML='GitHub '+ico('external')
 $('#foot').innerHTML=`<div>KÖLNER DOM <i></i> 313 — 2026</div>${remote(DB.archive+'/text.html',tr('图文索引','Illustrated index','Bildregister'),'textlink')} ${remote(github+'/releases/tag/'+DB.tag,'GitHub　/　'+DB.tag,'textlink')}
 <a class="textlink" href="#home">${t('toTop')}${ico('pointer')}</a>`
}
$('#light').onclick=()=>changeLight(!$('#home').classList.contains('daytime'))
$('#hamb').onclick=()=>menu(!$('#mast').classList.contains('menuOpen'))
$('#year').oninput=e=>eventAt(+e.target.value)
$('#prevYear').onclick=()=>eventAt(ev-1)
$('#nextYear').onclick=()=>eventAt(ev+1)
$('#autotime').onclick=()=>{
 if(!interval&&ev===47)eventAt(0)
 autoTime(!interval)
}
$('#complete').onclick=()=>openDesk('H01','study',0,false,'listBox')
$('#aFilm').onclick=()=>openDesk('A01','film',1,true)
window.addEventListener('scroll',highlightNav,{passive:true})
