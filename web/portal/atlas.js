let galleryPos=-1,plateZoom=1
function galleryAt(n,change=true){
 const i=(n+DB.gallery.length)%DB.gallery.length
 const panel=$('#lightbox'),p=DB.gallery[i],key=p[0]
 galleryPos=i
 largePlate(img(key),slideTitle(p),key)
 $('#plateFoot').innerHTML=iconBtn('back',t('prev'),'id="platePrev"')+
 `<div id="plateIndex">${DB.gallery.map(([id],ix)=>`<button data-ix="${ix}" aria-label="${esc(slideTitle(DB.gallery[ix]))}" aria-pressed="${ix===i}">${picture(id)}</button>`).join('')}</div>`+
 iconBtn('next',t('next'),'id="plateNext"')
 $('#platePrev').onclick=()=>galleryAt(i-1)
 $('#plateNext').onclick=()=>galleryAt(i+1)
 const active=$('[data-ix="'+i+'"]'),list=$('#plateIndex')
 list.scrollLeft=active.offsetLeft-list.clientWidth*.5+active.clientWidth*.5
 const save=$('#plateDownload')
 save.href=DB.local?p[2]:getFile('plates')
 save.title=DB.local?t('original'):t('download')+' · 42 PNG'
 save.setAttribute('aria-label',save.title)
 if(!DB.local)save.removeAttribute('download')
 if(change&&!inCinema()&&!$('#library').open)pageChange('gallery/'+key)
}
function largePlate(src,label,key){
 const panel=$('#lightbox')
 $('#plateTitle').innerHTML=`<b>${esc(key.toUpperCase())}</b> ${esc(label)}`
 $('#plateTools').innerHTML=iconBtn('minus',t('reduce'),'id="plateLess"')+iconBtn('plus',t('zoom'),'id="plateMore"')+`<a class="icbtn" download href="${esc(src)}" id="plateDownload" aria-label="${t('save')}" title="${t('save')}">${ico('get')}</a>`
 const scroll=$('#plateContent')
 scroll.innerHTML=`<img alt="${esc(label)}" src="${esc(src)}" draggable="false">`
 $('#plateFoot').replaceChildren()
 lift(panel)
 plateZoom=1
 const toggle=delta=>{
  const old=plateZoom
  plateZoom=clamp(plateZoom+delta,1,5)
  const im=scroll.firstElementChild
  const x=(scroll.scrollLeft+scroll.clientWidth*.5)/old,y=(scroll.scrollTop+scroll.clientHeight*.5)/old
  im.style.width=im.style.height=100*plateZoom+'%'
  im.style.cursor=plateZoom>=5?'zoom-out':'zoom-in'
  scroll.scrollLeft=x*plateZoom-scroll.clientWidth*.5
  scroll.scrollTop=y*plateZoom-scroll.clientHeight*.5
  $('#plateLess').disabled=plateZoom<=1
  $('#plateMore').disabled=plateZoom>=5
 }
 $('#plateLess').onclick=()=>toggle(-1)
 $('#plateMore').onclick=()=>toggle(1)
 scroll.firstElementChild.onclick=()=>toggle(plateZoom===5?-4:1)
 toggle(0)
}
function openArt(k,alt){
 galleryPos=-1
 if(!alt){
  const e=yearOf(k.slice(1))
  if(!e)return
  alt=yTime(e)+'　'+yTitle(e)
 }
 largePlate(img(k),alt,k)
}
function openLibrary(title,content){
 const lib=$('#library')
 $('#libTitle').textContent=title
 $('#libraryContent').innerHTML=content
 lift(lib)
 $('#libraryContent').scrollTop=0
}
function readEvent(y){
 const e=yearOf(y)
 if(!e)return
 const brief=locale?`<p class="emph">${esc(yText(e))}</p>`:''
 const figures=e.y===1322?localEntry('figures',t('figures'),'F05-body'):''
 const cams=e.photos.map(k=>localEntry('panorama',esc(join(k,DB.pan[k][1])),k)).join('')
 const shots=e.shots.map(k=>episodeLink(DB.shots[k])).join('')
 const methods=DB.steps.filter(s=>s.year===e.y).map(x=>episodeLink(DB.shots[x.key],undefined,'study')).join('')
 const entry=ev=>`<button data-art="${ev+e.y}">${picture(ev+e.y,yTitle(e))}</button>`
 const html=`<p class="refLabel">${t('scene')} 01 · ${t('frame')} ${e.rec}　/　${esc(yTime(e))}</p>
 <h2>${esc(yTitle(e))}</h2>${brief}
 <div class="articleImages">${entry('h')}${e.detail?entry('j'):''}</div>
 ${locale?'<p class="refLabel">中文　/　'+tr('全文','Full notes','Ausführliche Notizen')+'</p>':''}
 <div lang="zh-Hans"><p>${esc(e.text)}</p><p>${esc(e.more)}</p><p>${esc(e.look)}</p>
 <div class="notebox"><b>${t('limit')}</b><p>${esc(e.note)}</p></div></div>
 ${stats([[t('yearHint'),e.y],[t('objects'),num(e.n)],[t('scene')+' 07',e.camera]])}
 <div class="eventActions">${pageRef(e.page)}${stageRef('year/'+e.y)}${sheetRef(e.drawing)}${figures}${craneAt(e.y)}${cams}</div>
 ${shots+methods?'<h4>'+t('navS')+'</h4><div class="eventActions">'+shots+methods+'</div>':''}
 <h4>${t('references')}</h4>${sourceList(e.refs)}`
 openLibrary(t('navH')+'　 /　 '+e.y,html)
}
function sourceCode(n,ix){
 const step=DB.steps[n-1],s=DB.shots[step.key]
 const loc=ix&&step.lines.includes(ix)?ix:step.lines[0]
 const [fn,...src]=DB.code[loc]
 const repo=github+'/blob/'+DB.tag+'/blender/Koelner_Dom.py#L'+loc+'-L'+(loc+src.length-1)
 const lines=src.map((str,j)=>`<span class="codeRow"><b>${loc+j}</b><code>${esc(str)}</code></span>`).join('')
 const buttons=step.lines.map(i=>`<button data-fn="${i}" data-n="${n}" aria-pressed="${i===loc}">${esc(DB.code[i][0])}()</button>`).join('')
 const body=`<p class="refLabel">BLENDER PYTHON　 /　 ${t('step')} ${pad(n)} / 26</p>
 <h2>${esc(shotTitle(s))}</h2><p>${esc(locale?shotCaption(s):step.how)}</p>
 <div class="notebox"><b>${t('check')}</b><p lang="zh-Hans">${esc(step.check)}</p></div>
 ${stats([[t('scene')+' 02',t('frame')+' '+step.a+'–'+step.b],[t('objects'),num(step.number)],[t('basic'),num(step.faces)+' '+t('faces')]])}
 <div class="eventActions">${pageRef(step.page)}${pageRef(step.detail)}${stageRef('step/'+step.n)}${sheetRef(step.drawing)}${episodeLink(s,t('studyMode'),'study')}</div>
 <div class="tabCode" id="choices">${buttons}</div>
 <div class="listing"><div class="codeBar"><span>Koelner_Dom.py　L${loc}</span>
 ${iconBtn('mailcopy',t('saveCode'),'id="copyCode"')}</div><pre tabindex="0">${lines}</pre></div>
 <div class="eventActions">${remote(repo,'GitHub · '+esc(fn)+'()','thin')}${detailBtn('e'+step.year,esc(yTime(yearOf(step.year))))}</div>`
 openLibrary(t('workshop')+'　/　'+pad(n),body)
 $('#copyCode').onclick=()=>copyText(src.join('\n')+'\n')
 if(ix)$('#libraryContent').scrollTop=$('#choices').offsetTop-4
}
function sourcesDialog(){
 openLibrary(t('sources')+'　/　95',`<input class="filter" id="bibFilter" type="search" aria-label="${t('searchDocs')}" placeholder="${t('searchDocs')}"><div id="bibEntries"></div>`)
 const fill=()=>{
  const val=$('#bibFilter').value.trim().toLowerCase()
  const keys=Object.keys(DB.sources).filter(k=>[k,...DB.sources[k]].join(' ').toLowerCase().includes(val))
  $('#bibEntries').innerHTML=keys.length?sourceList(keys):'<p>'+t('noResults')+'</p>'
 }
 $('#bibFilter').oninput=fill;fill()
}
function about(){
 const body=`<h2>${t('title')}</h2><p class="refLabel">KÖLNER DOM　 /　 BLENDER 5.2 LTS</p>
 <p>${tr('从科隆主教座堂和营造工坊的档案出发，用平面、剖面、构件和镜头重述同一段历史。年表的 48 个年份是观察位置，各相邻节点的时间跨度不同。','This project relates plans, sections, components and cameras to the history recorded by Cologne Cathedral and its workshop. The 48 reference years are spaced by event, at unequal intervals.','Grundrisse, Schnitte, Bauteile und Kameras folgen der Geschichte des Kölner Doms und seiner Bauhütte. Die 48 Modelljahre markieren Ereignisse in ungleichen Zeitabständen.')}</p>
 <p>${tr('两部影片都有中文字幕和原创器乐配乐。工程的 08 和 09 是镜头时间线，字幕与声音在剪辑阶段合成。H14 至 H16 以及 H33 至 H46 来自精雕版。装配片采用基础版。','Both films contain Chinese titles and an original instrumental score. Scenes 08 and 09 hold cameras. Sound and titles were added in the edit. Shots H14–H16 and H33–H46 use the Master project. The assembly film uses Standard.','Beide Filme enthalten chinesische Titel und eine eigens erzeugte Instrumentalbegleitung. Szenen 08 und 09 enthalten die Kameras. Ton und Titel kamen im Schnitt hinzu. H14–H16 und H33–H46 stammen aus der Detailfassung. Der Aufbaufilm nutzt die Standardfassung.')}</p>
 <p>${tr('同机位对照每镜选一帧。以 1600 × 900 像素的几何投影匹配 Blender 射线，11,971 个建筑采样点中有 24 处落在相邻构件上。透明表面、细边和共面处以工程为准。量距只用于模型内估算。','Each shot has one registered frame. At 1600 × 900, 24 of 11,971 samples on the model selected adjacent objects in a check against Blender. Thin edges, overlapping faces and glass require care. Measurements are approximate and refer to the model.','Jede Einstellung hat ein registriertes Bild. Bei 1600 × 900 Pixeln lagen 24 von 11.971 Prüfpunkten gegenüber Blender auf benachbarten Bauteilen. Vorsicht bei Kanten, Glas und überlagerten Flächen. Alle Maße sind Näherungen am Modell.')}</p>
 <p>${tr('这是独立的建筑史可视化项目。人物、彩窗、钟身和雕饰采用原创几何。资料来源可按年份核对。','This is an independent visualisation. The figures, glazing, bells and ornaments use original geometry. Each event links to its sources.','Diese unabhängige Visualisierung nutzt eigene Geometrien für Figuren, Glasfenster, Glocken und Ornamente. Die Quellen sind den Ereignissen zugeordnet.')}</p>
 <div class="eventActions">${detailBtn('sources',t('sources'))}${remote(github,'GitHub','thin')}${remote(DB.archive+'/fonts/NOTICE.txt','Fonts · OFL','thin')}</div>`
 openLibrary(t('comment'),body)
}
async function findNeedle(){
 const field=$('#needle'),box=$('#found')
 const v=field.value.trim().toLowerCase()
 const group=(name,arr,limit=15)=>arr.length?`<h4>${esc(name)}<b>${arr.length}</b></h4>${arr.slice(0,limit).join('')}`:''
 const tag=(c,txt,inf,act)=>`<button ${act}><i>${esc(c)}</i><span>${esc(txt)}<small>${esc(inf)}</small></span>${ico('next')}</button>`
 const matches=(...v0)=>v0.join(' ').toLowerCase().includes(v)
 if(!v){
  box.innerHTML=`<h4>${t('booking')}</h4><div class="eventActions">${['1248','1322','1883','1945','H16','A16',tr('吊机','crane','Kran'),tr('交叉塔','crossing','Vierung')].map(r=>`<button class="thin" data-keyword="${r}">${r}</button>`).join('')}</div>`+
    tag('83',t('shotlist'),'', 'data-study="H01"')+tag('95',t('sources'),'','data-read="sources"')
  return
 }
 const events=DB.events.filter(e=>matches(e.y,e.marker,e.title,e.time,e.text,e.more,e.note,...e.tr.flat())).map(e=>tag(e.y,yTitle(e),yTime(e),'data-time="'+e.y+'"'))
 const shots=Object.values(DB.shots).filter(s=>matches(s.id,s.name,s.text,s.date,...s.tr.flat())).map(s=>tag(s.id,shotTitle(s),shotLabel(s),'data-study="'+s.id+'"'))
 const steps=DB.steps.filter(x=>matches(x.name,x.title,x.how,x.check,...x.lines.map(i=>DB.code[i][0]),shotTitle(DB.shots[x.key]))).map(x=>tag(pad(x.n),shotTitle(DB.shots[x.key]),'Koelner_Dom.py','data-code="'+x.n+'"'))
 const refs=Object.entries(DB.sources).filter(([k,e])=>matches(k,e[0],e[1],...e[3])).map(([k,e])=>`<a href="${esc(e[1])}" ${newTab}><i>${esc(k)}</i><span>${esc(e[0])}</span>${ico('external')}</a>`)
 const plates=DB.gallery.filter(p=>matches(...p)).map(p=>tag(p[0].toUpperCase(),slideTitle(p),'','data-gallery="'+p[0]+'"'))
 const cameras=Object.entries(DB.pan).filter(([k,d])=>matches(k,...d)).map(([k,d])=>`<a href="${site('panorama',k)}" ${newTab}><i>${k}</i><span>${esc(d[1])}<small>${esc(d[2])}</small></span>${ico('external')}</a>`)
 const rig=DB.crane.filter(([k,g,...label])=>matches(k,...label)).map(([k,g,...label])=>`<a href="${esc(site('crane','part/'+Number(k.slice(1))))}" ${newTab}><i>${k}</i><span>${esc(label[locale])}<small>${t('crane')} · ${pad(g)}</small></span>${ico('external')}</a>`)
 if(matches(t('crane'),'吊机 起重机 吊运 Kran Domkran crane'))rig.unshift(`<a href="${esc(site('crane'))}" ${newTab}><i>3D</i><span>${t('crane')}<small>14 × 3D　·　00:42</small></span>${ico('external')}</a>`)
 box.innerHTML=group(t('navH'),events)+group(t('shotlist'),shots)+group(t('crane'),rig,24)+group(t('work'),steps)+group(t('panorama'),cameras)+group(t('gallery'),plates)+group(t('references'),refs)
 let extra=''
 try{
   const db=await ensureObjects()
   if(field.value.trim().toLowerCase()!==v)return
   const items=[]
   db.objects.forEach((o,i)=>{
    const number=i>=2&&i<=1992?'G'+pad(i,4):''
    if(!o||(!matches(o.n,o.m,o.g,number)&&!(number&&/^g\d{1,4}$/.test(v)&&Number(v.slice(1))===i)))return
    const shot=shotsFor(i)[0]
    if(shot)items.push(tag(shot[0],o.n,[number,o.g].filter(Boolean).join('　·　'),'data-study="'+shot[0]+'" data-obj="'+i+'"'))
    else if(number)items.push(`<a href="${esc(site('guide','part/'+i))}" ${newTab}><i>3D</i><span>${esc(o.n)}<small>${number}　·　${esc(o.g)}</small></span>${ico('external')}</a>`)
   })
   extra=group(t('parts'),items,40)
 }catch{}
 if(field.value.trim().toLowerCase()!==v)return
 if(extra)box.insertAdjacentHTML('beforeend',extra)
 if(!box.textContent)box.innerHTML='<p>'+t('noResults')+'</p>'
}
function search(){
 autoTime(false);menu(false)
 $('#needle').value=''
 lift($('#lookup'),$('#needle'))
 findNeedle()
}
$('#needle').oninput=findNeedle
$('#searchForm').onsubmit=e=>{
 e.preventDefault()
 $('#found button:not([data-keyword]),#found a')?.click()
}
$('#find').onclick=search
