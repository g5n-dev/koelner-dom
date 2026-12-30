
const $=q=>document.querySelector(q), $$=q=>Array.from(document.querySelectorAll(q))
const data=JSON.parse($('#records').textContent)
const zpad=(n,d=2)=>String(n).padStart(d,'0'),num=n=>Number(n).toLocaleString('en-US'),scalehtml=s=>String(s).replace(/[<>"'&]/g,v=>'&#'+v.charCodeAt(0)+';')
const ic=k=>'<svg viewBox="0 0 24 24" aria-hidden="true"><use href="#'+k+'"/></svg>'
const box=(q,vis)=>{$(q).hidden=!vis}
function icons(){$$('[data-i]').forEach(a=>a.outerHTML=ic(a.dataset.i))}
function lit(b,yes){b.classList.toggle('on',yes);b.setAttribute('aria-pressed',String(yes))}
const ext=(title,url)=>`<a class="external" rel="noopener noreferrer" target="_blank" href="${url}">${title} ${ic('new')}</a>`
const btn=(text,key,val,more='',css='taglink')=>`<button class="${css}" data-${key}="${val}">${text}${more?ic(more):''}</button>`
const each=(str,cb)=>str.split(' ').map(cb).join('')
const getAsset=k=>data.web?fetch('assets/'+k+'.bin').then(r=>{
 if(!r.ok)throw Error('无法加载模型 '+k)
 return r.arrayBuffer()
}):$('#asset-'+k).textContent
const picture=k=>data.web?'assets/'+k+'.webp':'data:image/webp;base64,'+getAsset(k)
const shortName=i=>i===7?'玛利亚':data.items[i].zh
const figureID=i=>'f'+zpad(i), current=()=>data.items[figure]
const geom=()=>data.geom[figureID(figure)]
const isOrb=()=>mode==='orbit'
const frag=$('#theatre'),canvas=$('#object'),image=$('#photo'),rail=$('#strip')
const reduce=matchMedia('(prefers-reduced-motion:reduce)'),mobile=()=>matchMedia('(max-width:760px) and (orientation:portrait),(max-width:610px)').matches
const styles={view:'整组',body:'主像',bust:'上身',icon:'持物',head:'面容',foot:'托座',crown:'华盖',angel:'乐师',tool:'乐器',apart:'拆解'}
const surfaces=['彩绘','素石','局部贴金','刻线']
const initial=(window.location.hash.match(/^#(?:F|f)?(\d\d?)(?:[.,-](\w+))?/)||[])
let figure=Number.isInteger(+initial[1])&&+initial[1]<=13?+initial[1]:5
let tab='essay',mode='orbit',style=initial[2]in styles?initial[2]:'body',renderer=null,go=0,promiseMask,unavailable=false
let maskAll=1023,mask=1023,selected=-1,selMat='',solo=-1,split=0,power=1,light=-43,finish=0
let camera={az:7,el:-2,at:[0,-.12,6.74],height:2.75}
let zoom=1,panX=0,panY=0,workIndex=0,timer=0,prevFocus=null,viewMode='orbit'
let tween=null,raf=0,auto=false,last=0,panning=false,drawing=false,statusID=0,activePhoto=null,settleTimer=0
const offsets=[[0,0,-.52],[-1.332,-.05,.02],[1.381,-.02,.04],[-2.742,0,.468],[-2.731,0,-.103],[2.671,-.045,-.05],[0,.03,.294],[1.867,0,.417],[-1.664,.00,.363],[-2.725,-.02,.398]]
function hint(str,ms=2200){
 clearTimeout(statusID)
 $('#notebook').textContent=str;box('#notebook',true)
 statusID=setTimeout(()=>box('#notebook',false),ms)
}
function allowGL(){
 if(unavailable||!window.WebGL2RenderingContext||!window.DecompressionStream)return false
 try{if(!renderer)renderer=createRenderer(canvas);return !!renderer}
 catch(e){console.warn(e.message);unavailable=true;return false}
}
function delta(x){return offsets.flat().map(n=>n*x)}
function strip(){
 rail.innerHTML=data.items.map((d,j)=>`<button data-j="${j}" title="F${zpad(j)}　${d.zh}" aria-label="${d.zh}"><img alt="" draggable="false" src="${picture(d.thumb)}"><span>${shortName(j)}</span></button>`).join('')
}
function markstrip(){
 $$('[data-j]').forEach(b=>lit(b,+b.dataset.j===figure))
 const b=rail.querySelector('.on')
 if(b){
   const w=rail.clientWidth,x=b.offsetLeft-rail.offsetLeft
   if(x<rail.scrollLeft+4||x+b.offsetWidth>rail.scrollLeft+w-4)rail.scrollTo({left:x-w/2+b.offsetWidth/2,behavior:reduce.matches?'instant':'smooth'})
 }
}
function selectHeader(){
 $$('#modes button').forEach(b=>lit(b,b.dataset.mode===mode))
 $$('#tabs button').forEach(b=>lit(b,b.dataset.tab===tab))
 $$('.leaf').forEach(a=>a.hidden=a.id!==tab)
 $('#where').innerHTML=`<em>F${zpad(figure)}</em>　·　${figure<4?'南列':figure<7?'东端南侧':figure<10?'东端北侧':'北列'}`
 $('#serial').textContent=zpad(figure+1)+' / 14'
 $('#cn').textContent=current().zh;$('#de').textContent=current().de
 document.title=current().zh+' · 柱上的小教堂｜科隆大教堂'
 markstrip()
}
function plan(){
 // 投影取自 00 场景中的 14 个原点。东在右，北在上。
 let dots=data.items.map(d=>[28+(d.origin[0]-94.4)*8.25,66-d.origin[1]*7.18])
 let p=dots.map(([x,y])=>x.toFixed(2)+' '+y.toFixed(2)).join(' ')
 let bays='';for(let i=0;i<3;i++){
   let xx=dots[i][0],x1=dots[i+1][0];bays+=`M${xx} 23L${x1} 109M${xx} 109L${x1} 23M${xx} 23V109`
 }
 let fan=dots.slice(3,11).map(([x,y])=>'M207 66L'+x+' '+y).join(' ')
 let html=`<div class="planWrap"><div class="planHeading"><span class="sectionTitle">唱诗班柱位</span><small>${zpad(figure+1)}  /  14</small></div>
 <div class="plan"><svg viewBox="0 0 342 132" aria-hidden="true">
   <path d="M4 23H28M4 109H28M${p}" stroke="#927e60" stroke-width="1.65"/>
   <path d="M7 7H209C275 7 311 25 311 66S275 125 209 125H7M10 13H210C267 13 304 28 304 66S267 119 210 119H10"/>
   <path d="${bays}${fan}" opacity=".64"/>
   <path d="M9 66H315" stroke-width=".66" stroke-dasharray="4 4"/>
   <rect x="197" y="48" width="21" height="36" stroke="#a39276" fill="#ece4d1" stroke-width=".9"/>
   <path d="M200 51H215V81H200ZM317 66h15l-5-3m5 3-5 3" opacity=".97"/>
   <text x="322" y="59">东</text><text x="11" y="58">西</text>
 </svg>`
 html+=dots.map(([x,y],i)=>`<button style="left:${x/3.42}%;top:${y/1.32}%" data-j="${i}" title="F${zpad(i)}　${data.items[i].zh}" aria-label="转到${data.items[i].zh}">${i}</button>`).join('')
 return html+'</div><p class="note">朝祭坛方向看，南列在右手边。点选柱位可换像。</p></div>'
}
function essay(){
 const d=current(),pair=[13,13,9,10,12,7,7,6,6,2,3,3,9,1][figure]
 const song=d.music!=='塔刹',topic=['angel','crown','tool'].includes(style)
 let html=`<h3>${topic?(song?d.music+'与乐师':'没有乐师的尖顶'):d.text[0]}</h3><p class="lead">${topic?d.text[3]:d.text[1]}</p>`
 html+=`<p>${topic?d.text[1]:d.text[2]}</p><div class="viewChips">`
 if(isOrb())html+=btn(figure===13?'看托座':figure===2?'看楼阁':'近看持物','detail',figure===13?'foot':figure===2?'crown':'icon','focus')
 html+=btn('对照'+shortName(pair),'j',pair,'arrow')+'</div>'
 html+=`<button class="motif" data-detail="${topic?'body':song?'angel':'crown'}"><img alt="" src="${picture(topic?d.thumb:d.detail)}"><div><small>${topic?'回到主像':song?'华盖上方的乐师':'东端的华盖'}</small><b>${topic?d.zh:song?d.music:'贴金塔刹'}</b></div>${ic('arrow')}</button>`
 html+=plan()+`<div class="footline">${ext('教堂原件图录',d.url)} ${btn('定年与复原','do','sources','book')}</div>`
 $('#essay').innerHTML=html
 markstrip()
}
function panelParts(){
 const m=geom(),d=current()
 let html=`<div class="assembly"><div><h3>分开看构造</h3>${btn('复原全部','do','unfoldReset','return')}</div><label for="assemble"><span class="sectionTitle">拆开程度</span><output id="exVal"></output></label><input id="assemble" aria-label="拆开程度" type="range" min="0" max="100" value="${Math.round(split*100)}"></div>`
 html+='<div class="groupList">'+m.parts.map((t,i)=>`<div data-line="${i}"><button data-part="${i}"><span>${zpad(i)}</span>${t.group}</button><button class="lab" data-solo="${i}" title="单看${t.group}" aria-label="单看${t.group}">${ic('focus')}</button><button class="lab" data-toggle="${i}" title="显隐${t.group}" aria-label="显隐${t.group}">${ic('eye')}</button></div>`).join('')+'</div>'
 html+=`<div id="selectionBody"></div><p class="note">点模型或部件名选中，再点一次取消。右侧按钮可单看或隐藏。拆开距离仅作观察用。</p><div class="viewChips">${btn('彼得的装配工序','do','work','arrow')}</div>`
 $('#pieces').innerHTML=html
 $('#assemble').addEventListener('input',e=>spread(+e.currentTarget.value*.01))
 panelSelection()
}
function panelSelection(){
 if(!$('#assemble'))return
 const d=current(),m=geom()
 $('#assemble').value=Math.round(split*100);$('#exVal').value=`${Math.round(split*100)}%`
 $$('[data-line]').forEach((p,i)=>{
   p.classList.toggle('selected',i===selected);p.classList.toggle('out',!(mask&(1<<i)))
   const b=p.querySelector('[data-toggle]'),yes=!!(mask&(1<<i))
   b.innerHTML=ic(yes?'eye':'blind')
   b.setAttribute('aria-pressed',String(yes))
   lit(p.querySelector('[data-solo]'),solo===i)
   p.querySelector('[data-part]').setAttribute('aria-pressed',String(i===selected))
 })
 const holder=$('#selectionBody'),picked=m.parts[selected]
 if(picked){
   let v=d.parts.find(p=>p.index===selected)
   holder.innerHTML=`<div class="partfooter">${btn(solo===selected?'回到整尊':'单看这组','solo',selected,'','mainAction')}${btn('定位','focus',selected,'focus','')}${btn('取消选中','do','clearSel','','readmore')}</div>
   <div class="groupInfo"><h3>${picked.group}</h3><p>${selMat?'触点材质　'+selMat:'数字雕塑第 '+zpad(selected)+' 组'}</p><p class="note">${num(v.faces)} 面，${num(v.hi-v.lo)} 个顶点。</p></div>`
 }else holder.innerHTML=''
 let mini=$('#miniStatus');mini.hidden=!picked||(!mobile()&&!document.body.classList.contains('zoomed'))
 if(picked)mini.innerHTML=`${picked.group}　${btn(solo===selected?'整尊':'单看','solo',selected)}　${btn('取消','do','clearSel')}`
}
function indexPanel(){
 const d=current(),g=d.gallery,l=d.in_place,x=d.origin
 let line=(a,b)=>`<tr><th>${a}</th><td>${b}</td></tr>`
 let jump=(pick,t)=>t.map((m,i)=>btn(m.frame,'jump',pick+':'+i,'','')).join('')
 let t=`<h3>定位到 Blender</h3><p class="note">在精雕版场景中输入帧号。下表也能直接打开对应的渲染图版。</p>
 <table class="stat">${line('场景 14',jump('plate',g))}${line('场景 16',jump('site',l))}${line('实体网格',num(d.faces)+' 面')}${line('原始顶点',num(d.vertices))}${line('实时三角面',num(geom().nt))}${line('顶点组',d.parts.length+' 组')}${line('材质槽',d.materials+' 个')}${line('原位 XYZ（米）',x.map(n=>n.toFixed(3)).join(' / '))}</table>
 <p class="note">${d.object}<br>场景 00 的物体名为“现　柱像 · ${zpad(figure)}”。模型用米，向东为 X 正向，向北为 Y 正向。柱像原点在地坪高度。</p>
 <button data-do="work" id="workLink"><span>场景 15　彼得分步装配</span>${ic('play')}</button>
 <p class="note">表面经过数字设色。尺寸、铭带、衣纹和局部姿势含推演。雕塑的真实定年有分歧。</p>
 <div class="footline">${ext('原件页面',d.url)}${btn('查看依据','do','sources','book')}</div>`
 $('#index').innerHTML=t
 document.querySelectorAll('[data-jump]').forEach(b=>lit(b,mode===b.dataset.jump.split(':')[0]&&+b.dataset.jump.split(':')[1]===activePhoto?.index))
}
function tabSelect(t,up=true){
 tab=t;selectHeader()
 if(tab==='essay')essay()
 if(tab==='pieces')panelParts()
 if(tab==='index')indexPanel()
 if(up)$('#scroll').scrollTop=0
 if(isOrb())demand()
}
function mobileFocus(){if(mobile())window.scrollTo({top:0,left:0,behavior:reduce.matches?'instant':'smooth'})}
function updateURL(){
 try{history.replaceState(null,'','#F'+zpad(figure)+'-'+style)}catch(_){}
}
function setTitle(){
 activePhoto=null
 const wasOrb=isOrb()
 frag.classList.toggle('flat',!wasOrb)
 frag.classList.toggle('workshop',mode==='work')
 selectHeader()
 box('#photo',!wasOrb);box('#object',wasOrb);box('#workSteps',mode==='work')
 box('#miniStatus',false);box('#loadfail',false);box('#hoverTag',false)
 if(!wasOrb)closePalette()
 document.querySelectorAll('[data-do="parts"]').forEach(b=>lit(b,tab==='pieces'))
 updateURL()
}


function cameraPreset(k){
 const g=geom(),aspect=Math.max(.2,frag.clientWidth/Math.max(1,frag.clientHeight))
 const oface=g.parts[3],tx=(oface.lo[0]+oface.hi[0])*.5
 let yaw=figure===10||figure===11?-8.2:7.9
 const w=aspect<1?.685:.81
 let rows={
    view:[5.2,-2,[0,0,7.827],6.39,1.15],
    body:[yaw,-2,[0,-.102,6.426],3.234,1.108],
    bust:[yaw,2,[0,-.134,7.342],1.153,1.071],
    head:[-7.8,-2,[tx,-.083,7.593],.648,.469],
    icon:[-3,-2,[0,-.237,7.025],figure===9||figure===11?1.590:1.238,1.103],
    crown:[10,-7,[0,-.118,8.777],2.208,1.303],
    foot:[8,-6,[0,-.132,5.371],1.123,1.269],
    angel:[5,-1,[0,-.125,10.051],1.384,.682],
    tool:[6,1,[0,-.193,10.202],.647,.567],
    apart:[2,.6,[0,0,7.850],7.739,7.057]
 }
 const [az,el,at,h,width]=rows[k]||rows.body
 return {az,el,at,height:Math.max(h,width/(aspect*w))}
}
function selectedCamera(id){
 const g=geom().parts[id],size=sub(g.hi,g.lo),sp=frag.clientWidth/Math.max(frag.clientHeight,1)
 const cam={az:camera.az,el:camera.el,at:add(scaled(add(g.hi,g.lo),.5),scaled(offsets[id],split)),height:Math.max(.21,norm(size)*1.162,norm(size)*1.186/(sp*.78))}
 if(Math.abs(cam.az%360)>79)cam.az=7
 if(Math.abs(cam.el)>45)cam.el=-3
 return cam
}
function cropMask(){
 if(solo>=0||mask!==maskAll||selected>=0||tab==='pieces'||split>.001)return mask
 if(['body','bust','head','icon','foot'].includes(style))return 63
 if(['angel','tool'].includes(style))return 896
 if(style==='crown')return canopies()?448:192
 return mask
}
function toScene(h=split){
 return {...camera,selected,finish,light,strength:power,mask:cropMask(),delta:delta(h)}
}
function fitMeasure(){
 const cssH=frag.clientHeight
 const units=camera.height/Math.max(1,cssH)
 const ideal=Math.min(frag.clientWidth/5,92)*units
 const m=[.001,.002,.005,.01,.02,.05,.1,.2,.25,.5,1,2,5,10].filter(x=>x<=ideal).at(-1)||.001
 $('#measure b').style.width=(m/units)+'px'
 $('#measure span').textContent=m>=1?m+' m':m>=.01?Math.round(m*100)+' cm':Math.round(m*1000)+' mm'
}
function paint(coarse=false){
 if(!renderer||!isOrb()||!renderer.ready||renderer.face.j!==figure)return
 const W=frag.clientWidth,H=frag.clientHeight
 const scale=coarse?Math.min(1,Math.sqrt(650000/(W*H))):Math.min(2.5,Math.max(1.94,devicePixelRatio||1),Math.sqrt((mobile()?2410000:4550000)/(W*H)))
 renderer.draw(toScene(),Math.round(W*scale),Math.round(H*scale))
 fitMeasure()
}
function demand(){
 if(!raf)raf=requestAnimationFrame(frame)
}
function refine(){
 clearTimeout(settleTimer);settleTimer=setTimeout(()=>{drawing=false;demand()},190)
}
function animate(){
 drawing=true;demand();refine()
}
function frame(t){
 raf=0
 if(document.hidden||!isOrb())return
 const dt=bound((t-last)/1000,0,.17);last=t
 if(auto){camera.az=(camera.az+dt*15.25)%360}
 if(tween){
   let {a,b,start,duration}=tween
   let p=bound((t-start)/duration,0,1)
   p=p*p*(3.-2.*p)
   let rot=((b.az-a.az)%360+540)%360-180
   camera={az:a.az+rot*p,el:a.el+(b.el-a.el)*p,
       at:a.at.map((q,i)=>q+(b.at[i]-q)*p),height:Math.exp(Math.log(a.height)*(1-p)+Math.log(b.height)*p)}
   split=a.split+(b.split-a.split)*p
   if($('#exVal')&&tab==='pieces'){$('#exVal').value=Math.round(split*100)+'%';$('#assemble').value=Math.round(split*100)}
   if(p>=1){camera={az:b.az,el:b.el,height:b.height,at:b.at};split=b.split;tween=null}
 }
 paint(!!(auto||tween||drawing||pointers.size))
 if(auto||tween)demand()
}
function seek(c,anim=true,h=split){
 tween=null
 if(reduce.matches||!anim){camera=c;split=h;demand()}
 else{tween={a:{...camera,split},b:{...c,split:h},start:performance.now(),duration:432};demand()}
}
function spin(active){
 auto=active;const b=$('[data-do="rotate"]');lit(b,auto)
 b.innerHTML=ic(auto?'pause':'rotate')
 b.title=auto?'暂停':'自动旋转';b.setAttribute('aria-label',b.title)
 demand()
}
function wipeOptions(){
 box('#miniStatus',false);selected=-1;selMat='';maskAll=(1<<geom().parts.length)-1
 mask=maskAll;solo=-1;split=0
}
function cancelSelection(){
 selected=-1;selMat='';if(solo!==-1){mask=maskAll;solo=-1}
 panelSelection();demand()
}
function spread(pos){
 if(!isOrb())return
 spin(false);tween=null
 split=bound(pos,0,1)
 if(style!=='apart'||solo!==-1){style='apart';solo=-1;mask=maskAll;camera=cameraPreset('apart')}
 panelSelection();assignStyles();animate()
}
function switchPart(i,paintName='',byTouch=false){
 spin(false);tween=null
 if(selected===i&&!paintName){cancelSelection();return}
 selected=i;selMat=paintName
 if(solo>=0&&solo!==i){solo=-1;mask=maskAll}
 mask|=1<<i
 if(tab!=='pieces')tabSelect('pieces')
 panelSelection();demand()
 if(!byTouch&&split<.36)seek(selectedCamera(i))
 if(byTouch&&!mobile()&&!document.body.classList.contains('zoomed')){
   const row=$('[data-line="'+i+'"]')
   if(row)row.scrollIntoView({block:'nearest',behavior:reduce.matches?'instant':'smooth'})
 }
}
function togglePart(i){
 spin(false);tween=null
 if(solo>=0){solo=-1;mask=maskAll}
 let result=mask^(1<<i)
 if(!result){hint('请至少保留一组可见部件');return}
 mask=result
 if((mask&(1<<selected))===0){selected=-1;selMat=''}
 panelSelection();demand()
}
function seeSolo(i){
 spin(false);tween=null
 if(solo===i){mask=maskAll;solo=-1;selected=-1;seek(cameraPreset(split>0?'apart':'body'))}
 else{
   mask=1<<i;selected=i;solo=i;selMat=''
   seek(selectedCamera(i))
 }
 panelSelection();mobileFocus()
}
function canopies(){return [6,7].includes(figure)}
function possible(){
 if(mode==='plate')return current().gallery.map(v=>v.style)
 if(mode==='site')return current().in_place.map(v=>v.style)
 return ['view','body','head','icon','foot','crown',...canopies()?[]:['angel','tool']]
}
function syncStyle(){
 if(style==='apart'&&isOrb())return
 const ps=possible()
 if(!ps.includes(style)){
   if(canopies()&&(style==='angel'||style==='tool'))style='crown'
   else if(!canopies()&&['tool','crown'].includes(style))style='angel'
   else if(style==='head'&&ps.includes('bust'))style='bust'
   else if(style==='bust'&&ps.includes('head'))style='head'
   else style='body'
 }
}
function assignStyles(){
 const ps=possible()
 const k=$('#presets')
 k.innerHTML=ps.map(s=>btn(styles[s],'preset',s,'','')).join('')
 k.querySelectorAll('button').forEach(b=>lit(b,b.dataset.preset===style))
 updateURL()
}
function preset(k,anim=true){
 spin(false)
 if(k==='tool'&&canopies())k='crown'
 style=k;syncStyle();assignStyles()
 if(isOrb()){
   selected=solo=-1;selMat='';mask=maskAll
   seek(cameraPreset(style),anim,style==='apart'?1:0)
   panelSelection()
 }else photo()
 if(tab==='essay'){essay();$('#scroll').scrollTop=0}
 if(tab==='index')indexPanel()
}
async function turn(index,what=mode,kind=style,scroll=false){
 const tag=++go,lastMode=mode,lastFigure=figure
 stopPlay();spin(false);closePalette();box('#busy',true);clearTimeout(settleTimer);drawing=false
 figure=(index+14)%14
 mode=what;style=kind
 if(mode==='work'){figure=5;style='body'}
 if(isOrb()&&!allowGL()){
    mode='plate';unavailable=true
    hint('三维预览需要 WebGL 2 和流式解压，已切到陈列图版。',4700)
 }
 if(tab==='pieces'&&!isOrb())tab='essay'
 if(what==='work')tab='index'
 wipeOptions();tween=null
 syncStyle();setTitle();assignStyles()
 if(mode!=='work')viewMode=mode
 const d=current()
 if(isOrb()){
   const g=figureID(figure)
   try{
     if(!promiseMask)promiseMask=uncompress(getAsset('damask')).then(a=>{renderer.setMask(data.geom.damask,a)}).catch(e=>{promiseMask=null;throw e})
     const sequence=renderer.face?.j===figure?null:uncompress(getAsset(g))
     const [_,bytes]=await Promise.all([promiseMask,sequence])
     if(tag!==go)return
     if(bytes)renderer.setModel(data.geom[g],bytes)
     split=style==='apart'?1:0
     camera=cameraPreset(style)
     srgb()
     paint();box('#busy',false)
   }catch(e){
     if(tag===go){box('#busy',false);box('#loadfail',true);console.warn(e.message)}
   }
 }else photo()
 if(tag!==go)return
 tabSelect(tab,lastMode!==mode||lastFigure!==figure)
 if(scroll)mobileFocus()
}
function photo(){
 let obj
 if(mode==='work'){
   const w=data.workshop[workIndex]
   obj={...w,scene:15,index:workIndex}
   $('#stepIndex').value=workIndex;$('#stepNo').textContent=zpad(workIndex+1)+' / 14'
   $('#photoIndex').textContent='15　'+w.label
 }else {
   let all=mode==='plate'?current().gallery:current().in_place
   let i=all.findIndex(a=>a.style===style)
   if(i<0)i=0
   obj={...all[i],scene:mode==='plate'?14:16,index:i}
   $('#photoIndex').textContent=obj.label.split(' ')[0].toUpperCase()
 }
 activePhoto=obj
 $('#plateCaption').textContent='场景 '+obj.scene+'　/　第 '+obj.frame+' 帧'
 panX=panY=0;zoom=1
 image.alt=obj.label
 const t=go
 image.onload=()=>{if(t===go&&activePhoto===obj){box('#busy',false);transformPhoto()}}
 image.onerror=()=>{box('#busy',false);hint('无法显示这张图版')}
 image.src=picture(obj.code)
 transformPhoto()
 if(image.complete&&image.naturalWidth)box('#busy',false)
}
function transformPhoto(){
 const w=frag.clientWidth,h=frag.clientHeight,k=image.naturalWidth/Math.max(1,image.naturalHeight)
 let L=Math.max(0,(Math.min(w,h*k)*zoom-w)*.5),T=Math.max(0,(Math.min(h,w/(k||1))*zoom-h)*.5)
 panX=bound(panX,-L,L);panY=bound(panY,-T,T)
 image.style.transform=`translate(${panX}px,${panY}px) scale(${zoom})`
}
function stopPlay(){
 if(timer)clearInterval(timer);timer=0
 let b=$('[data-do="play"]');b.innerHTML=ic('play');b.setAttribute('aria-label','播放工序')
}
function step(n){
 workIndex=bound(n,0,data.workshop.length-1);photo()
}
function play(){
 if(timer){stopPlay();return}
 if(workIndex===data.workshop.length-1)step(0)
 let b=$('[data-do="play"]');b.innerHTML=ic('pause');b.setAttribute('aria-label','暂停工序')
 timer=setInterval(()=>{if(workIndex===data.workshop.length-1){stopPlay();return}step(workIndex+1)},1600)
}
function srgb(){
 $$('#finishes button').forEach(b=>lit(b,+b.dataset.mat===finish))
 $('#sheetLabel').textContent=surfaces[finish]
 $('.effect em').className='swatch '+['','stone','gold','ink'][finish]
 $('#sun').value=light;$('#sunValue').value=String(light).replace('-','−')+'°'
 $('#power').value=Math.round(100*power);$('#powerValue').value=Math.round(100*power)+'%'
}
function closePalette(){
 box('#palette',false)
 $('[data-do="palette"]').setAttribute('aria-expanded','false')
}


function modal(title,html){
 prevFocus=document.activeElement
 closePalette();spin(false);stopPlay()
 $('#head').textContent=title;$('#details').innerHTML=html
 document.body.style.overflow='hidden';$('.shell').inert=true
 box('#shade',true);$('#details').scrollTop=0;$('#dialog').focus()
}
function closeModal(){
 if($('#shade').hidden)return false
 box('#shade',false);$('.shell').inert=false;document.body.style.overflow=document.body.classList.contains('zoomed')?'hidden':''
 $('#details').textContent=''
 if(prevFocus?.isConnected)prevFocus.focus({preventScroll:true})
 return true
}
function openHistory(){
 const paragraphs=data.history.map(([t,p,sites],i)=>`<div class="chapter"><h3><em>${zpad(i+1)}</em>${t}</h3><p>${p} ${sites.map(j=>`<button class="cite" title="${data.refs[j-1][0]}" data-ref="${j}">[${j}]</button>`).join('')}</p></div>`).join('')
 const books=data.refs.map(([t,n,p,url],i)=>`<a id="ref${i+1}" target="_blank" rel="noopener noreferrer" href="${url}"><em>${zpad(i+1)}</em><span><h4>${t}</h4>${n}<small>${p}</small></span>${ic('new')}</a>`).join('')
 modal('柱像的年代与颜色',paragraphs+'<div class="biblio"><h3>文献与图录</h3>'+books+'</div><p class="note">文献在联网时可打开。每件雕塑的教堂图录链接在读像页底部。</p>')
}
function catalogue(){
 modal('十四尊柱像',`<div class="cat">${data.items.map((d,i)=>`<button data-j="${i}" class="${i===figure?'on':''}"><img alt="" src="${picture(d.thumb)}"><span><em>${zpad(i)}</em>${shortName(i)}</span><b>${d.music}</b></button>`).join('')}</div><p class="note">按 Blender 原始柱位编号排列。从南列西端的 F00 出发，经东端环列，来到北列西端的 F13。</p>`)
}
function help(){
 let list=[
 ['转动与取景','拖动模型可旋转，滚轮或双指可缩放。按住 Shift 拖动或双指平移。主像取景只显示人物和托座。点整组可看完整高度，也可以直接转到面容、持物或乐师。点右下角的旋转图标让雕塑缓慢转动。'],
 ['看见衣褶','打开左上角的彩绘菜单，用素石观察凹凸，切到局部贴金看镶边。改变光向，看看微小金箔与石头怎样改变明暗。左下标尺表示数字模型在屏幕投影中的比例。'],
 ['拆看与复位','点雕像选中一个部件，右侧会显示触点材质。拆看页可拉开各组，点击圆心图标只看一件，眼睛图标控制显隐。点击复原全部可回到完整柱像。'],
 ['陈列图版与堂内原位','照片式图版都是 Blender 渲染。滚动缩放或连点两次放大，放大后可拖动移位。通过工程索引跳转至对应帧的图版。在场景 15 的演示中可以逐步拼合彼得柱像。'],
 ['快捷键','左右方向键切换人物，1 至 8 选择取景，空格控制旋转或工序播放，R 恢复取景，F 放大观察区，Esc 退出放大、菜单或选中状态。'],
 ['图版与模型',data.web?'线上的模型和图版按需载入。下载完整离线版后，全部模型和 112 张渲染图都能离线查看。资料页和教堂图录是外部链接。':'本页已内嵌三角网格、纹样和 112 张渲染图，阅读不需要联网。浏览器不支持 WebGL 2 时可以直接看图版。资料页和教堂图录是外部链接。']
 ]
 modal('观察方法',list.map(([n,p])=>`<div class="chapter"><h3>${n}</h3><p>${p}</p></div>`).join(''))
}
function moveBy(dx,dy){
 if(isOrb()){
   const q=rotation(camera.az,camera.el),u=camera.height/Math.max(1,frag.clientHeight)
   camera.at=camera.at.map((n,i)=>bound(n+(-dx*q[i*3]+dy*q[i*3+1])*u,i===2?2:-5,i===2?13:5))
   animate()
 }else{
   panX+=dx;panY+=dy;transformPhoto()
 }
}
function magnify(k,x=0,y=0){
 spin(false);stopPlay();tween=null
 if(isOrb()){
   const prior=camera.height
   camera.height=bound(prior/k,.094,24)
   moveBy(x*(1-prior/camera.height),y*(1-prior/camera.height))
 }else{
   let next=bound(zoom*k,1,8.5),ratio=next/zoom
   panX=(panX-x)*ratio+x;panY=(panY-y)*ratio+y;zoom=next;transformPhoto()
 }
}
function reset(){
 if(isOrb()){preset(style);return}
 zoom=1;panX=panY=0;transformPhoto()
}
function expand(zoomed=!document.body.classList.contains('zoomed')){
 document.body.classList.toggle('zoomed',zoomed)
 let b=$('[data-do="expand"]')
 b.title=zoomed?'退出放大':'放大观察区'
 b.setAttribute('aria-label',b.title)
 b.innerHTML=ic(zoomed?'exit':'expand')
 document.documentElement.style.overflow=zoomed?'hidden':''
 document.body.style.overflow=zoomed?'hidden':''
 if(tab==='pieces')panelSelection()
 frag.focus({preventScroll:true})
 demand()
}
async function download(){
 spin(false);stopPlay();tween=null;closePalette()
 let name='高唱诗班_F'+zpad(figure)+'_'+current().zh
 const a=document.createElement('a')
 try{
   if(!isOrb()){a.download=name+'_'+activePhoto.code+'.webp';a.href=image.src}
   else{
     const ratio=Math.min(3200/Math.max(frag.clientWidth,frag.clientHeight),4.)
     renderer.draw(toScene(),frag.clientWidth*ratio,frag.clientHeight*ratio)
     let blob=await new Promise(res=>canvas.toBlob(res,'image/png'))
     paint()
     if(!blob)throw Error('No blob')
     a.href=URL.createObjectURL(blob);a.download=name+'_'+(styles[style]||'细部')+'.png'
     setTimeout(()=>URL.revokeObjectURL(a.href),20000)
   }
   document.body.appendChild(a);a.click();a.remove()
 }catch(e){hint('无法导出，请允许本页下载图像。');paint()}
}
function neighbour(n){
 if(mode==='work'){stopPlay();step((workIndex+n+14)%14);return}
 turn(figure+n,mode,style)
}
const acts={
 home(){if(document.body.classList.contains('zoomed'))expand(false);finish=0;power=1;light=-43;tab='essay';turn(5,'orbit','body',true)},
 sources:openHistory,help,catalogue,close:closeModal,
 prev(){neighbour(-1)},next(){neighbour(1)},save:download,
 palette(){let a=$('#palette').hidden;box('#palette',a);$('[data-do="palette"]').setAttribute('aria-expanded',a)},
 lightReset(){light=-43;power=1;srgb();demand()},
 expand(){expand()},reset,
 rotate(){tween=null;spin(!auto)},
 move(){panning=!panning;frag.classList.toggle('moving',panning);lit($('[data-do="move"]'),panning)},
 zoomout(){magnify(1/1.36)},zoomin(){magnify(1.36)},play,
 parts(){
   if(document.body.classList.contains('zoomed'))expand(false)
   if(tab==='pieces'&&style==='apart'){acts.unfoldReset();tabSelect('essay');lit($('[data-do="parts"]'),false);return}
   if(!isOrb())return
   tabSelect('pieces')
   spin(false);wipeOptions()
   lit($('[data-do="parts"]'),true)
   style='apart';assignStyles();seek(cameraPreset('apart'),true,1)
   mobileFocus()
 },
 clearSel(){cancelSelection()},
 unfoldReset(){spin(false);wipeOptions();preset('body');mobileFocus()},
 work(){workIndex=0;turn(5,'work','body',true)}
}
document.addEventListener('click',async e=>{
 const b=e.target.closest('button')
 if(!e.target.closest('.modeTrigger'))closePalette()
 if(!b){if(e.target===$('#shade'))closeModal();return}
 const a=b.dataset
 if(a.do!==undefined){acts[a.do]?.();return}
 if(a.j!==undefined){closeModal();turn(+a.j,mode==='work'?'plate':mode,style,true);return}
 if(a.mode){turn(figure,a.mode,mode==='work'?'body':style,true);return}
 if(a.preset){preset(a.preset);return}
 if(a.detail){if(mode==='work')return;mobileFocus();preset(a.detail);return}
 if(a.tab){
   if(a.tab==='pieces'&&!isOrb()){
     if(!allowGL()){hint('此功能需要支持 WebGL 2 的浏览器');return}
     await turn(figure,'orbit',mode==='work'?'body':style)
   }
   if(a.tab!=='pieces'&&isOrb()&&(mask!==maskAll||selected!==-1||split>0||style==='apart')){
      wipeOptions();preset('body')
   }
   tabSelect(a.tab)
   lit($('[data-do="parts"]'),a.tab==='pieces')
   return
 }
 if(a.jump){
   let [k,i]=a.jump.split(':'),d=current()
   let record=(k==='site'?d.in_place:d.gallery)[i]
   turn(figure,k,record.style,true);return
 }
 if(a.part!==undefined){switchPart(+a.part);return}
 if(a.toggle!==undefined){togglePart(+a.toggle);return}
 if(a.solo!==undefined){seeSolo(+a.solo);return}
 if(a.focus!==undefined){seek(selectedCamera(+a.focus));mobileFocus();return}
 if(a.mat!==undefined){finish=+a.mat;srgb();demand();return}
 if(a.ref){$('#ref'+a.ref).scrollIntoView({block:'center'});$('#ref'+a.ref).focus({preventScroll:true})}
})
$('#sun').oninput=e=>{light=+e.target.value;srgb();animate()}
$('#power').oninput=e=>{power=+e.target.value/100;srgb();animate()}
$('#stepIndex').oninput=e=>{stopPlay();step(+e.target.value)}
const pointers=new Map()
let tapped=0,isDrag=false,wasMoving=false,lastHit=0
function allowed(e){return !e.target.closest('button, input, .popover, .tools, #loadfail')&&$('#busy').hidden&&$('#loadfail').hidden}
function xy(e){const r=frag.getBoundingClientRect();return [e.clientX-r.x,e.clientY-r.y]}
function pair(){
 const [p,q]=Array.from(pointers.values())
 return [(p.x+q.x)/2,(p.y+q.y)/2,Math.max(1,Math.hypot(q.x-p.x,q.y-p.y))]
}
frag.addEventListener('pointerdown',e=>{
 if(!allowed(e)||pointers.size>1)return
 closePalette();spin(false);stopPlay();tween=null;box('#hoverTag',false)
 const [x,y]=xy(e)
 if(pointers.size===0){tapped=e.timeStamp;isDrag=false;wasMoving=panning||e.shiftKey||e.button>0}
 else isDrag=true
 pointers.set(e.pointerId,{x,y,a:x,b:y})
 frag.setPointerCapture(e.pointerId)
 frag.classList.add('dragging')
})
frag.addEventListener('pointermove',e=>{
 let [x,y]=xy(e)
 if(!pointers.has(e.pointerId)){
   if(allowed(e)&&e.pointerType==='mouse'&&renderer?.ready&&isOrb()&&!auto&&!tween&&tab==='pieces'&&e.timeStamp-lastHit>68){
     lastHit=e.timeStamp
     const hit=renderer.pick(x/frag.clientWidth,y/frag.clientHeight),tag=$('#hoverTag')
     tag.hidden=!hit
     if(hit){
       tag.innerHTML='<b>'+hit.name+'</b>　'+hit.colour
       tag.style.left=bound(x+14,8,frag.clientWidth-tag.offsetWidth-6)+'px'
       tag.style.top=bound(y+14,5,frag.clientHeight-38)+'px'
     }
   }else if(!allowed(e)||!isOrb()||tab!=='pieces')box('#hoverTag',false)
   return
 }
 const p=pointers.get(e.pointerId)
 if(!isDrag&&Math.hypot(x-p.a,y-p.b)>3.2)isDrag=true
 if(!isDrag)return
 const dx=x-p.x,dy=y-p.y
 if(pointers.size===2){
    let [a,b,c]=pair();p.x=x;p.y=y
    let [d,h,l]=pair()
    magnify(l/c,a-frag.clientWidth/2,b-frag.clientHeight/2)
    moveBy(d-a,h-b)
 }else{
    p.x=x;p.y=y
    if(!isOrb()||wasMoving||e.shiftKey)moveBy(dx,dy)
    else{
      camera.az-=dx*.34;camera.el=bound(camera.el+dy*.28,-87,87)
      animate()
    }
 }
})
let lasttap={t:-800,x:0,y:0}
function lift(e){
 if(!pointers.has(e.pointerId))return
 pointers.delete(e.pointerId)
 if(pointers.size===0){
   frag.classList.remove('dragging')
   if(e.type==='pointerup'&&!isDrag&&e.timeStamp-tapped<580){
     let [x,y]=xy(e)
     if(isOrb()&&renderer?.ready){
       const hit=renderer.pick(x/frag.clientWidth,y/frag.clientHeight)
       if(hit){switchPart(hit.part,hit.colour,true);lit($('[data-do="parts"]'),true)}
       else if(selected!==-1)cancelSelection()
     }else if(e.timeStamp-lasttap.t<350&&Math.hypot(x-lasttap.x,y-lasttap.y)<18){
       if(zoom>1.05)reset();else magnify(2.53,x-frag.clientWidth*.5,y-frag.clientHeight*.5)
       lasttap.t=-800
     }else lasttap={t:e.timeStamp,x,y}
   }
   drawing=false;demand()
 }
}
for(const ev of ['pointerup','pointercancel','lostpointercapture'])frag.addEventListener(ev,lift)
frag.addEventListener('pointerleave',()=>box('#hoverTag',false))
frag.addEventListener('contextmenu',e=>e.preventDefault())
frag.addEventListener('wheel',e=>{
 if(!allowed(e))return
 e.preventDefault()
 const [x,y]=xy(e)
 magnify(Math.exp(-bound(e.deltaY*(e.deltaMode?17:1)*(e.ctrlKey?.008:.0018),-.45,.45)),x-frag.clientWidth*.5,y-frag.clientHeight*.5)
},{passive:false})
rail.addEventListener('wheel',e=>{
 if(rail.scrollWidth<=rail.clientWidth||Math.abs(e.deltaX)>Math.abs(e.deltaY))return
 e.preventDefault();rail.scrollLeft+=e.deltaY
},{passive:false})
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey)return
 const k=e.key.toLowerCase()
 if(k==='escape'){
    if(closeModal())return
    if(!$('#palette').hidden){closePalette();return}
    if(document.body.classList.contains('zoomed')){expand(false);return}
    if(selected!==-1){cancelSelection();return}
    if(mode==='work'){turn(5,viewMode,'body');return}
    spin(false)
    return
 }
 if(!$('#shade').hidden){
    if(k==='tab'){
       let a=$$('#dialog button,#dialog a')
       if(e.shiftKey&&[a[0],$('#dialog')].includes(document.activeElement)){e.preventDefault();a.at(-1)?.focus()}
       else if(!e.shiftKey&&document.activeElement===a.at(-1)){e.preventDefault();a[0]?.focus()}
    }
    return
 }
 if(e.target.tagName==='INPUT')return
 if(k==='arrowleft')neighbour(-1)
 else if(k==='arrowright')neighbour(1)
 else if(k===' '&&e.target.tagName!=='BUTTON'){if(isOrb())acts.rotate();else if(mode==='work')play()}
 else if(k==='r')reset()
 else if(k==='+'||k==='=')magnify(1.36)
 else if(k==='-')magnify(1/1.36)
 else if(k==='f')expand()
 else if(k==='?')help()
 else if(+k>=1&&+k<=8&&possible()[+k-1]&&mode!=='work')preset(possible()[+k-1])
 else return
 e.preventDefault()
})
document.addEventListener('visibilitychange',()=>{if(document.hidden){spin(false);stopPlay()}else demand()})
let resizeT
new ResizeObserver(()=>{clearTimeout(resizeT);resizeT=setTimeout(()=>{
  if(isOrb())demand();else transformPhoto()
  markstrip()
},58)}).observe(frag)
canvas.addEventListener('webglcontextlost',e=>{
 e.preventDefault();spin(false);renderer=null;promiseMask=null;unavailable=true
 if(isOrb()){turn(figure,'plate',style);hint('三维缓存已释放，当前显示陈列图版。')}
})
canvas.addEventListener('webglcontextrestored',()=>{unavailable=false})
icons();strip();turn(figure,'orbit',style)

