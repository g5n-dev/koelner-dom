'use strict'
const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)]
const C=$('#pan'),world=$('#world'),main=$('#page'),note=$('#toast')
const tiny=()=>matchMedia('(max-width:760px)').matches
const reduced=matchMedia('(prefers-reduced-motion:reduce)')
const icon=k=>`<svg class="ic" aria-hidden="true"><use href="#i-${k}"/></svg>`
const esc=s=>String(s).replace(/[&"<>]/g,v=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[v]))
const num=(v,n=2)=>v.toFixed(n).replace(/^-0\.00$/,'0.00')
const pad=i=>String(i).padStart(2,'0')
const hide=(q,b=true)=>$(q).hidden=!!b
const write=(q,s)=>{$(q).innerHTML=s}
const setText=(q,s)=>{$(q).textContent=s}
const tag=(t,d)=>main.classList.toggle(t,!!d)
const ST=DATA.places, photos=DATA.photos, ids=Object.keys(ST)
const info=k=>ST[photos[k].station], evYear=k=>photos[k].y
const home=c=>c+ST[c].main
const extras=c=>ST[c].years.filter(v=>v!==ST[c].main)
const facing=['北','东北','东','东南','南','西南','西','西北']
function normPose(p){return [norm(p[0]),clamp(p[1],-89.98,89.98),clamp(p[2],17,101)]}
function parseStart(a){
 const [id,...vv]=a.replace(/^#/,'').split('/'),k=Object.hasOwn(photos,id)?id:DATA.start
 let f=vv.map(Number)
 return {k,pos:normPose(f.length===3&&f.every(Number.isFinite)?f:info(k).pose)}
}
let timer,tipDur=0
function tell(m,ms=3500){
  clearTimeout(timer)
  note.textContent=m;note.classList.toggle('show',!!m)
  if(m)timer=setTimeout(()=>note.classList.remove('show'),ms)
}
let cs=C
function lens(){
  try{return new Lens(cs)}catch(ex){
    const b=cs.cloneNode();cs.replaceWith(b);cs=b
    tell('已使用兼容浏览方式')
    return new Lens(b,true)
  }
}
const L=lens(),cv=L.el
const w0=parseStart(location.hash)
let key=w0.k, alt='', pose=w0.pos, split=.5, side=1, texA=null,texB=null, blend=null
let lite=(!L.gl||L.max<8192||matchMedia('(max-width:850px) and (pointer:coarse)').matches||navigator.deviceMemory&&navigator.deviceMemory<=4)
let pending=false,serial=0, drawer='',clean=false,browse=false
let tour=false, ti=0,travel=false, sectionAt=0, elapsed=0, pace=1
let last=0, request=0, moving=null, spin=false, camX, width=0,height=0
let geom=null,geomKey='',geoPromise,selected=null,pickMode='part',picks=[],findText=''
let loc=()=>info(key).loc, hashTimer
const crit=k=>!!photos[k].lite&&(lite||L.max<photos[k].w)
function onResize(){
  width=world.clientWidth||1;height=world.clientHeight||1
  L.resize(width,height,devicePixelRatio||1);ask()
}
new ResizeObserver(onResize).observe(world)
function sitCamera(v,ms=760){
  if(ms<=0||reduced.matches||!L.gl){moving=null;pose=normPose(v)}
  else moving={from:[...pose],to:normPose(v),t0:performance.now(),ms}
  ask()
}
const ease=t=>t*t*(3-2*t)
function advance(t){
  if(!moving)return
  let m=moving,q=clamp((t-m.t0)/m.ms,0,1)
  const v=ease(q)
  pose=[norm(m.from[0]+adiff(m.to[0],m.from[0])*v),m.from[1]*(1-v)+m.to[1]*v,m.from[2]*(1-v)+m.to[2]*v]
  if(q>=1)moving=null
}
function camera(v,ms){stopMotion();sitCamera(v,ms)}
function spinOn(b){
  spin=!!b
  const el=$('[data-do="rotate"]')
  el.classList.toggle('on',spin);el.setAttribute('aria-pressed',String(spin))
  el.title=spin?'暂停环视':'缓慢环视'
  if(spin){moving=null;ask()}
}
function stopMotion(){moving=null;if(spin)spinOn(false);if(tour&&travel)playPause(false)}
function ask(){
  if(!request)request=requestAnimationFrame(tick)
}
function tick(t){
  request=0
  const dt=last?Math.min(80,Math.max(t-last,0)):0
  last=t
  if(tour&&travel&&!pending&&!document.hidden)stepTour(dt)
  else if(spin&&!pending&&!document.hidden)pose[0]=norm(pose[0]+dt*.005)
  advance(t)
  camX=axes(pose,width||1,height||1)
  if(blend&&t-blend.t>=blend.ms)endBlend()
  if(blend)L.draw(camX,blend.prev,texA,1,ease(clamp((t-blend.t)/blend.ms,0,1)))
  else L.draw(camX,texA,texB,split,0,drawer==='pick'&&pickMode==='part'&&selected?selected.id:0)
  compass()
  if(drawer==='pick')markPoints()
  if(!pending&&!document.hidden&&(moving||spin||blend||tour&&travel))ask()
  else if(!pending&&!tour)saveHash()
}
function saveHash(){
  clearTimeout(hashTimer)
  hashTimer=setTimeout(()=>{
    const h='#'+key+'/'+pose.map(v=>num(v,2)).join('/')
    if(location.hash!==h)try{history.replaceState(null,'',h)}catch{}
  },500)
}
function startOnce(){
  refresh()
  onResize()
  return openAt(key,{pos:pose,immediate:true})
}
function resetSelection(){
  selected=null;picks=[];findText='';tag('pinset',false)
  $('#points').replaceChildren();$('#lineOverlay').replaceChildren()
}
function flushMap(){
  resetSelection();L.setMap(null);geom=null;geomKey='';geoPromise=null
}
function endBlend(){
  if(blend){L.free(blend.prev);blend=null}
}
function releaseOld(next){
  for(const t of new Set([texA,texB]))if(t&&!next.includes(t))L.free(t)
}
async function openAt(k,opts={}){
 if(!Object.hasOwn(photos,k))return false
 const b=opts.alt&&opts.alt!==k&&photos[opts.alt]&&info(opts.alt)===info(k)?opts.alt:''
 const n=++serial
 pending=true;clearTimeout(hashTimer)
 endBlend()
 hide('#error')
 const wait=setTimeout(()=>{if(n===serial&&pending)hide('#busy',false)},230)
 const oldKey=key,change=info(k)!==info(oldKey)
 const unused=new Set()
 function releaseUnused(){for(const t of unused)if(t!==texA&&t!==texB)L.free(t)}
 async function get(k){
   if(!k)return null
   const match=[texA,texB].find(t=>t&&t.key===k&&!!t.lite===crit(k))
   if(match)return match
   let t=await L.load(k,crit(k))
   t.lite=crit(k);unused.add(t);return t
 }
 try{
   const a=await get(k)
   if(n!==serial){releaseUnused();return false}
   const t=await get(b)
   if(n!==serial){releaseUnused();return false}
   const transition=texA&&a!==texA&&!alt&&!b&&!opts.immediate&&L.gl&&!reduced.matches&&!lite
   if(transition)blend={prev:texA,t:performance.now(),ms:change?460:350}
   releaseOld([a,t,blend&&blend.prev])
   if(key!==k||b)flushMap()
   const pos=opts.pos||((change||opts.home)?info(k).pose:pose)
   if(opts.look&&texA&&!change)sitCamera(pos,opts.ms||1180)
   else {moving=null;pose=normPose(pos)}
   key=k;alt=b;texA=a;texB=t
   if(!alt)side=1
   pending=false;refresh(!!opts.keep);ask()
   if(opts.then)opts.then()
   return true
 }catch(error){
   releaseUnused()
   if(n!==serial)return false
   pending=false
   if(!lite&&photos[k].lite){lite=true;return openAt(k,{...opts,immediate:true})}
   if(tour)playPause(false)
   write('#error',`<h3>这一幅全景暂时打不开</h3><p>${esc(error.message)}。${DATA.online?'请检查网络并重试。':'请确认 HTML 文件与“全景数据”目录位于同一文件夹，并使用浏览器打开。'}</p><button class="cta" id="retry">重试</button> ${texA?'<button class="tagbtn" id="cancelErr">返回</button>':''}`)
   hide('#error',false)
   $('#retry').onclick=()=>openAt(k,opts)
   if($('#cancelErr'))$('#cancelErr').onclick=()=>{hide('#error');refresh();ask()}
   return false
 }finally{
   clearTimeout(wait)
   if(n===serial)hide('#busy')
 }
}
function bearings(p){
 const n=norm(Math.round(p))
 return facing[Math.round(n/45)%8]+' '+n+'°'
}
function compass(){
 const a=pose[0]
 $('#needle').setAttribute('transform',`rotate(${-a})`)
 const q=bearings(a)
 if($('#bearing').textContent!==q)setText('#bearing',q)
 const f=$('#fan')
 if(f){
   let beta=clamp(Math.atan(camX.tx)*deg,9,77)
   let x=Math.sin(beta*D)*151,y=Math.cos(beta*D)*-151
   f.setAttribute('transform','rotate('+a+')')
   f.setAttribute('d',`M0,0L${-x},${y}A151 151 0 0 1 ${x},${y}Z`)
 }
 const qx=$('#livePose')
 if(qx)qx.textContent=q+'　俯仰 '+Math.round(pose[1])+'°'
}
const vb=[-86,-317,1057,634]
function drawPlan(yr,elem=''){
 let p=DATA.paths[yr]||DATA.paths[1880]
 while(typeof p==='number')p=DATA.paths[p]
 return `<svg class="map" viewBox="${vb.join(' ')}" preserveAspectRatio="none" aria-hidden="true"><path d="${p}" fill="#c9d1c4" fill-opacity=".72" fill-rule="evenodd" stroke="#d0d1be" stroke-width="1.7" stroke-opacity=".78"/>${elem}</svg>`
}
function miniPlan(){
 const s=info(key),[x,y,z]=s.loc
 const spot=`<g transform="translate(${x*6} ${-y*6})"><path id="fan" fill="#ffd783" fill-opacity=".50" stroke="#ffe2a8" stroke-width="3"/><circle r="23" fill="#0b2530" stroke="#0b2530" stroke-width="5"/><circle r="16.5" fill="#fed496"/></g>`
 write('#plan',drawPlan(evYear(key),spot)+`<div class="plancap"><span>${s.id}　+${num(z,1)} m</span><span>平面图　↗</span></div>`)
 $('#plan').setAttribute('aria-label','在平面上选择观察位置。现在位于'+s.title+'，模型标高 '+num(z,1)+' 米')
}
function turnChips(arr,all=false){
 return arr.map((v,i)=>`<button data-focus="${i}" class="focus${i}">${icon('turn')}${esc(v[0])}</button>`).join('')
}
function refresh(keep=false){
 const s=info(key),m=photos[key],c=s.id
 tag('compare',alt);hide('#grip',!alt);hide('#compinfo',!alt)
 if(alt)stamp()
 titleHooks()
 miniPlan()
 let q=DATA.groups.find(a=>a[1].includes(c))[0]
 write('#where',`<span class="code">${c}<i></i></span>${q} ${icon('next')}`)
 write('#subject h1',`${s.title}<b>${m.y}</b>`)
 write('#subjectNote',esc(s.question)+' '+icon('next'))
 write('#turns',turnChips(s.focus))
 const but=$('[data-do="compare"]')
 but.disabled=!s.alt;but.title=s.alt?'同机位年代对照 [C]':'此位置只有一个年代'
 years()
 if(drawer)showBody(keep)
 if(tour)tourPanel()
 if(texA)document.title=s.title+' · '+m.y+'  |  科隆大教堂时光全景'
 ask()
}
function titleHooks(){
 for(const btn of $$('#modes button')){
    const active=btn.dataset.do===drawer||btn.dataset.do==='browse'&&browse||btn.dataset.do==='compare'&&!!alt
    btn.classList.toggle('on',active);btn.setAttribute('aria-pressed',String(active))
 }
}
function years(){
 const s=info(key),n=s.years.length
 write('#stripTitle',icon(alt?'compare':'pins')+(alt?(side?'更换右侧':'更换左侧'):'同一位置'))
 if(n===1){
   write('#years',`<span class="single"><span class="num">${s.years[0]}</span> ${photos[key].label}</span>`)
 }else{
   write('#years',s.years.map(y=>{
    const k=s.id+y,d=photos[k]
    return `<button data-year="${k}" aria-label="${y} 年，${esc(d.label)}" aria-pressed="${k===key||k===alt}" class="${k===key?'active':k===alt?'target':''}" title="${d.label}"><i class="tick"></i><span>${y}</span></button>`
   }).join(''))
 }
}
function changeYear(k){
 tell('')
 stopMotion()
 if(!alt)return k!==key&&openAt(k)
 if(side){
   if(k===key)return swap()
   if(k!==alt)return openAt(key,{alt:k})
 }else{
   if(k===alt)return swap()
   if(k!==key)return openAt(k,{alt})
 }
}
function setSplit(v){
 split=clamp(v,.03,.97)
 $('#grip').style.left=split*100+'%'
 $('#handle').setAttribute('aria-valuenow',Math.round(split*100))
 ask()
}
function stamp(){
 for(const [i,id] of [key,alt].entries()){
   const b=i?$('#cb'):$('#ca'), m=photos[id]
   b.innerHTML=`<b>${m.y}</b><span>${m.label}</span>`
   b.classList.toggle('active',i===side)
   b.setAttribute('aria-pressed',String(i===side))
   b.title='选中后，点击下方时间轴替换'+(i?'右':'左')+'侧年代'
 }
 setSplit(split)
}
function chooseSide(i){
 side=i;stamp();years()
 tell('现在可用下方时间轴更换'+(i?'右':'左')+'侧的年代',2200)
}
function swap(){if(alt){stopMotion();openAt(alt,{alt:key,immediate:true})}}
$('#ca').onclick=()=>chooseSide(0)
$('#cb').onclick=()=>chooseSide(1)
$('#swap').onclick=swap
function compare(){
 if(pending||!info(key).alt)return
 stopMotion()
 if(alt)return openAt(key,{immediate:true})
 closeDrawer();const s=info(key)
 side=1;setSplit(.5)
 openAt(key,{alt:key===home(s.id)?s.id+s.alt:home(s.id),then:()=>tell('拖动竖线看变化。点上方年份，再用下方时间轴换年代。',4000)})
}
function leaveCompare(){
 if(!alt)return
 L.free(texB);texB=null;alt='';side=1;refresh();ask()
}
function walk(i){
 const s=info(key),j=ids.indexOf(s.id),c=ids[(j+ids.length+i)%ids.length]
 stopMotion()
 const k=ST[c].years.includes(evYear(key))?c+evYear(key):home(c)
 openAt(k,{home:true})
}
function focusAt(i){
 const v=info(key).focus[i]
 if(v)camera(v.slice(1),Math.max(680,Math.abs(adiff(v[1],pose[0]))*8.9))
}

const levels=['地面与礼拜堂','拱顶与高窗','屋顶与塔楼']
function storey(c){return ST[c].loc[2]<8?0:ST[c].loc[2]<43?1:2}
const mapOffsets={S:[-10,55],F:[-1,38],B:[0,-25],R:[0,-30],D:[0,14],N:[-12,92],C:[-36,-19],T:[-144,-25],U:[25,118],K:[-13,-126],Q:[-97,205],L:[75,8],H:[18,104],V:[77,-6],J:[-67,-61],M:[-36,0],I:[95,72],O:[-86,-9],G:[18,-80],E:[0,-8]}
let level=0,query='',activeMap='',beforeDialog
function showMap(scroll=false){
 const visible=ids.filter(c=>storey(c)===level)
 let traces='',actions=''
 for(const c of visible){
   const s=ST[c],x=s.loc[0]*6,y=s.loc[1]*-6,[a,b]=mapOffsets[c]||[0,0]
   const px=x+a,py=y+b,sel=c===activeMap
   const xx=(px-vb[0])/vb[2]*100, yy=(py-vb[1])/vb[3]*100
   traces+=`<path d="M${x},${y}L${px},${py}" fill="none" stroke="${sel?'#f9d491':'#ece2c8'}" stroke-width="2.4"/><circle cx="${x}" cy="${y}" r="6" fill="#fed99c" stroke="#162430" stroke-width="2"/>`
   actions+=`<button class="mapdot ${sel?'sel':''}" data-map="${c}" title="${s.title}" aria-label="${c} 站，${s.title}" style="--x:${xx}%;--y:${yy}%">${c}<span>${s.title}</span></button>`
 }
 const sel=ST[activeMap],title=sel?sel.id+'　'+sel.title:levels[level]
 write('#maps',`<div class="mhead"><div class="kicker">当代平面　·　上北，下南，右东</div><h2>${title}</h2></div>
 <div class="mapline">${drawPlan(2026,traces)}${actions}</div>
 <div class="mapfoot"><div class="tabs">${levels.map((v,i)=>`<button data-level="${i}" class="${level===i?'active':''}">${v}</button>`).join('')}</div><span class="small">字母指向站位，数字是模型标高。选中站位后，可在右边选择年代。</span></div>`)
 if(scroll)focusRow()
}
function focusRow(){
 const el=$('#site_'+activeMap)
 if(!el)return
 const box=$('#stations'),out=box.getBoundingClientRect(),row=el.getBoundingClientRect()
 if(row.top<out.top||row.bottom>out.bottom)box.scrollTop+=row.top-out.top-out.height*.34+row.height/2
}
function stationed(c){
 return c===info(key).id?key:home(c)
}
function known(c){
 const s=ST[c]
 return [c,s.title,s.abstract,s.question,s.look,...s.focus.map(v=>v[0]),...s.years.map(y=>y+photos[c+y].label+photos[c+y].read)].join(' ').toLowerCase()
}
const searchPool=Object.fromEntries(ids.map(c=>[c,known(c)]))
function termMatch(hay,q){return q.trim().toLowerCase().split(/\s+/).every(t=>hay.includes(t))}
function drawStations(){
 let rows=''
 for(const [nm,letters]of DATA.groups){
   let list=[...letters].filter(c=>ST[c]&&termMatch(searchPool[c],query))
   if(!list.length)continue
   rows+=`<h3>${nm}</h3>`
   for(const c of list){
     const s=ST[c],d=stationed(c),sel=c===activeMap
     const years=s.years.map(v=>`<button title="${photos[c+v].label}" class="${c+v===key?'sel':''}" data-site="${c+v}">${v}</button>`).join('')
     rows+=`<section class="row ${sel?'sel':''}" id="site_${c}">
        <button class="thumbbtn" data-letter="${c}" data-site="${home(c)}" aria-label="${s.title} ${s.main}"><img alt="" src="data:image/jpeg;base64,${s.thumb}"></button>
        <div><button class="rowname" data-site="${d}"><b>${s.title}</b><span>+${num(s.loc[2],1)} m</span></button><div class="choices">${years}</div></div>
     </section>`
   }
 }
 write('#stations',rows||'<p class="small">没有匹配的站位。可试试“隔墙”“1945”或“交叉塔”。</p>')
}
function findbox(id,txt){
 return `<label class="findbox">${icon('search')}<input type="search" id="${id}" maxlength="70" autocomplete="off" aria-label="${txt}" placeholder="${txt}"></label>`
}
function openMap(){
 tell('')
 stopMotion();closeDrawer();beforeDialog=document.activeElement
 query='';activeMap=info(key).id;level=storey(activeMap)
 browse=true;hide('#catalog',false);hide('#shade',false);titleHooks()
 write('#finder',findbox('placefind','搜索站位、年代或主题'))
 showMap();drawStations();focusRow()
 $('#catalog .dhead button').focus({preventScroll:true})
}
function closeMap(){
 if(!browse)return
 browse=false;hide('#catalog');hide('#shade');titleHooks()
 if(beforeDialog&&beforeDialog.isConnected)beforeDialog.focus({preventScroll:true})
}
function setMapSelection(c,clicked=true){
 if(clicked){query='';$('#placefind').value=''}
 activeMap=c;level=storey(c)
 drawStations();showMap(true)
}
function goSite(k){
 stopMotion();closeMap()
 openAt(k,{home:true})
}
$('#shade').onclick=closeMap
const linkout=(name,href)=>`<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(name)}${icon('up')}</a>`
function inBook(n,t='手册'){return linkout(t+'　第 '+n+' 页',DATA.online?'../reader/index.html#handbook/'+n:DATA.book+'#page='+n)}
function kv(obj){return '<dl>'+Object.entries(obj).map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')+'</dl>'}
function dossier(){
 const s=info(key),m=photos[key],r=DATA.eras[m.y]
 const sources=[...new Set([...s.source,...r[5]])].map(k=>DATA.sources[k]).filter(Boolean)
 return `<section><div class="kicker">${s.id} 站　·　${s.title}</div><h2>${s.question}</h2>
   <p class="intro">${s.abstract}</p><p>${s.look}</p>
   <div class="obsBtns">${turnChips(s.focus,true)}</div>
   ${inBook(s.pg,'延伸阅读')}</section>
   <section><div class="heroYear">${m.y}</div><h3>${m.label}</h3>
   <p>${m.read}</p><p class="small">对应工程的 01 场景，第 ${m.frame} 帧。年份用于标识这一阶段的画面。</p>
   <div class="obsBtns">${s.years.filter(y=>y!==m.y).map(y=>`<button data-year="${s.id+y}">${y}　${photos[s.id+y].label}</button>`).join('')}</div>
   </section>
   <section><div class="kicker">全堂纪事　·　${r[0]}</div><h3>${r[1]}</h3>
   <p>${r[2]}</p><p>${r[3]}</p>${inBook(r[4])}</section>
   <section><details><summary>查阅原始资料　·　${sources.length} 条</summary>
   ${sources.map(d=>linkout(...d.slice(0,2))).join('')}
   <p class="small">链接至外部网页，需要网络。${DATA.online?'下载本地版后可以离线阅读手册、查看全景。':'阅读本地手册和查看全景无需联网。'}</p></details>
   <details><summary>关于复原范围</summary><p>全景由本项目的三维模型渲染。文献用于判断建筑变动，雕刻、彩窗、早期建筑和战损范围保留推演。为看清暗处构造，部分机位加了局部照明。各站标高按模型的坐标系标注。</p></details>
   </section>`
}
function intro(){
 const m=photos[key],s=info(key),w=texA?texA.w:m.w
 const capable=L.gl&&m.lite&&L.max>=m.w
 return `<section><div class="kicker">科隆大教堂　·　时光全景</div><h2>在同一个地方，看时间经过</h2>
   <p>沿平面图的 ${ids.length} 个站位，在 ${DATA.markers.length} 幅全景中自由转身。点底部年份，保留原来的视线。打开“年代对照”，拖动两幅图之间的竖线。</p>
   <div class="obsBtns">
   <button data-do="browse">${icon('map')} 选择位置</button>
   <button data-do="tour">${icon('play')} ${DATA.tour.length} 幕循年漫游</button>
   <button data-do="pick">${icon('box')} 构件与测距</button></div>
   <p class="small">拖动转向，滚轮或双指缩放。点画面查构件，双击回到原始视角。使用工具栏的十字按钮也能复位。</p></section>
   <section><div class="kicker">${s.id} 站　·　${s.title}　${m.y}</div>
   <h3>${DATA.online?'网页全景图':'全景原图'}</h3>
   ${DATA.online?'<p class="small">网页提供 3584 像素宽的轻量版。'+linkout('下载 8K 离线包',DATA.online)+'</p>':''}
   <p class="small">完整球面的等距柱状投影，含 GPano 信息。图像中央朝东，左侧四分之一处朝北。可在全景查看器中使用。</p>
   <button class="cta" data-do="save">${icon('save')} 保存 ${m.w} × ${m.w/2} JPEG</button>
   <p class="small">当前显示 ${w} × ${w/2}。${!L.gl?'浏览器没有启用 WebGL 2，现用兼容方式预览。':L.max<m.w?'当前设备的纹理上限较低。':''}</p>
   ${capable?`<div class="tabs"><button class="${lite?'':'active'}" data-quality="full">原始分辨率</button><button class="${lite?'active':''}" data-quality="lite">节省内存</button></div>`:''}
   <p id="livePose" class="num small"></p>
   </section>
   <section><h3>在 Blender 里找到这幅图</h3>
   <p>打开 Koelner_Dom_Master.blend，选 01 历史场景，跳到第 ${m.frame} 帧。将全景相机置于下列坐标。使用“重建与索引”中的 around.py 和 cams.json 可重渲。</p>
   ${kv({'站位代号':key,'X · 东向':num(s.loc[0],3)+' m','Y · 北向':num(s.loc[1],3)+' m','Z · 标高':num(s.loc[2],3)+' m'})}
   <p class="small">视点可能位于高空或梁架之间。点位用于观察模型，不代表可到访的通道。室内与营建现场是历史推演。</p>
   ${inBook(s.pg,'站位相关内容')}</section>
   <section><details><summary>键盘与手势</summary>
   ${kv({'方向键':'转动视线','＋ / −':'拉近或退远','R':'视角复位','M':'选择位置','C':'年代对照','I':'查构件与测距','H':'读历史','F':'全屏','空格':'漫游或暂停','Esc':'返回上一级','V':'收起或显示界面'})}
   <p class="small">${DATA.online?'复制地址栏链接，可以分享当前站位和镜头角度。':'可在地址栏复制本地路径末尾的井号、站位和镜头角度。另一台设备也需保留配套的全景数据。'}使用浏览器的全屏按钮退出系统全屏。</p></details></section>`
}
async function saveImage(){
 const k=key
 try{
   const q=await dataload(k)
   const b=new Blob([binary(q.data)],{type:'image/jpeg'}),url=URL.createObjectURL(b)
   const a=document.createElement('a');a.href=url;a.download='科隆大教堂_'+k+'_'+info(k).title+'.jpg'
   document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),45000)
 }catch{tell(DATA.online?'无法读取全景图，请检查网络。':'无法读取全景原图，请检查“全景数据”文件夹。')}
}
let lastDrawerFocus=null
function setDrawer(which,force=false){
 tell('')
 if(drawer===which&&!force){closeDrawer();return}
 stopMotion()
 if(tour)exitTour()
 closeMap()
 leaveCompare()
 if(drawer!==which){
   if(!drawer)lastDrawerFocus=document.activeElement
   if(drawer==='pick'){resetSelection();L.setMap(null)}
   if(which==='pick')pickMode='part'
 }
 drawer=which;tag('panel',true);tag('selecting',which==='pick')
 hide('#drawer',false);titleHooks();onResize()
 showBody()
}
function closeDrawer(){
 if(!drawer)return
 drawer='';tag('panel',false);tag('selecting',false)
 hide('#drawer');hide('#lozenge');titleHooks();resetSelection();L.setMap(null)
 onResize()
 if(lastDrawerFocus&&lastDrawerFocus.isConnected)lastDrawerFocus.focus({preventScroll:true})
}
function showBody(keep=false){
 const tagName={pick:['box','构件与测距'],notes:['notes','读历史'],info:['info','使用说明与原图']}[drawer]
 if(!tagName)return
 write('#drawerTitle',icon(tagName[0])+tagName[1])
 const body=$('#drawerBody'),old=body.scrollTop
 hide('#lozenge')
 if(drawer==='notes')body.innerHTML=dossier()
 if(drawer==='info')body.innerHTML=intro()
 if(drawer==='pick')fillInspector(keep)
 body.scrollTop=keep?old:0
}

function mapLoading(){
 write('#drawerBody','<p>正在载入这一年代的构件和距离数据…</p>')
}
async function ensureMap(k){
 if(geom&&geomKey===k)return geom
 if(geoPromise&&geoPromise.k===k)return geoPromise
 const p=getMap(k).then(m=>{
   if(key===k){geom=m;geomKey=k}
   return m
 }).finally(()=>{if(geoPromise===p)geoPromise=null})
 geoPromise=p;p.k=k;return p
}
function noIndex(){
 write('#drawerBody','<h2>没有载入构件索引</h2><p>请检查全景数据是否可用，并使用支持 DecompressionStream 的新版浏览器。仍然可以查看全景、年代和历史。</p><button class="tagbtn" data-sub="part">重试</button>')
}
async function fillInspector(keep=false){
 const k=key
 if(!geom||geomKey!==k){
   mapLoading()
   try{await ensureMap(k)}catch(e){if(k===key&&drawer==='pick')noIndex();return}
   if(drawer!=='pick'||key!==k)return
 }
 if(!geom){noIndex();return}
 L.setMap(geom)
 const body=$('#drawerBody'),old=body.scrollTop
 const is=pickMode==='part'
 const inn=is?partContent():distanceContent()
 body.innerHTML=`<div class="tabs"><button class="${is?'active':''}" data-sub="part">${icon('box')}查构件</button><button class="${!is?'active':''}" data-sub="measure">${icon('ruler')}量距</button></div>${inn}`
 if(is){
   $('#partfind').value=findText
   matches()
 }
 body.scrollTop=keep?old:0
 const tip=is?(selected?'':'点画面中的构件查看资料'):picks.length===2?'点新位置可重新量距':picks.length===0?'点画面选起点 A':'点画面选终点 B'
 hide('#lozenge',!tip)
 if(tip)setText('#lozenge',tip)
 ask()
}
function xyz(v,n=2){return v.map(x=>num(x,n)).join('，')}
function labelPart(p){return DATA.parts[p.id][0]}
function partContent(){
 let inn=''
 if(selected){
   const p=selected,[name,layer,when,step,mesh,faces,bound,origin]=DATA.parts[p.id]
   const [mat,rgb]=DATA.mats[p.mat],phase=DATA.steps[step]
   const bsize=bound.slice(3).map((n,i)=>num(n-bound[i]))
   const prj=esc(mat.replace(/^\d+\s+/,''))
   inn=`<section><div class="kicker">${key}　·　01 场景　第 ${photos[key].frame} 帧</div>
     <h3>${esc(name)}</h3>
     <p><span class="swatch" style="background:${rgb}"></span>${prj}</p>
     <div class="obsBtns"><button data-to="s">${icon('cross')} 对准选点</button>
     <button data-sub="clear">${icon('close')} 取消高亮</button>
     <button data-sub="from">${icon('ruler')} 从这里量距</button></div>
     ${kv({'到选点的距离':'约 '+num(p.dist)+' m','模型标高':num(p.pt[2])+' m','场景图层':esc(layer),'模型年代':esc(when)})}
     ${phase?`<p class="small">当代装配的第 ${step} 步为“${phase[0]}”。在 02 场景，第 ${phase[2]} 帧查看这一工序。</p>${inBook(phase[1],'查看装配')}`:'<p class="small">这件物体仅在历史场景中出现。</p>'}
     <details style="margin-top:13px"><summary>网格与模型坐标</summary>
     ${kv({'网格名':esc(mesh),'多边形数':faces.toLocaleString('en-US'),'选点 XYZ':xyz(p.pt),'物体原点':xyz(origin),'包围盒 XYZ':bsize.join(' × ')})}
     <p class="small">单位为米，X 向东，Y 向北，Z 向上。包围盒为整件物体在三个模型轴向上的跨度。模型年代含起点，不含终点。</p></details></section>`
 }else{
   inn=`<section><h3>${info(key).title}　·　${evYear(key)}</h3>
   <p>点选一件构件，可查看 Blender 中的物体名、材质、位置和对应装配步骤。也可以从下表选择，视线会转向它。</p></section>`
 }
 return inn+`<section><div class="kicker">整幅球面内可见的构件　·　${geom.list.length}</div>
    ${findbox('partfind','搜索物体、图层或网格名')}
    <div id="matches"></div>
    <p class="small">按投影占用的面积排序，省去极小的构件。取样按可见网格的前表面计算，透过玻璃看到的部分、镂空边缘及很细的线脚可能偏到邻近面。</p></section>`
}
function matches(more=false){
 const box=$('#matches')
 if(!box||!geom)return
 const result=geom.list.filter(p=>termMatch(DATA.parts[p].slice(0,5).join(' ').toLowerCase(),findText))
 const list=more?result:result.slice(0,18)
 box.innerHTML=list.map(p=>{
   const d=DATA.parts[p]
   return `<button data-object="${p}"><span>${esc(d[0])}</span><span>${esc(d[1].replace(/^.+?\//,''))}</span></button>`
 }).join('')+(list.length<result.length?`<button class="gold" data-sub="more">展开另外 ${result.length-list.length} 件 ${icon('next')}</button>`:!result.length?'<p>在此年代的这一站没有找到对应物体。</p>':'')
}
function separation(){
 if(picks.length!==2)return null
 const d=picks[1].pt.map((x,i)=>x-picks[0].pt[i]),total=Math.hypot(...d)
 return {total,h:Math.hypot(...d.slice(0,2)),rise:d[2],turn:angles(d)}
}
function distanceContent(){
 const d=separation()
 const k=picks.map((p,i)=>`<section>
 <div class="kicker">${i?'B　终点':'A　起点'}</div><h3>${esc(labelPart(p))}</h3>
 <p class="num">${xyz(p.pt)} m</p><button class="link" data-to="${i}">转向${i?'终':'起'}点 ${icon('cross')}</button>
 </section>`).join('')
 return `<section>${d?`<div class="kicker">模型直线距离　·　估算</div><div class="metric"><strong>${num(d.total)}</strong>米</div>
 ${kv({'水平距离':num(d.h)+' m','终点相对起点':(d.rise>0?'+':'')+num(d.rise)+' m','水平方位':d.h>.01?bearings(d.turn[0]):'—','仰角':d.total>.01?num(d.turn[1],1)+'°':'—'})}`:
 `<h3>${picks.length?'现在点选终点 B':'依次点选两个位置'}</h3>
 <p>可以转身或放大视角，再选第二个点。两个点之间计算空间直线距离。</p>`}
 ${picks.length?`<div class="obsBtns"><button data-sub="undo">${icon('undo')} 撤销一点</button><button data-sub="clear">清空</button></div>`:''}
 </section>${k}
 <section><p class="small">点坐标依次为东向、北向、标高，单位为米。深度和位置取自三维模型的六面投影，存在采样误差。测量细构件时请放大并避开边缘。请勿用作建筑实测或施工依据。</p></section>`
}
function clearSelected(){
 if(pickMode==='part')selected=null
 else picks=[]
 fillInspector()
}
function turnTo(p){
 if(!p)return
 const [b,e]=angles(p.vec)
 camera([b,e,Math.min(66,pose[2])],850)
}
function selectById(id){
 if(!geom||!geom.area[id])return
 const p=geom.getIndex(geom.centres[id],loc())
 if(!p||p.id!==id)return
 selected=p;fillInspector();turnTo(p)
}
function subPick(t){
 if(drawer!=='pick')return
 if(t==='clear'){clearSelected();return}
 if(t==='more'){matches(true);return}
 if(t==='part'||t==='measure')pickMode=t
 if(t==='undo')picks.pop()
 if(t==='from'&&selected){picks=[selected];pickMode='measure'}
 fillInspector()
}
async function inspect(v){
 if(clean||tour||pending||alt||!texA)return
 const k=key
 if(drawer!=='pick')setDrawer('pick')
 try{await ensureMap(k)}catch{return}
 if(k!==key||drawer!=='pick'||!geom)return
 const p=geom.get(v,loc())
 if(!p){tell('此处没有取到网格，可试着点选石墙、拱肋或窗框。');return}
 if(pickMode==='part')selected=p
 else{
   if(picks.length===2)picks=[]
   picks.push(p)
 }
 fillInspector()
}
function markPoints(){
 const selectedPts=pickMode==='part'?(selected?[selected]:[]):picks
 const ss=selectedPts.map(p=>screen(camX,p.vec))
 let pins='',line=''
 const both=ss.length===2&&ss.every(p=>p)
 if(both)line=`<line x1="${ss[0][0]*width}" y1="${ss[0][1]*height}" x2="${ss[1][0]*width}" y2="${ss[1][1]*height}" stroke="#0d2830" stroke-width="5"/><line x1="${ss[0][0]*width}" y1="${ss[0][1]*height}" x2="${ss[1][0]*width}" y2="${ss[1][1]*height}" class="motion-line"/>`
 for(let i=0;i<ss.length;i++){
   const p=ss[i]
   if(!p||p[0]<0||p[0]>1||p[1]<0||p[1]>1)continue
   const text=pickMode==='part'?num(selected.dist)+' m':(i?'B':'A')+(i&&both?' · '+num(separation().total)+' m':'')
   const nearRight=(1-p[0])*width<((text.length+2)*8+25+(tiny()?0:56))
   const flip=nearRight||both&&ss[i][0]<ss[1-i][0]&&p[0]*width>90
   pins+=`<div class="pin ${flip?'flip':''}" style="left:${p[0]*100}%;top:${p[1]*100}%"><em>${text}</em></div>`
 }
 tag('pinset',!!pins);write('#lineOverlay',line);write('#points',pins)
}

function tourDuration(){
 return Math.max(8500,Math.min(16300,photos[key].read.length*204+2400))
}
function tourPose(){
 const [k,i]=DATA.tour[ti]
 return info(k).focus[i].slice(1)
}
function tourPanel(){
 if(!tour)return
 const m=photos[key],s=info(key),count=DATA.tour.length,caption=info(DATA.tour[ti][0]).focus[DATA.tour[ti][1]][0]
 let text=ti===32?'再低头看横厅地面。坠落的石块和空出的拱间在同一条竖线上。碎块的形状与散布按模型推演。':m.read
 const ctrl=(action,i,title,disabled=false)=>`<button class="ico" data-do="${action}" title="${title}" aria-label="${title}" ${disabled?'disabled':''}>${icon(i)}</button>`
 write('#player',`<div class="sceneCap"><div class="context"><span class="num">${pad(ti+1)} / ${count}</span>　${s.title} · ${caption}</div>
   <h2><b>${m.y}</b>${m.label}</h2></div><div class="playerctls">
   ${ctrl('tp','left','上一幕',!ti)}
   ${ctrl('toggle',travel?'pause':'play',travel?'暂停':'播放')}
   ${ctrl('tn','right','下一幕',ti+1===count)}
   <button id="speed" data-do="speed" class="num" title="切换播放速度">${pace}×</button>
   ${ctrl('leave','close','结束漫游')}</div>
   <p>${text}</p><input type="range" min="0" max="${(count-1)*100+99}" step="1" value="${Math.floor(ti*100+Math.min(99,elapsed/tourDuration()*100))}" class="timeline" aria-label="漫游进度">`)
}
function beginTour(){
 stopMotion();closeDrawer();closeMap();leaveCompare();setClean(false)
 tag('touring',true);hide('#player',false)
 tour=true;travel=true;ti=0;elapsed=0
 gotoTour(0)
}
function exitTour(){
 if(!tour)return
 tour=false;travel=false
 if(pending){serial++;pending=false;hide('#busy')}
 moving=null;hide('#player');hide('#error')
 tag('touring',false);refresh();ask()
}
function gotoTour(i,sub=0){
 if(!tour||i<0||i>=DATA.tour.length)return
 ti=i;elapsed=0
 const [k,f]=DATA.tour[ti],pos=tourPose()
 return openAt(k,{pos,look:info(k)===info(key),ms:1800,then:()=>{
   if(!tour)return
   elapsed=tourDuration()*sub
   if(travel&&!moving&&!reduced.matches&&L.gl)pose=normPose([pos[0]-3,pos[1]-1.4,pos[2]+4])
   tourPanel();ask()
 }})
}
function playPause(on=!travel){
 if(!tour)return
 if(on&&ti===DATA.tour.length-1&&elapsed>=tourDuration()-1){
   travel=true;gotoTour(0);return
 }
 travel=!!on;moving=null;tourPanel();ask()
}
function stepTour(dt){
 elapsed+=dt*pace
 const frac=clamp(elapsed/tourDuration(),0,1)
 if(!moving&&!reduced.matches&&L.gl){
    const ms=dt*pace*.001
    pose=normPose([pose[0]+ms*.54,pose[1]+ms*.18,pose[2]-ms*.47])
 }
 const q=$('#player .timeline')
 if(q)q.value=ti*100+Math.round(frac*99)
 if(frac<1)return
 if(ti+1<DATA.tour.length)gotoTour(ti+1)
 else{playPause(false);tell('已走完全部站位。按播放键可从头回看。')}
}
function setClean(b){
 if(tour&&b)return
 if(b){
   closeDrawer();closeMap();tell('')
 }
 clean=!!b;tag('clean',clean);hide('#returnBtn',!clean)
}
async function fullscreen(){
 let d=document,el=d.documentElement
 try{
   if(d.fullscreenElement||d.webkitFullscreenElement)await (d.exitFullscreen||d.webkitExitFullscreen).call(d)
   else {
     const fn=el.requestFullscreen||el.webkitRequestFullscreen
     if(!fn)throw new Error()
     await fn.call(el)
   }
 }catch{
   if(!clean)setClean(true)
   tell('浏览器未提供全屏，已收起界面。点右上角可返回。')
 }
}
function goBack(){
 if(!$('#error').hidden&&texA)hide('#error')
 else if(browse)closeMap()
 else if(drawer)closeDrawer()
 else if(tour)exitTour()
 else if(clean)setClean(false)
 else if(alt)leaveCompare()
 else stopMotion()
}
function zoom(k,ms=230){
 camera([pose[0],pose[1],pose[2]*k],ms)
}
const act={
 browse:openMap,
 compare,
 pick:()=>setDrawer('pick'),
 notes:()=>setDrawer('notes'),
 info:()=>setDrawer('info'),
 save:saveImage,
 plus:()=>zoom(.8),minus:()=>zoom(1.25),reset:()=>camera(tour?tourPose():info(key).pose,800),
 rotate:()=>spinOn(!spin),
 full:fullscreen,
 clean:()=>setClean(!clean),
 close:goBack,
 north:()=>camera([0,0,pose[2]],860),
 tour:beginTour,
 prev:()=>walk(-1),next:()=>walk(1),
 tp:()=>gotoTour(ti-1),tn:()=>gotoTour(ti+1),
 toggle:()=>playPause(),
 leave:exitTour,
 speed:()=>{pace=pace===1?1.5:pace===1.5?2:pace===2?.75:1;tourPanel()}
}
document.addEventListener('click',e=>{
 const t=e.target.closest('button')
 if(!t||t.disabled)return
 const d=t.dataset
 if(d.do&&act[d.do])act[d.do]()
 else if(d.site)goSite(d.site)
 else if(d.year)changeYear(d.year)
 else if(d.focus!=null)focusAt(+d.focus)
 else if(d.map)setMapSelection(d.map)
 else if(d.level!=null){
    let level0=+d.level
    const c=storey(info(key).id)===level0?info(key).id:ids.find(v=>storey(v)===level0)
    setMapSelection(c)
 }
 else if(d.sub)subPick(d.sub)
 else if(d.to!=null)turnTo(d.to==='s'?selected:picks[+d.to])
 else if(d.object)selectById(+d.object)
 else if(d.quality){lite=d.quality==='lite';openAt(key,{keep:true,immediate:true})}
})
document.addEventListener('input',e=>{
 const t=e.target
 if(t.id==='placefind'){query=t.value;drawStations();$('#stations').scrollTop=0}
 if(t.id==='partfind'){findText=t.value;matches()}
 if(t.matches('#player .timeline')){
   travel=false;moving=null
   const i=Math.floor(t.value/100),[k,focus]=DATA.tour[i],m=photos[k]
   const title=$('#player h2')
   if(title)title.innerHTML=`<b>${m.y}</b>${m.label}`
 }
})
document.addEventListener('change',e=>{
 if(e.target.matches('#player .timeline')){
    const v=+e.target.value
    gotoTour(Math.floor(v/100),(v%100)/100)
 }
})
document.addEventListener('keydown',e=>{
 if(e.defaultPrevented||e.metaKey||e.ctrlKey||e.altKey)return
 let k=e.key.toLowerCase()
 if(k==='escape'){e.preventDefault();goBack();return}
 if(browse&&k==='tab'){
   const els=$$('#catalog :is(button:not(:disabled),input)').filter(v=>v.getClientRects().length)
   const a=els.indexOf(document.activeElement)
   if(els.length&&(a<0||!e.shiftKey&&a===els.length-1||e.shiftKey&&a===0)){
      els[e.shiftKey?els.length-1:0].focus();e.preventDefault()
   }
   return
 }
 if(e.target.matches('input,textarea,select'))return
 if(k===' '&&e.target.matches('button,a,summary'))return
 if(browse){if(k==='m')closeMap();return}
 if(e.target.id==='handle'&&['arrowleft','arrowright','home','end'].includes(k)){
   setSplit(k==='home'?.03:k==='end'?.97:split+(k==='arrowleft'?-.03:.03))
   e.preventDefault();return
 }
 if(k.startsWith('arrow')){
   e.preventDefault()
   const b=pose[2]*(e.shiftKey?.32:.12)
   const x=({arrowleft:-b,arrowright:b})[k]||0,y=({arrowup:b,arrowdown:-b})[k]||0
   camera([pose[0]+x,pose[1]+y,pose[2]],e.repeat?0:160)
   return
 }
 const action=({m:'browse',c:'compare',i:'pick',h:'notes',r:'reset',v:'clean',f:'full','+':'plus','=':'plus','-':'minus',' ':'tour'})[k]
 if(!action||e.repeat)return
 e.preventDefault()
 if(tour&&action==='tour'){playPause();return}
 if(tour&&!['full','reset','plus','minus'].includes(action))return
 if(clean&&!['full','clean','reset','plus','minus'].includes(action))setClean(false)
 act[action]()
})
function gripAt(e){setSplit((e.clientX-world.getBoundingClientRect().left)/width)}
$('#grip').onpointerdown=e=>{e.currentTarget.setPointerCapture(e.pointerId);gripAt(e);stopMotion()}
$('#grip').onpointermove=e=>{if(e.currentTarget.hasPointerCapture(e.pointerId))gripAt(e)}
const pointers=new Map()
let touching=false,triggerTap=0,prevTap=0,px0=0,py0=0,step0=0
function spread(){
 const [a,b]=[...pointers.values()]
 return Math.hypot(b[0]-a[0],b[1]-a[1])
}
cv.addEventListener('pointerdown',e=>{
 if(e.button!==0&&e.pointerType!=='touch')return
 e.preventDefault()
 clearTimeout(triggerTap);cv.setPointerCapture(e.pointerId)
 pointers.set(e.pointerId,[e.clientX,e.clientY])
 if(pointers.size===1){
   px0=e.clientX;py0=e.clientY;step0=performance.now();touching=false
   stopMotion()
 }
 if(pointers.size>1)touching=true
})
cv.addEventListener('pointermove',e=>{
 if(!pointers.has(e.pointerId))return
 e.preventDefault()
 const a=pointers.get(e.pointerId),dx=e.clientX-a[0],dy=e.clientY-a[1]
 const multi=pointers.size>1,dist=multi?spread():0
 if(!touching&&Math.hypot(e.clientX-px0,e.clientY-py0)<4)return
 touching=true;tag('dragging',true)
 pointers.set(e.pointerId,[e.clientX,e.clientY])
 if(multi){
   const after=spread()
   if(dist>1&&after>1)pose=normPose([pose[0],pose[1],pose[2]*dist/after])
 }else{
   const a=axes(pose,width,height)
   const turn=deg*2*Math.atan(a.tx)*1.22/width,tilt=deg*2*Math.atan(a.ty)*1.22/height
   pose=normPose([pose[0]-turn*dx,pose[1]+tilt*dy,pose[2]])
 }
 ask()
})
function lift(e){
 if(!pointers.has(e.pointerId))return
 pointers.delete(e.pointerId)
 if(pointers.size)return
 tag('dragging',false)
 const t=performance.now()
 if(e.type!=='pointerup'||touching||!camX||t-step0>700)return
 if(t-prevTap<260){clearTimeout(triggerTap);prevTap=0;act.reset();return}
 prevTap=t
 if(clean||tour||alt)return
 const rect=world.getBoundingClientRect()
 const vec=ray(axes(pose,width,height),(e.clientX-rect.left)/width,(e.clientY-rect.top)/height)
 triggerTap=setTimeout(()=>inspect(vec),270)
}
cv.addEventListener('pointerup',lift)
cv.addEventListener('lostpointercapture',lift)
cv.addEventListener('pointercancel',lift)
cv.addEventListener('wheel',e=>{
 e.preventDefault()
 let diff=e.deltaY*(e.deltaMode===1?12:e.deltaMode===2?300:1)
 zoom(Math.exp(clamp(diff*(e.ctrlKey?.009:.0015),-.23,.23)),0)
},{passive:false})
cv.addEventListener('webglcontextlost',e=>{
 e.preventDefault();stopMotion()
 write('#error','<h3>图形设备已暂停</h3><p>可重新载入本页。使用说明里可选择节省内存。</p><button id="reload" class="cta">重新载入</button>');hide('#error',false)
 $('#reload').onclick=()=>location.reload()
})
cv.addEventListener('webglcontextrestored',()=>location.reload())
window.addEventListener('resize',onResize)
window.addEventListener('hashchange',()=>{
 if(tour)exitTour();closeMap();closeDrawer()
 const q=parseStart(location.hash)
 openAt(q.k,{pos:q.pos})
})
document.addEventListener('visibilitychange',()=>{
 if(!document.hidden)ask()
})
startOnce()

