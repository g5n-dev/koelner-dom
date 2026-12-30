const state={
 mode:'tour',idx:0,frame:1,fine:false,cam:'',format:'three',detail:false,stepMode:0,phase:0,agepick:-1,split:239,group:-1,paper:2,night:false,zen:false,theme:0,
 hideBase:false,hidden:new Set(),isolate:null,selected:0,axis:'',cut:0,flip:false,floating:'',playing:false,channel:'cases',sub:0,mark:0,
 query:'',domain:'all',playingSplit:false,lock:false,shade:0};
let viewer=null,failed=false,hintTimer=0,playTimer=0,tourScroll=0;
let currentIds=nowModels,focusState=null;
const stillPan={x:0,y:0,k:1},dialogPan={x:0,y:0,k:1};
const memo=new Map();
const labelCam=k=>k[0]==='H'?'H0':k[0]==='Q'?'B0':k;
function curCam(){
 if(state.cam)return state.cam;
 const key=pages[state.mode].keys[state.idx];
 if(state.mode==='history'&&state.detail&&D.cams['J'+D.years[state.idx].y])return 'J'+D.years[state.idx].y;
 return key;
}
function imgKey(){
 const m=state.mode,c=curCam();
 if(m==='steps')return state.stepMode===1?'m'+pad(state.idx+1):'q'+pad(state.idx+1);
 if(m==='history'){
    if(c[0]==='K'&&D.sizes[c.toLowerCase()+'_'+D.years[state.idx].y])return c.toLowerCase()+'_'+D.years[state.idx].y;
    return state.detail&&D.years[state.idx].detail?'j'+D.years[state.idx].y:'h'+D.years[state.idx].y;
 }
 if(m==='split'&&state.split<214){
    let f=[1,43,93,139,183].reduce((a,b)=>Math.abs(a-state.split)<Math.abs(b-state.split)?a:b);
    return 'X2_'+f;
 }
 if(m==='dates'&&state.phase)return (c==='P4'?'P4':'P1')+'_97';
 return D.cams[c].image;
}
function imageFor(k){
 let name='pic'+k;
 if(D.web)return 'assets/'+(D.pictures.includes(name)?name:'picA1')+'.webp';
 if(!document.getElementById(name))name='picA1';
 if(!memo.has(name))memo.set(name,URL.createObjectURL(blob64(name,'image/webp')));
 return memo.get(name);
}
const srcPic=(k,alt='',opts='')=>`<img draggable="false" data-src="${k}" alt="${esc(alt)}" ${opts}>`;
let observing;
function refreshPic(r=document){
 if(!observing&&'IntersectionObserver' in window)observing=new IntersectionObserver(entries=>{
   for(let entry of entries)if(entry.isIntersecting){
     let im=entry.target;
     if(im.dataset.src)im.src=imageFor(im.dataset.src);
     observing.unobserve(im);
   }
 },{rootMargin:'250px'});
 for(const im of selectAll('img[data-src]',r)){
   if(observing)observing.observe(im);else im.src=imageFor(im.dataset.src);
 }
}
function banner(msg,delay=3100){
 clearTimeout(hintTimer);
 el('topalert').textContent=msg;el('topalert').hidden=false;
 hintTimer=setTimeout(()=>{el('topalert').hidden=true},delay);
}
function updateIndicator(a){
 if(!viewer)return;
 if(a==='lost'){noViewer('显卡连接中断，已切换为渲染图。重新载入本页可恢复三维。');return}
 let w=el('warm');
 if(a==='progress'){
   let p=viewer.progress;
   if(p)el('loading').querySelector('progress').value=p.k;
   w.hidden=!viewer.live||state.format!=='three';
   w.textContent=p?('细化模型　'+Math.round(100*p.k/D.mesh.length)+'%'):'细化模型…';
 }
 if(a==='quality'||a==='decoded')w.hidden=true;
 if(a==='ready'){el('loading').hidden=true;syncViewer(true)}
 if(a!=='draw'||state.format!=='three')return;
 const {right,up,span,dim}=viewer.C;
 const angle=Math.atan2(right[1],up[1])*180/Math.PI;
 el('north').setAttribute('transform','rotate('+angle+' 32 37)');
 let N=el('compass').querySelector('span');
 const theta=angle*Math.PI/180;
 N.style.left=(50+46*Math.sin(theta))+'%';N.style.top=(52.86-42*Math.cos(theta))+'%';
 N.style.transform='translate(-50%,-50%)';
 el('compass').hidden=state.mode==='paper'||Math.hypot(right[1],up[1])<.12;
 const cf=el('canvas').clientWidth/viewer.C.w*dim/span;
 const set=[.001,.002,.005,.01,.02,.05,.1,.2,.5,1,2,5,10,20,50,100,200];
 const x=set.findLast(n=>n*cf<=97)||.001;
 el('scale').querySelector('b').style.width=Math.floor(x*cf)+'px';
 el('scale').querySelector('span').textContent=(viewer.cam.ortho?'':'≈ ')+ruler(x);
 el('scale').title=viewer.cam.ortho?'正投影比例':'旋转中心所在平面上的近似比例';
 let level=({d:'轻量',q:'标准',f:'精细'})[viewer.shown[2]]||'';
 const cut=state.axis?' · '+state.axis+' '+state.cut.toFixed(1)+' m':'';
 let extra=state.isolate?' · 单独显示':state.hidden.size?' · 隐藏 '+state.hidden.size:'';
 const count=viewer.objects.length;
 el('status').textContent=level+'　·　'+fmt(count)+' 件'+cut+extra;
}
function reformat(){
 const live=state.format==='three',m=state.mode;
 el('picture').classList.toggle('night',live&&state.night);
 el('canvas').style.visibility=live?'visible':'hidden';
 el('normal').hidden=live;el('scale').hidden=!live;el('compass').hidden=!live||m==='paper';
 el('status').classList.toggle('dark',!live);
 const tabs=el('format').children;
 tabs[0].innerHTML=icon('cube')+'三维';tabs[1].innerHTML=icon('still')+'渲染图';tabs[0].disabled=failed;
 tabs[0].className=live?'on':'';tabs[1].className=live?'':'on';
 const near=el('near');near.hidden=m!=='history'||!D.years[state.idx].detail||state.fine;
 near.innerHTML=icon(state.detail?'cube':'lens')+(state.detail?'总览':'局部');
 near.className=state.detail?'active':'';
 el('zen').innerHTML=icon(state.zen?'shrink':'expand');el('zen').title=state.zen?'退出专注模式  Esc':'专注模式  F';
 el('warm').hidden=true;
 const controls=live?[
  ['in','plus','放大'],['out','minus','缩小'],['reset','reset','回到原机位  R'],['focusall','fit','让所有可见构件入镜'],['projection','projection','正交与透视切换'],['cut','clip','自定剖切'],['opts','options','显示选项']
 ]:[['in','plus','放大'],['out','minus','缩小'],['reset','reset','复位'],['photo','expand','全屏查看图像']];
 el('quick').innerHTML=controls.map(([a,i,h])=>action(a,icon(i),'',state.floating===a||a==='cut'&&state.axis?'on':'',h)).join('');
 if(!live){
    el('loading').hidden=true;
    const k=imgKey();el('still').src=imageFor(k);el('still').alt=caption(curCam());
    resetPhoto();
    el('status').textContent=`CYCLES　·　${k[0]==='Z'?'R'+k.slice(1):k.toUpperCase()}　·　固定机位${m==='split'&&state.split<214?' · 最近静帧':''}`;
 }
}
function filterIds(){
 const k=curCam(),m=state.mode;
 let mark=null,isolate=state.isolate;
 let ids=nowModels;
 if(m==='history')ids=D.sids[1].filter(id=>D.objects[id].f.some(([a,b])=>a<=state.frame&&b>=state.frame));
 else if(m==='steps'){
   ids=nowModels.filter(id=>state.fine?D.objects[id].at<=state.frame:D.objects[id].p<=state.idx+1);
   const set=new Set(ids.filter(id=>D.objects[id].p===state.idx+1));
   if(state.stepMode===1)mark=set;
   if(state.stepMode===2&&!isolate&&!state.fine)isolate=set;
 }
 else if(m==='sections')ids=k[0]==='T'?D.sids[12].filter(id=>D.objects[id].plate.includes(k)):D.sids[k[0]==='C'?3:4];
 else if(m==='roofs')ids=D.sids[13].filter(id=>D.objects[id].plate.includes(k));
 else if(m==='dates'||m==='split'){
    ids=analysisModels;
    if(!isolate&&m==='dates'&&state.agepick!==-1)isolate=new Set(ageSets[state.phase][state.agepick]);
    if(!isolate&&m==='split'&&state.group!==-1)isolate=new Set(expSets[state.group]);
 }
 else if(m==='paper')ids=D.sids[6].filter(id=>state.paper===2||D.objects[id].first);
 return {ids,mark,isolate};
}
function plane(){
 const a=state.axis;
 if(!a)return [0,0,0,1];
 const s=state.flip?-1:1;
 return ['X','Y','Z'].map(k=>k===a?s:0).concat(-s*state.cut);
}
function syncViewer(cam=false){
 const m=state.mode,k=curCam(),{ids,mark,isolate}=filterIds();currentIds=ids;
 if(!viewer||state.format!=='three')return;
 const material={name:m==='split'?'explode':m,selected:state.selected,hidden:state.hidden,isolation:isolate,
   stage:state.hideBase&&!(m==='steps'&&state.idx===0)?1:0,age:m==='dates'?state.phase+1:0,
   theme:state.theme,night:state.night,section:plane(),explode:state.split,mark:state.selected?null:mark,fade:false};
 viewer.set(ids,material,cam?k:null);
 if(cam&&m==='split'&&state.split<72)alignSplit();
 if(cam&&state.fine&&!state.cam&&!state.lock)applyTrack();
 if(cam&&isolate?.size)viewer.fit(viewer.bounds);
  
}
function alignSplit(){
 const k=curCam();
 if(!viewer||state.mode!=='split'||!D.cams[k+'_1'])return;
 const a=cameraFor(k+'_1'),b=cameraFor(k);
 const t=V.min((state.split-1)/71,0,1),e=t*t*(3-2*t);
 viewer.cam.target=V.mix(a.target,b.target,e);viewer.cam.span=a.span*(1-e)+b.span*e;
}
function resetPhoto(p=stillPan){
 Object.assign(p,{x:0,y:0,k:1});updateImagePos(p)
}
function updateImagePos(p){
 const obj=p===stillPan?el('still'):el('hero');
 if(!obj)return;
 const box=obj.parentElement;
 let m=obj.naturalWidth?Math.min(box.clientWidth/obj.naturalWidth,box.clientHeight/obj.naturalHeight):1;
 const rx=Math.max(0,(obj.naturalWidth*m*p.k-box.clientWidth)/2),ry=Math.max(0,(obj.naturalHeight*m*p.k-box.clientHeight)/2);
 p.x=V.min(p.x,-rx,rx);p.y=V.min(p.y,-ry,ry);
 obj.style.transform=`translate(${p.x}px,${p.y}px) scale(${p.k})`;
 obj.classList.toggle('zoom',p.k>1);box.classList.toggle('zoom',p.k>1);
}
function scalePhoto(p,k,x=.5,y=.5){
 const obj=p===stillPan?el('still'):el('hero');
 if(!obj)return;
 const box=obj.parentElement;
 k=V.min(p.k*k,1,9)/p.k;
 p.x=k*p.x+(x-.5)*box.clientWidth*(1-k);p.y=k*p.y+(y-.5)*box.clientHeight*(1-k);p.k*=k;
 updateImagePos(p);
}
function clearFocus(){
 state.selected=0;state.hidden=new Set();state.isolate=null;
 el('parts').hidden=true;focusState=null;
}
function clearCuts(){state.axis='';state.flip=false;state.cut=0}
function refine(actionFn){
 const elem=el('article'),last=elem.scrollTop;
 actionFn();reformat();syncViewer(false);writePage(false);elem.scrollTop=last;
}
function showFormat(s){
 if(s===state.format)return;
 if(s==='three'&&failed)return;
 if(s==='two'){
    if(state.mode==='history'&&state.frame!==D.years[state.idx].frame){state.frame=D.years[state.idx].frame;state.cam=''}
    if(state.mode==='steps')state.frame=D.craft[state.idx].frame;
    state.fine=false;el('rail').dataset.mode='';
 }
 if(s==='two'&&state.mode==='steps'&&state.stepMode===2)state.stepMode=0;
 if(s==='two'&&state.mode==='paper')state.paper=2;
 if(s==='two'&&state.mode==='split'&&state.split<214)state.idx=1;
 clearFocus();stopPlay();floatClose();state.format=s;state.group=-1;state.agepick=-1;
 repaint(s==='three'&&viewer?.baseCam!==curCam(),false);
 if(s==='two'&&state.mode==='dates'&&state.phase&&![0,3].includes(state.idx))banner('最近一次分期的外景静帧采用 P1 机位');
}
function openPage(m,i=0,opts={}){
 if(!pages[m])return;
 if(!opts.auto)stopPlay();
 clearFocus();floatClose();
 const prev=state.mode,changing=prev!==m;
 if(changing||!opts.keep){clearCuts();state.agepick=-1;state.group=-1}
 if(changing){
   state.paper=2;state.fine=false;state.stepMode=0;state.phase=0;state.split=239;state.detail=false;state.lock=false;
 }
 if(state.format==='two'&&opts.live&&!failed)state.format='three';
 if(m==='history'&&state.format==='two'&&opts.cam&&!D.sizes[opts.cam.toLowerCase()+'_'+D.years[i].y])opts.cam='';
 state.groupPan=false;state.mode=m;
 state.idx=V.min(i,0,pages[m].keys.length-1);
 state.cam=opts.cam||'';
 if(m==='steps')state.frame=opts.frame||D.craft[state.idx].frame;
 if(m==='history'){
    state.frame=opts.frame||D.years[state.idx].frame;
    if(typeof opts.detail==='boolean')state.detail=opts.detail;
 }
 if(m==='split'&&opts.split)state.split=opts.split;
 if(state.fine)state.detail=false;
 if(m==='paper'&&i>0)state.paper=2;
 if(m==='split'&&state.format==='two'&&state.idx!==1)state.split=239;
 repaint(!(opts.keepCamera||state.lock&&m==='history'&&!changing&&!opts.cam),true);
 if(state.zen&&opts.read)zenToggle();
}
function goKey(k){
 for(const [m,a]of Object.entries(pages)){
    let i=a.keys.indexOf(k);
    if(i!==-1){openPage(m,i);return}
 }
 if(k[0]==='J')openPage('history',idYear(k.slice(1)),{detail:true});
}
function tick(delta,auto=false){
 const r=state.idx+delta,n=pages[state.mode].keys.length;
 if(auto&&r>=n){stopPlay();return}
 openPage(state.mode,(r+n)%n,{auto,keep:true});
}
function startPlay(){
 if(state.playing){stopPlay();return}
 if(state.mode==='split'){runSplit();return}
 if(state.fine){runTrack();return}
 if(state.idx===pages[state.mode].keys.length-1)openPage(state.mode,0,{auto:true});
 state.playing=true;syncPlay();
 playTimer=setInterval(()=>tick(1,true),state.mode==='history'?5300:state.mode==='steps'?3500:3950)
}
function syncPlay(){
 const p=document.querySelector('#rail [data-act=play]');
 if(!p)return;
 p.innerHTML=icon(state.playing?'pause':'play');p.title=state.playing?'暂停':'依次播放';p.setAttribute('aria-label',p.title);
}
function stopPlay(){
 const needs=state.playing&&(state.fine||state.mode==='split');
 state.playing=false;clearInterval(playTimer);cancelAnimationFrame(state.playingSplit);state.playingSplit=0;syncPlay();if(needs)writePage(false);
}
function runSplit(){
 if(state.format==='two'){
   if(failed){banner('构造分解动画需要三维模式');return}
   showFormat('three');
 }
 state.playing=true;syncPlay();
 const first=state.split>=239?1:state.split;
 const begin=performance.now();
 let old=0;
 const frame=now=>{
    let v=Math.min(239,Math.round(first+(now-begin)*.024));
    if(v!==old){
       state.split=v;
       if(viewer){alignSplit();viewer.update({explode:v},v<239)}
       updateRange();old=v;
    }
    if(v<239)state.playingSplit=requestAnimationFrame(frame);
    else {stopPlay();writePage(false)}
 };
 state.playingSplit=requestAnimationFrame(frame);
}
function splitSet(v,fast=false){
 state.split=V.min(Math.round(v),1,239);
 if(state.format==='three'&&viewer){
   if(!state.groupPan)alignSplit();
   viewer.update({explode:state.split},fast);
 }else reformat();
 updateRange();if(!fast)writePage(false);
}
function frameSet(f,snap=false,cam=''){
 if(failed){openPage('history',vYear(f));return}
 f=V.min(Math.round(f),1,4561);let i=vYear(f);
 openPage('history',i,{cam,frame:snap?D.years[i].frame:f,live:true,keep:true});
}
function repaint(cam=true,top=true){
 const k=state.mode;
 for(const n of selectAll('#primary button')){
    let v=n.dataset.v===k;n.setAttribute('aria-current',v);
    if(v)setView(n);
 }
 reformat();writePage(top);writeRail();syncViewer(cam);
}
function writePage(top=true){
 const p=pages[state.mode],idx=state.idx;
 const a=el('article'),old=a.scrollTop;
 const title=state.mode==='history'?'年表':state.mode==='steps'?'工序':state.mode==='split'?'机位':'目录';
 el('readhead').innerHTML=`<div class="unit">${p.title}<span>${pad(idx+1)} / ${pad(p.keys.length)}</span></div>${action('contents',icon('list')+title)}`;
 a.innerHTML=mainText();a.scrollTop=top?0:old;
 if(failed){
   for(let b of a.querySelectorAll('[data-act=agepick],[data-act=grouppick],[data-act=special],[data-act=stepItems],[data-act=focusstep][data-v="2"],[data-act=paper][data-v="1"]'))b.disabled=true;
 }
}
function setView(e){
 const p=e.parentElement;if(!p)return;
 if(p.scrollWidth>p.clientWidth){
  const b=e.getBoundingClientRect(),a=p.getBoundingClientRect();
  if(b.left<a.left+3||b.right>a.right-3)p.scrollLeft+=b.left-a.left-(a.width-b.width)/2;
 }
}
function controls(){
 return `<div class="transport">${action('prev',icon('left'),'','','上一项  ←')}${action('play',icon(state.playing?'pause':'play'),'','play',state.playing?'暂停':'依次播放')}${action('next',icon('right'),'','','下一项  →')}</div>`;
}
function rangeProps(){
 let a=state.mode;
 if(state.fine&&a==='history')return [4561,state.frame,'逐帧历史',[1,673,1441,2017,2785,3361,3841,4513],['313','1248','1525','1842','1880','1943','1971','2026']];
 if(state.fine&&a==='steps')return [1849,state.frame,'逐帧装配',[1,289,577,937,1225,1513,1801],['01','05','09','14','18','22','26']];
 if(a==='split')return [239,state.split,'分解进度',[1,43,93,139,183,239],['合拢','43','93','139','183','展开']];
 if(a==='steps')return [26,state.idx+1,'装配工序',[1,5,9,14,18,22,26],['01','05','09','14','18','22','26']];
 return [48,state.idx+1,'年代节点',[1,8,16,22,30,36,41,48],['313','1248','1525','1842','1880','1943','1971','2026']];
}
function rangeHtml(){
 let [m,v,title,idx,labels]=rangeProps();
 return `<div class="trackrange"><div class="row"><strong id="pointer"></strong><span id="subtitle"></span>${!failed&&state.mode!=='split'?action('fine',state.fine?'返回节点':'逐帧查看','','framebtn','切换为逐帧或按节点浏览'):''}</div><input id="range" aria-label="${title}" type="range" min="1" max="${m}" step="1" value="${v}"><div class="labels">${labels.map((k,i)=>action('label',k,idx[i]).replace('<button','<button style="--slot:'+((idx[i]-1)/(m-1)*100)+'%"')).join('')}</div></div>`;
}
function updateRange(){
 const e=el('range');if(!e)return;
 const v=rangeProps()[1];e.value=v;
 let title,sub;
 if(state.mode==='history'){title=D.years[state.idx].y;sub='第 '+state.frame+' 帧 · 年代间隔不等'}
 if(state.mode==='steps'){title='STEP  '+pad(state.idx+1);sub='场景 02 · 第 '+D.craft[state.idx].frame+' 帧'}
 if(state.fine){title='F  '+pad(state.frame,4);sub=state.mode==='history'?'临近 '+D.years[state.idx].y+' 年标记':'工序 '+pad(state.idx+1)}
 if(state.mode==='split'){title='F  '+pad(v,3);sub='场景 11 · 机位 '+curCam()}
 el('pointer').textContent=title;el('subtitle').textContent=sub;
 for(const b of selectAll('#rail .labels button'))b.className=(+b.dataset.v===v)?'on':'';
}
function writeRail(){
 const s=el('rail'),m=state.mode,k=curCam(),p=pages[m];
 if(s.dataset.mode===m){
    updateRange();syncPlay();
    for(let b of selectAll('#rail .tile')){
       let yes=+b.dataset.v===state.idx;b.classList.toggle('on',yes);if(yes)setView(b);
    }
    if(el('camLabel'))el('camLabel').textContent=k;
    return;
 }
 s.dataset.mode=m;
 const range=['history','steps','split'].includes(m);
 let c='';
 if(range)c=rangeHtml();
 else {
    const tiles=p.keys.map((key,i)=>action('index',srcPic(D.cams[key].image,caption(key))+'<span>'+key+'</span>',i,'tile'+(state.idx===i?' on':''),key+' · '+caption(key)));
    c=`<div class="strip">${tiles.join('')}</div><div id="camLabel" class="timecode">${k}</div>`;
 }
 s.innerHTML=`<div class="track">${controls()}${c}</div>`;
 updateRange();refreshPic(s);
 if(!range)setView(s.querySelector('.tile.on'));
 s.querySelector('.strip')?.addEventListener('wheel',e=>{if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){e.preventDefault();e.currentTarget.scrollLeft+=e.deltaY}},{passive:false});
}
function toggleTrack(){
 if(failed)return;
 stopPlay();
 if(!in3d())return;
 clearFocus();floatClose();
 state.fine=!state.fine;state.cam='';state.detail=false;
 state.lock=false;
 if(state.stepMode===2)state.stepMode=0;
 el('rail').dataset.mode='';
 if(!state.fine)state.frame=(state.mode==='history'?D.years:D.craft)[state.idx].frame;
 repaint(true);
 if(state.fine)banner('已开启原工程帧序。方向键可逐帧查看，空格播放。',2300);
}
function applyTrack(){
 if(!viewer||state.lock||state.cam)return;
 const m=state.mode;
 if(m!=='history'&&m!=='steps')return;
 const a=D.tracks[m==='history'?0:1][state.frame-1];
 const co=a.slice(0,3),dir=a.slice(3,6),up=a.slice(6,9),fov=36/a[9];
 const dist=Math.max(40,V.dot(V.add(co,[71,0,47],-1),dir));
 viewer.cam={name:curCam(),up,dir,target:V.add(co,dir,-dist),dist,ortho:false,
   span:dist*fov,shift:[0,0],aspect:m==='history'?4/3:1,fov};
 viewer.baseCam=curCam();
}
function trackSeek(f,fast=false){
 if(!viewer||!state.fine)return;
 const h=state.mode==='history',old=state.idx,was=state.cam,prev=state.frame;
 const oldStatus=currentIds;
 state.frame=f=V.min(Math.round(f),1,h?4561:1849);
 state.idx=h?vYear(f):V.min(Math.round((f-1)/72),0,25);
 state.cam='';
 if(state.selected||state.isolate)clearFocus();
 const edge=old!==state.idx||was;
 let {ids,mark,isolate}=filterIds();
 if(edge||!fast||ids.length!==oldStatus.length||ids.some((k,i)=>k!==oldStatus[i])||viewer.viewer.selected){
    syncViewer(false);
 }
 if(fast||edge||prev!==f)applyTrack();
 viewer.request(fast);
 if(edge){writePage();reformat()}
 else if(!fast)writePage(false);
 updateRange();
}
function runTrack(){
 if(!viewer)return;
 clearFocus();
 const h=state.mode==='history',end=h?4561:1849;
 const start=state.frame>=end?1:state.frame;
 state.playing=true;syncPlay();
 const b=performance.now();let last=0;
 function go(n){
   if(!state.playing)return;
   let t=Math.min(end,start+Math.floor((n-b)*.024));
   if(last!==t){trackSeek(t,t<end);last=t}
   if(last===end){stopPlay();return}
   state.playingSplit=requestAnimationFrame(go);
 }
 state.playingSplit=requestAnimationFrame(go);
}
function rangeGo(v,fast){
 if(state.fine){stopPlay();trackSeek(+v,fast);return}
 if(state.mode==='split'){splitSet(+v,fast);return}
 if(state.idx===+v-1&&(!state.cam||fast)){if(!fast&&state.mode==='history'&&state.frame!==D.years[state.idx].frame)openPage('history',state.idx);return}
 stopPlay();
 const f=state.mode==='history';
 if(!fast){openPage(state.mode,+v-1,{keep:true});return}
 state.idx=+v-1;state.cam='';clearFocus();
 if(f)state.frame=D.years[state.idx].frame;
 writePage();updateRange();reformat();syncViewer(!state.lock);
 if(viewer&&state.format==='three')viewer.request(true);
}
function floatClose(){state.floating='';el('floating').hidden=true;el('floating').innerHTML='';for(const b of selectAll('#quick .on'))if(b.dataset.act!=='cut'||!state.axis)b.classList.remove('on')}
function floatShow(mode){
 if(state.floating===mode){floatClose();reformat();return}
 state.floating=mode;reformat();drawFloat();
}
function drawFloat(){
 let t=el('floating'),m=state.floating;
 if(!m)return;
 t.hidden=false;
 let top=row('<strong>'+(m==='opts'?'显示选项':'自定剖切')+'</strong>'+action('floatclose',icon('x'),'','','关闭'));
 if(m==='opts'){
    const ctrl=(name,v)=>`<label>${name}</label><div style="margin-top:6px">${v}</div>`;
    t.innerHTML=top+ctrl('模型精度',boxToggle('quality',[['d','轻量'],['q','标准'],['f','精细']],viewer.level))+
      ctrl('表面',boxToggle('material',[[0,'原色'],[1,'白模'],[2,'青灰']],state.theme))+
      ctrl('背景',boxToggle('bg',[[0,'象牙白'],[1,'深青']],+state.night))+
      ctrl('场地与比例人物',boxToggle('base',[[0,'显示'],[1,'隐藏']],+state.hideBase))+
      (state.mode==='history'?ctrl('跨年查看',boxToggle('locked',[[0,'跟随机位'],[1,'固定视角']],+state.lock)):'')+
      '<p>静止后恢复指定精度。显存有限时请用标准或轻量。白模和青灰保留分期色与切面色。</p>'+
      action('save',icon('save')+' 保存当前视图','','wide outline');
 }else{
    const spans={X:[-30,172],Y:[-68,68],Z:[-5,158]},lim=spans[state.axis];
    t.innerHTML=top+'<div style="height:16px"></div>'+boxToggle('axis',[['','无'],['X','X'],['Y','Y'],['Z','Z']],state.axis)+
     (lim?`<label>${{X:'向东',Y:'向北',Z:'向上'}[state.axis]}　<span id="metric">${state.cut.toFixed(1)} m</span><input aria-label="剖切位置" id="cutline" min="${lim[0]}" max="${lim[1]}" step=".1" type="range" value="${state.cut}"></label>${boxToggle('flip',[[0,'保留正侧'],[1,'保留负侧']],+state.flip)}`:'')+
     '<p>X 向东，Y 向北，室内地坪 Z 为零。自定剖切只隐藏一侧，不填充截口。需要带赭色切口的视图，请打开「剖面」。</p>'+
     action('key','打开正式剖面','C1','wide outline');
 }
}
function zenToggle(){
 state.zen=!state.zen;
 document.body.classList.toggle('zen',state.zen);
 reformat();viewer?.request();
}


function matTitle(i){return D.mat[i].name.replace(/^[0-9]+[a-z]?\s+/,'')}
function selectPart(id,move=false,hit=null){
 if(!viewer||state.format!=='three')return;
 stopPlay();
 if(!id){
    state.selected=0;el('parts').hidden=true;
    if(state.isolate){state.isolate=null;viewer?.recenter()}
    focusState=null;syncViewer(false);return;
 }
 if(state.zen)zenToggle();
 const o=D.objects[id],src=o.src||id,rec=D.objects[src],b=obBox(o);
 state.selected=id;state.hidden.delete(id);
 if(!currentIds.includes(id)&&!state.isolate)return;
 viewer.update({selected:id,mark:null,hidden:state.hidden,isolation:state.isolate||filterIds().isolate});
 const t=el('parts');t.hidden=false;
 let n=[0,1,2].map(j=>ruler(Math.max(.0001,b[j+3]-b[j])));
 let track='<div class="tail"><span class="hint">查看同一构件</span>';
 if(rec.f){
    if(rec.p)track+=line('step',pad(rec.p),D.craft[rec.p-1].title,rec.p);
    for(let [a,z] of rec.f){
       let displayed=D.years.filter(r=>r.frame>=a&&r.frame<=z);
       let branch=displayed.length?displayed[0]:null;
       if(branch)track+=line('focusframe',branch.y,branch.marker+' · 进入此期',src+'|'+branch.frame);
       else track+=line('focusframe','F'+a,'从这一段的开启帧查看',src+'|'+a);
    }
 }else track+=line('key','F1','查看整张西立面图','F1');
 if(rec.e!=null)track+=line('focusgroup',pad(rec.e+1),D.enames[rec.e],rec.e);
 track+='</div>';
 const nr=rec.f?.map(([a,b])=>a+'–'+b).join(' / ');
 const dims=rec.f?[
    ['构件索引 / GLB','G'+pad(rec.gid,4)],['出现时段',rec.period],['场景 01 帧段',nr],['所属图层',o.g],
    ['原物体面数',fmt(rec.nf)],['原物体顶点',fmt(rec.nv)],
    ...(rec.at?[['装配出现',`场景 02 · 第 ${rec.at} 帧`]]:[]),
 ]:[['所属图层','06 · 图纸'],['原图部件',o.first?'第 1 帧起':'第 73 帧起']];
 const mats=D.mesh[o.i].materials;
 const bt=(a,b,c,d)=>action(a,icon(b)+c,d,'flexbtn');
 const tool=[bt('partFit','lens','靠近',id),bt('isolate','eye',state.isolate?'取消单独显示':'单独显示',id),bt('hideone','layers','隐藏',id)];
 if(state.hidden.size||state.isolate)tool.push(action('unhide','恢复全部','','flexbtn'));
 t.innerHTML=row(badge('OBJ '+pad(id,4),D.groups[+o.g.slice(0,2)]||'建筑细节')+action('partclose',icon('x'),'','closebtn','关闭构件详情'))+fat(o.n)+
 wrap(tool.join(''))+table(dims)+
 card('当前几何包围尺寸 · X / Y / Z',`<div class="monolist">${n.join('　')}</div>`+small('模型坐标系中的外接范围，包含整件物体的细部。'))+
 (hit?small(`点选处约为 (${hit.pt.map(x=>x.toFixed(2)).join(', ')}) m${state.mode==='split'?'，取当前展开位置。':'。'}`):'')+
 `<details><summary>网格与模型材质 · ${mats.length}</summary><div class="reftext"><div class="monolist">${D.mesh[o.i].name}</div>${mats.map(i=>`<div><span style="background:rgb(${D.mat[i].rgb.join(',')});display:inline-block;width:11px;height:11px"></span>　${matTitle(i)}</div>`).join('')}</div></details>`+
 track+small('时段按模型记载。终止年起退出，今日仍在场的物体保留至末帧。');
 t.scrollTop=0;
 if(move)partFit(id);
}
function partFit(id){
 if(!viewer)return;
 const record=viewer.objects.find(r=>r.id===id);
 if(!record)return;
 if(!focusState)focusState=structuredClone(viewer.cam);
 viewer.fit(record.b,true);
}
function centerOn(id,at=0){
 if(!viewer||failed){banner('需要可用的三维模式以定位构件');return}
 const o=D.objects[id];
 if(!o.f)return;
 if(at)openPage('history',vYear(at),{frame:at,live:true,detail:false});
 else if(o.p)openPage('tour',0,{live:true});
 else {
   const r=D.years.find(r=>o.f.some(([a,b])=>r.frame>=a&&r.frame<=b));
   let f=r?.frame||o.f[0][0];openPage('history',vYear(f),{frame:f,live:true,detail:false});
 }
 state.hideBase=false;state.isolate=new Set([id]);
 syncViewer(false);
 viewer.fit(viewer.bounds,false);selectPart(id);
 banner('已单独显示。取消后可观察它在建筑中的位置。');
}
function dismissPart(){
 const wasSingle=!!state.isolate;
 state.selected=0;el('parts').hidden=true;
 if(wasSingle)state.isolate=null;
 if(focusState&&!wasSingle)viewer.cam=focusState;
 focusState=null;
 syncViewer(wasSingle);
}
function restoreView(all=true){
 if(state.format==='two'){resetPhoto();return}
 clearFocus();clearCuts();floatClose();
 if(all){state.agepick=-1;state.group=-1;state.stepMode=0;state.hideBase=false}
 state.groupPan=false;
 repaint(true,false);
}
const searchEntries=[];
function addEntry(domain,label,title,tags,secondary,act,v){
 let full=(title+' '+tags+' '+secondary).toLocaleLowerCase();
 searchEntries.push({domain,label,title,full,secondary,act,v,lower:title.toLocaleLowerCase()});
}
function indexSearch(){
 for(let r of D.years)addEntry('time','年代',r.y+'　'+r.marker,r.when+' '+r.b+' '+r.a+' '+r.note,r.title,'year',r.y);
 for(let t of D.craft)addEntry('steps','工序',pad(t.n)+'　'+t.title,t.action+' '+t.check+' '+t.func.join(' '),t.why,'step',t.n);
 for(let [m,p]of Object.entries(pages)){
    if(!['history','steps'].includes(m))for(let k of p.keys){
       let v=D.notes[k]||{};
       addEntry('topics','机位',k+'　'+caption(k),(v.a||'')+(v.b||''),p.title+'　'+(v.r||''),'key',k);
    }
 }
 for(let c of D.cases)addEntry('topics','专题',c.title,c.lines.join(' '),c.rubric+'　'+c.meta,'topic',c.n-1);
 for(let [i,desc]of D.lessons.entries())addEntry('topics','方法',desc[0],desc[2].join(' ')+desc[3],desc[1],'method',i);
 for(let id of D.sids[1]){
    const o=D.objects[id],layer=D.groups[+o.g.slice(0,2)];
    addEntry('obj','构件',o.n,o.g+' '+(o.p?D.craft[o.p-1].title:'')+' '+D.mesh[o.i].name+' '+(o.e!=null?D.enames[o.e]:'')+' '+(o.g.startsWith('11')?'屋脊':'')+' OBJ'+pad(id,4)+' G'+pad(o.gid,4),'G'+pad(o.gid,4)+'　'+layer+'　'+o.period,'locate',id);
 }
}
function dialogFrame(title,body,opts=''){
 stopPlay();floatClose();state.dialog='';
 let modal=el('window');
 modal.className=opts;
 el('wd').innerHTML=`<div class="wtop"><h2 id="wtitle">${title}</h2>${action('modalclose',icon('x'),'','wclose','关闭  Esc')}</div>${body}`;
 if(!modal.open)modal.showModal();
 refreshPic(el('wd'));
}
function doneDialog(){state.back=null;el('window').close();el('wd').innerHTML='';state.dialog=''}
function openFind(q='',domain='all',objects=null){
 state.domain=domain;state.searchOnly=objects;state.query=q;state.maxshow=72;
 let picks=objects?small('检索范围为该工序的 '+objects.length+' 件可见物体，摄影背景未计入。'):wrap([['all','全部'],['time','年代'],['steps','工序'],['obj','构件'],['topics','专题与机位']].map(([d,t])=>action('domain',t,d,'flexbtn'+(domain===d?' on':''))).join(''));
 dialogFrame(objects?'本步构件':'检索建筑档案',`<div id="finder"><input id="query" type="search" placeholder="名称、年份、机位或函数名" aria-label="检索词" autocomplete="off" value="${esc(q)}">${picks}</div><div class="wbody" id="results"></div>`,'narrow');
 state.dialog='search';showSearch();el('query').focus();
}
function showSearch(){
 const entries=el('results');if(!entries)return;
 const term=state.query.trim().toLocaleLowerCase(),words=term.split(/\s+/);
 if(!term&&!state.searchOnly&&state.domain==='all'){
   entries.innerHTML=small('直接找一处细节')+wrap(['伯利恒之星','飞扶壁','交叉塔','铁鞋','高唱诗班','管风琴','木吊机','三王圣龛','1883','1943','圣彼得','石螺梯'].map(a=>action('keyword',a,a,'flexbtn')).join(''))+
    lineBreak+small('也可直接定位')+line('key','T4','剖开南塔钟室','T4')+line('step','14','从建模步骤看屋架',14)+line('topic','№ 17','读唱诗班换梁的故事',16)+line('comparison','K1','比较北横厅在战争前后的变化',0);
   return;
 }
 const sc=state.searchOnly;
 const sort=(k)=>!term?0:k.lower===term?0:k.lower.startsWith(term)?1:k.lower.includes(term)?2:words.every(w=>k.lower.includes(w))?3:4;
 const hits=searchEntries.filter(x=>(state.domain==='all'||x.domain===state.domain)&&(!sc||sc.includes(x.v))&&words.every(w=>x.full.includes(w))).sort((a,b)=>sort(a)-sort(b));
 let html=small('找到 '+fmt(hits.length)+' 条'+(hits.length?'':'。可尝试较短的词，如“高窗”或“天使”。'));
 html+=hits.slice(0,state.maxshow).map(x=>action(sc?'stepPart':x.act,`<span>${x.label}</span><span><strong>${esc(x.title)}</strong><small>${esc(x.secondary)}</small></span>${icon('right')}`,x.v)).join('');
 if(hits.length>state.maxshow)html+=action('more','再显示 '+Math.min(72,hits.length-state.maxshow)+' 条','','wide outline');
 entries.innerHTML=html;
 if(state.maxshow===72)entries.scrollTop=0;
 if(failed)for(let b of entries.querySelectorAll('[data-act=locate]'))b.disabled=true;
}
function directory(){
 const m=state.mode,p=pages[m];
 let body='';
 if(m==='history'){
   for(let [n,part] of D.parts.entries()){
      body+=`<h3>${part[0]}　${part[1]}</h3>${small(part[3])}<div class="matrix">${D.years.filter(r=>r.part===n).map(r=>action('index',srcPic('h'+r.y,r.marker)+`<b>${r.y}</b><span>${r.marker}</span><small>${r.when}　·　${r.frame} 帧</small>`,r.n-1,state.idx===r.n-1?'on':'')).join('')}</div><div style="height:15px"></div>`;
   }
 }else{
    body=`<div class="matrix">${p.keys.map((k,i)=>{
       let tx=caption(k),h=k,n=labels[k[0]]||p.title,img=D.cams[k].image;
       if(m==='steps'){const r=D.craft[i];tx=r.title;h='STEP '+pad(i+1);n='第 '+r.frame+' 帧 · '+r.nobj+' 件'}
       if(m==='split')img=k;
       return action('index',srcPic(img,tx)+`<b>${h}</b><span>${tx}</span><small>${n}</small>`,i,state.idx===i?'on':'');
    }).join('')}</div>`;
 }
 dialogFrame(p.title+' · '+p.keys.length+' 项',`<div class="wbody">${body}</div>`);
 state.dialog='directory';
 if(state.idx>4)el('wd').querySelector('.matrix button.on')?.scrollIntoView({block:'center'});
}
function help(){
 dialogFrame('阅读与操作',`<div class="wbody longread">
 ${badge('01','先读一处')}<h2>从教堂的一扇窗开始</h2>
 ${psg('在三维里单击一件构件，查看它所在的图层、出现时期和装配工序。打开「营建史」从 313 年到今天逐段浏览，或从「分步构建」学习当代模型怎样搭起。')}
 ${wrap([action('year','查看奠基',1248,'flexbtn'),action('step','进入装配',1,'flexbtn'),action('key','切开长堂','T1','flexbtn'),action('key','看十九角星','R18','flexbtn')].join(''))}
 ${lineBreak}
 ${[['转动 / 平移','左键拖动 / Shift + 拖动或右键拖动'],['缩放','滚轮、触控板或双指捏合'],['移动端','单指旋转，双指平移和缩放'],['查看构件','单击选择，双击靠近'],['自由剖切','画面右侧剖切按钮，选择 X、Y 或 Z'],['前一项 / 后一项','← / →'],['逐帧方式','← / → 调一帧，Shift + 方向键跳节点'],['依次播放或暂停','空格键'],['复位 / 专注模式','R / F'],['打开检索','⌘ K 或 Ctrl K'],['退出当前面板','Esc']].map(([k,d])=>`<div class="helpline"><b>${k}</b><span>${d}</span></div>`).join('')}
 ${lineBreak}${badge('02','关于模型')}<h2>史料与推演的边界</h2>${psg(tipAbout)}
 ${psg('三维视图从工程网格压缩导出，精细模式也会量化坐标。浏览器照明经过简化。渲染图出自 Blender Cycles 的固定机位，切换时不会保留自由视角、裁切和显隐。')}
 ${psg('营建史采用不等距时间线。工序是按现代模型的关系重新排列的步骤。当前坐标以米计，正东为 X 正向，正北为 Y 正向，室内地坪为 Z = 0。')}
 ${psg('若设备显存有限，可在显示选项中切换到「标准」或「轻量」。不支持 WebGL 2 时仍可阅读正文和打开渲染图。下载单文件版后可以离线查看，原始资料链接需要网络。')}
 ${line('volume','75','打开参考资料','citations')}
 <details><summary>字体与授权</summary><pre style="font:11px/1.6 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere">${esc(rawContent('licenses'))}</pre></details></div>`,'narrow');
 state.dialog='help';
}
function collectionSlide(key,j){
 let arr=key==='cases'?D.cases:D.lessons;
 j=V.min(j,0,arr.length-1);state.sub=j;
 let nav=arr.map((d,i)=>action('sub','<span>'+pad(i+1)+'</span>'+(key==='cases'?d.rubric:d[0]),i,i===j?'on':'')).join('');
 let text='',c=arr[j];
 if(key==='cases'){
    text=badge('№ '+pad(j+1),c.meta)+`<h2>${c.title}</h2>`;
    text+=psg(c.lines[0])+`<div class="photogrid cols${Math.min(c.photos.length,3)}">${c.photos.map(([k,n],i)=>action('articlepic',srcPic(k,n)+`<span>${n}</span>`,i)).join('')}</div>`+lineBreak;
    text+=c.lines.slice(1).map(psg).join('')+note('观察',c.tip);
    let link={5:4,8:5,12:0}[j+1];
    if(link!==undefined)text+=line('comparison',compareRows[link][0],'在同一机位拖动比较',link);
    if(c.year)text+=yrLink(c.year);
    if(c.n===11)text+=line('volume','12','打开钟组表','bells');
    if(c.n===2)text+=line('volume','19','总建筑师名录','people');
    if(c.n>=16)text+=line('key','R','在三维中查看细部',['R01','R04','R07'][c.n-16]);
    text+=references(c.refs);
 }else{
    let im=[['D1','m03'],['A4','B9'],['C2','T1'],['A5','E1'],['A1','night'],['P4','P4_97'],['X2','C1']][j];
    text=badge('№ '+pad(j+1),c[0])+`<h2>${c[1]}</h2>`+psg(c[2][0])+
    `<div class="photogrid cols2">${im.map((k,i)=>action('methodpic',srcPic(k,k)+'<span>'+k+'</span>',i)).join('')}</div>`+lineBreak+
    c[2].slice(1).map(psg).join('')+card('脚本定位',`<div class="monolist">${esc(c[3])}</div>`);
    if(j===6)text+=lineBreak+psg(esc(D.howto));
    text+=line('step','STEP','查看有关的工序',[1,7,16,22,11,26,1][j]);
 }
 if(j+1<arr.length)text+=line('sub','→','下一篇 · '+(key==='cases'?arr[j+1].title:arr[j+1][0]),j+1);
 return `<div class="books"><nav class="readnav">${nav}</nav><div class="readpage longread">${text}</div></div>`;
}
function library(name='cases',j=0,backScroll=0){
 state.channel=name;state.sub=j;
 let nav=`<div class="wnav">${Object.entries(vol).map(([id,t])=>action('volume',t,id,id===name?'on':'')).join('')}</div>`;
 const body=x=>`<div class="wbody">${x}</div>`;
 let main='';
 if(name==='cases'||name==='methods')main=collectionSlide(name,j);
 if(name==='photos'){
    let im=Object.entries(D.gallery).sort(([a],[b])=>+a-+b);
    main=body(small('34 幅建筑图像。点击放大，配套目录「建筑图像」中另有原尺寸 PNG。')+
       `<div style="height:13px"></div><div class="gallery">${im.map(([num,n],i)=>action('gallerypic',srcPic('r'+num,n)+`<em><span class="trigram">${num}</span>${n}</em><small>${D.sizes['r'+num]?.join(' × ')} px　·　原幅</small>`,i)).join('')}</div>`);
 }
 if(name==='citations'){
    main=body(`<h3>原始资料与延伸阅读</h3>${small('资料代号与 Blender 工程、图集和长篇图册相通。共 '+Object.keys(D.sources).length+' 条，点击链接时需要联网。')}<div class="reftext">${linkSet(Object.keys(D.sources))}</div>`);
 }
 if(name==='people')main=body(`<h3>工坊总建筑师</h3>${small('中世纪记录常只能推定最早及最晚在任年。空白期不据此推算。')}<div class="tablewrap"><table><tr><th>序号</th><th>姓名</th><th>在任的记载</th></tr>${D.masters.map(([x,n],j)=>`<tr><td>${pad(j+1)}</td><td>${n}</td><td>${x}</td></tr>`).join('')}</table></div>${references(['Ma','Ge'])}`);
 if(name==='bells')main=body(`<h3>南塔与交叉塔的十二口钟</h3>${small('年份为铸造时间。升塔、迁移和首次敲响可能相隔多年。重量和直径据主教座堂钟组表。')}<div class="tablewrap"><table><tr><th>安装处</th><th>名称</th><th>铸造</th><th>重量 / kg</th><th>直径 / mm</th><th>模型</th></tr>${D.bells.map(([n,y,w,d],j)=>{
   let id=nowModels.find(id=>D.objects[id].n.startsWith(n));
   return `<tr><td>${j<8?'南塔':'交叉塔'}</td><td>${n}</td><td>${y}</td><td>${fmt(w)}</td><td>${fmt(d)}</td><td>${id&&!failed?action('locate','定位',id):action('key','看图',j<8?'B5':'R14')}</td></tr>`;
 }).join('')}</table></div>${references(['Ks','K','Kl'])}`);
 if(name==='compare')main=body(compareBlock(j));
 dialogFrame('建筑史料室',nav+main);
 state.dialog='library';setView(el('wd').querySelector('.wnav .on'));
 let current=el('wd').querySelector('.readnav .on');current?.scrollIntoView({block:'nearest',inline:'center'});
 const b=el('wd').querySelector('.wbody,.readpage');if(b)b.scrollTop=backScroll;
 if(name==='compare')compareEvents();
}
function compareBlock(j){
 const [k,t,yrs,l,r,notes]=compareRows[j];
 const switches=wrap(compareRows.map(([id,h],i)=>action('comparison',id+'　'+h,i,'flexbtn'+(i===j?' on':''))).join(''));
 const sel=(sel,marker)=>`<select id="${sel}" aria-label="${sel==='from'?'左侧年份':'右侧年份'}">${yrs.map((y,i)=>`<option value="${y}" ${i===marker?'selected':''}>${y} 年</option>`).join('')}</select>`;
 return `<div id="compare">${switches}<div class="row">左 ${sel('from',l)}　右 ${sel('to',r)}${action('tog3d','看左侧年代','','flexbtn')}</div>
  <div class="before" style="--cut:50%" role="slider" tabindex="0" aria-label="对照分界线" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50"><img alt="左侧"><img alt="右侧"><i></i><b></b><b></b></div>
  ${small(notes+'　沿图像左右拖动，或选中分界线后按方向键。')}</div>`
}
function compareEvents(){
 const w=el('compare'),b=w.querySelector('.before'),pics=b.querySelectorAll('img'),labels=b.querySelectorAll('b'),k=compareRows[state.sub][0].toLowerCase();
 const draw=()=>{
   [el('from'),el('to')].forEach((e,i)=>{
      labels[i].textContent=e.value;pics[i].src=imageFor(k+'_'+e.value)
   });
 };
 draw();el('from').onchange=draw;el('to').onchange=draw;
 const pos=x=>{x=V.min(x,1,99);b.style.setProperty('--cut',x+'%');b.setAttribute('aria-valuenow',Math.round(x))};
 const drag=e=>{let r=b.getBoundingClientRect();pos((e.clientX-r.x)/r.width*100)};
 b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);drag(e)};
 b.onpointermove=e=>{if(b.hasPointerCapture(e.pointerId))drag(e)};
 b.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();pos(+b.getAttribute('aria-valuenow')+(e.key==='ArrowLeft'?-3:3))}};
}
function largeView(list,index,fromLibrary=false){
 let s=el('wd').querySelector('.wbody,.readpage')?.scrollTop||0;
 state.lightList=list;state.lightIndex=index;
 state.back=fromLibrary?[state.channel,state.sub,s]:null;
 dialogFrame('',`<div class="bigimage"><img id="hero" draggable="false" alt="">${list.length===1?'':action('picstep',icon('left'),-1,'left','前一幅')+action('picstep',icon('right'),1,'right','后一幅')}</div><div class="picbar row">${action('picout',icon('minus'),'','','缩小')}${action('picreset','复位')}${action('picin',icon('plus'),'','','放大')}<span id="pageno"></span></div>`,'full');
 state.dialog='image';imageEvents(el('hero').parentElement,dialogPan);displayLight();
}
function displayLight(){
 let n=state.lightList.length,i=state.lightIndex,[k,txt]=state.lightList[i];
 el('wtitle').textContent=txt;el('hero').alt=txt;el('hero').src=imageFor(k);
 el('pageno').textContent=pad(i+1)+' / '+pad(n);resetPhoto(dialogPan);
}
function modalClose(){
 if(state.dialog==='image'&&state.back){let b=state.back;state.back=null;library(...b);return}
 doneDialog();
}


function clickPart(hit){
 if(hit)selectPart(hit.id,false,hit);
 else if(!el('parts').hidden)dismissPart();
}
function dragSurface(canvas,multi,pointerDown,pointerMove,pointerTap){
 const bag=new Map();
 function data(){let a=[...bag.values()],c=a[0],dist=0;
 if(a.length>=2){c=V.mid([a[0].x,a[0].y,0,a[1].x,a[1].y,0]);dist=Math.hypot(a[1].x-a[0].x,a[1].y-a[0].y);c={x:c[0],y:c[1]}}
 return {c,dist}}
 function at(e){let r=canvas.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top,w:r.width,h:r.height}}
 let moved=false,start;
 canvas.addEventListener('pointerdown',e=>{
    if(e.target.closest('button'))return;
    canvas.setPointerCapture(e.pointerId);
    const p=at(e);bag.set(e.pointerId,p);
    if(bag.size===1){moved=false;start=p;pointerDown?.(p,e)}else moved=true;
 });
 canvas.addEventListener('pointermove',e=>{
    if(!bag.has(e.pointerId))return;
    let p=at(e),before=data();
    if(!moved&&Math.hypot(p.x-start.x,p.y-start.y)<3.6)return;
    moved=true;bag.set(e.pointerId,p);
    let after=data(),dx=after.c.x-before.c.x,dy=after.c.y-before.c.y;
    if(bag.size>1){multi(dx,dy,before.dist&&after.dist?before.dist/after.dist:1,after.c.x/p.w,after.c.y/p.h)}
    else pointerMove(dx,dy,e);
 });
 function up(e){
    if(!bag.has(e.pointerId))return;
    bag.delete(e.pointerId);
    if(!bag.size){let p=at(e);if(!moved&&e.type==='pointerup'&&e.button===0)pointerTap(p.x/p.w,p.y/p.h,e);canvas.classList.remove('panning')}
 }
 for(let k of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(k,up);
 canvas.oncontextmenu=e=>e.preventDefault();
}
function wheelZoom(target,fn){
 target.addEventListener('wheel',e=>{
   e.preventDefault();
   const r=target.getBoundingClientRect();
   const delta=V.min(e.deltaY*(e.deltaMode===1?15:1),-160,160);
   fn(Math.exp(delta*(e.ctrlKey?.011:.00165)),(e.clientX-r.x)/r.width,(e.clientY-r.y)/r.height);
 },{passive:false});
}
function imageEvents(box,s){
 let move=(dx,dy)=>{s.x+=dx;s.y+=dy;updateImagePos(s)};
 dragSurface(box,(dx,dy,k,x,y)=>{move(dx,dy);scalePhoto(s,1/k,x,y)},null,move,(x,y)=>{s.k<1.1?scalePhoto(s,2.4,x,y):resetPhoto(s)});
 wheelZoom(box,(k,x,y)=>scalePhoto(s,1/k,x,y));
}
function setupPointer(){
 let canvas=el('canvas');
 const pan=e=>e.shiftKey||e.button===1||e.button===2||!!(e.buttons&6);
 let tapped=0,last=0;
 dragSurface(canvas,(dx,dy,k,x,y)=>{viewer?.pan(dx,dy);viewer?.zoom(k,x,y);state.groupPan=true},(p,e)=>{
    stopPlay();floatClose();if(pan(e))canvas.classList.add('panning');
 },(dx,dy,e)=>{if(!viewer)return;state.groupPan=true;if(pan(e))viewer.pan(dx,dy);else viewer.orbit(dx,dy)},
 (x,y,e)=>{
   const hit=viewer?.pick(x,y);
   if(hit&&hit.id===last&&performance.now()-tapped<380){partFit(hit.id);tapped=0;return}
   tapped=performance.now();last=hit?.id||0;clickPart(hit);
 });
 wheelZoom(canvas,(k,x,y)=>{stopPlay();viewer?.zoom(k,x,y);state.groupPan=true});
 imageEvents(el('normal'),stillPan);
}
const internal=new Set(['more','keyword','domain','volume','modalclose','sub','comparison','picout','picin','picreset','picstep','gallerypic','articlepic','methodpic','tog3d']);
function in3d(){
 if(failed){banner('三维模式不可用，可以打开渲染图');return false}
 if(state.format==='two')showFormat('three');
 return true;
}
function execute(a,v,origin){
 let n=Number(v);
 const wasDialog=el('window').open;
 if(wasDialog&&!internal.has(a))doneDialog();
 switch(a){
 case 'home':if(state.zen)zenToggle();state.night=false;state.theme=0;state.hideBase=false;openPage('tour',0,{live:true});break;
 case 'mode':openPage(v,v==='history'?7:v==='split'?1:0);break;
 case 'index':openPage(state.mode,n);break;
 case 'key':goKey(v);break;
 case 'label':stopPlay();rangeGo(n,false);break;
 case 'prev':tick(-1);break;
 case 'next':tick(1);break;
 case 'play':startPlay();break;
 case 'year':openPage('history',idYear(n),{read:true,detail:false});break;
 case 'step':openPage('steps',n-1,{read:true});break;
 case 'fine':toggleTrack();break;
 case 'near':state.detail=!state.detail;state.cam='';clearFocus();state.frame=D.years[state.idx].frame;repaint(true,false);break;
 case 'paper':if(n===1&&!in3d())break;state.paper=n;clearFocus();if(n===1)state.idx=0;repaint(true,false);break;
 case 'special':{
    if(!in3d())break;
    const [f,c,h]=specialTimes[n];frameSet(f,false,c);banner(h+'　·　第 '+f+' 帧');
    if(n===2||n===3){
       const trusses=currentIds.filter(id=>D.objects[id].g==='10/高区屋架'&&/高唱诗班|后殿折扇/.test(D.objects[id].n));
       if(trusses.length){state.isolate=new Set(trusses);syncViewer(false);viewer.setCam(n===2?'R05':'R06');viewer.request();banner(h+'　·　单独查看东端屋架　·　按 R 复位')}
    }
    if(n===6||n===7){
       let ids=currentIds.filter(i=>D.objects[i].g==='11/交叉塔钟组');
       state.isolate=new Set(ids);syncViewer(false);viewer.setCam('R14');viewer.request();banner(h+'　·　单独查看唱诗钟　·　按 R 复位');
    }
    break;
 }
 case 'stepItems':if(in3d())openFind('','obj',nowModels.filter(i=>D.objects[i].p===n));break;
 case 'stepPart':selectPart(n,true);break;
 case 'focusstep':if(!in3d())break;if(n===2&&state.fine)toggleTrack();clearFocus();state.stepMode=n;repaint(true,false);break;
 case 'phase':clearFocus();state.phase=n;state.agepick=-1;repaint(true,false);break;
 case 'agepick':if(!in3d())break;state.agepick=state.agepick===n?-1:n;clearFocus();repaint(true,false);break;
 case 'grouppick':if(!in3d())break;state.group=state.group===n?-1:n;clearFocus();repaint(true,false);break;
 case 'focusgroup':openPage('split',1,{live:true});state.group=n;repaint(true);break;
 case 'splitframe':stopPlay();splitSet(n);break;
 case 'three':showFormat('three');break;
 case 'two':showFormat('two');break;
 case 'zen':zenToggle();break;
 case 'contents':directory();break;
 case 'help':help();break;
 case 'find':openFind();break;
 case 'more':state.maxshow+=72;showSearch();break;
 case 'domain':state.domain=v;
   for(let d of selectAll('#finder .flexbtn'))d.classList.toggle('on',d.dataset.v===v);
   state.maxshow=72;showSearch();break;
 case 'keyword':el('query').value=v;state.query=v;showSearch();el('query').focus();break;
 case 'book':library('cases',0);break;
 case 'volume':library(v);break;
 case 'topic':library('cases',n);break;
 case 'method':library('methods',n);break;
 case 'sub':library(state.channel,n);break;
 case 'comparison':library('compare',n);break;
 case 'tog3d':{
   const y=el('from').value,k=compareRows[state.sub][0];
   doneDialog();openPage('history',idYear(y),{cam:k,live:true});break;
 }
 case 'articlepic':largeView(D.cases[state.sub].photos,n,true);break;
 case 'gallerypic':largeView(Object.keys(D.gallery).sort().map(k=>['r'+k,k+'　'+D.gallery[k]]),n,true);break;
 case 'methodpic':largeView(selectAll('.photogrid img').map(k=>[k.dataset.src,D.lessons[state.sub][0]+'　·　'+k.alt]),n,true);break;
 case 'photo':largeView([[imgKey(),caption(curCam())]] ,0);break;
 case 'picout':scalePhoto(dialogPan,.74);break;
 case 'picin':scalePhoto(dialogPan,1.35);break;
 case 'picreset':resetPhoto(dialogPan);break;
 case 'picstep':state.lightIndex=(state.lightIndex+n+state.lightList.length)%state.lightList.length;displayLight();break;
 case 'modalclose':modalClose();break;
 case 'locate':centerOn(n);break;
 case 'focusframe':{let [id,f]=v.split('|').map(Number);centerOn(id,f);break}
 case 'partFit':partFit(n);break;
 case 'isolate':if(state.isolate){state.isolate=null;syncViewer(false);viewer.recenter();focusState=null;selectPart(n)}
   else{state.isolate=new Set([n]);syncViewer(false);selectPart(n,true)}break;
 case 'hideone':{
    if(state.isolate){state.isolate=null;viewer.recenter()}
    state.selected=0;state.hidden.add(n);el('parts').hidden=true;focusState=null;syncViewer(false);banner('隐藏了 '+state.hidden.size+' 件，按 R 恢复。');break;
 }
 case 'unhide':restoreView();break;
 case 'partclose':dismissPart();break;
 case 'in':case 'out':
    if(state.format==='three')viewer?.zoom(a==='in'?.74:1.35135);
    else scalePhoto(stillPan,a==='in'?1.36:.75);break;
 case 'reset':restoreView();break;
 case 'projection':viewer?.projection();banner(viewer?.cam.ortho?'正交投影':'透视投影');break;
 case 'focusall':viewer?.fit();break;
 case 'cut':case 'opts':floatShow(a);break;
 case 'floatclose':floatClose();reformat();break;
 case 'axis':state.axis=v;state.cut=({X:70,Y:0,Z:27})[v]||0;state.flip=v==='Z';viewer.update({section:plane()});reformat();drawFloat();break;
 case 'flip':state.flip=!!n;viewer.update({section:plane()});drawFloat();break;
 case 'quality':viewer.quality(v).catch(e=>{console.warn(e);banner('更高精度没有载入。请使用轻量模式。')});drawFloat();break;
 case 'material':state.theme=n;viewer.update({theme:n});drawFloat();break;
 case 'base':state.hideBase=!!n;syncViewer(false);drawFloat();break;
 case 'bg':state.night=!!n;viewer.update({night:state.night});reformat();drawFloat();break;
 case 'locked':state.lock=!!n;drawFloat();break;
 case 'save':{
    if(!viewer?.live)break;
    viewer.draw();if(!viewer.cpu&&viewer.final)viewer.present(viewer.final.w,viewer.final.h);el('canvas').toBlob(blob=>{
       viewer.request();if(!blob)return;const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download='Koelner_Dom_'+curCam()+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
    },'image/png');break;
 }
 default:console.warn('Unrecognized action',a,v);
 }
}
function listeners(){
 document.addEventListener('click',e=>{
    const b=e.target.closest('button[data-act]');
    if(b){execute(b.dataset.act,b.dataset.v||'',b);return}
    if(e.target===el('window')){
       let r=el('window').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modalClose();
    }
 });
 el('window').addEventListener('cancel',e=>{e.preventDefault();modalClose()});
 document.addEventListener('input',e=>{
   let t=e.target;
   if(t.id==='query'){state.query=t.value;state.maxshow=72;showSearch()}
   if(t.id==='cutline'){state.cut=+t.value;el('metric').textContent=state.cut.toFixed(1)+' m';viewer.update({section:plane()},true)}
   if(t.id==='range'){stopPlay();rangeGo(+t.value,true)}
 });
 document.addEventListener('change',e=>{
   if(e.target.id==='range'){if(state.mode==='split')splitSet(+e.target.value,false);else if(state.fine)trackSeek(+e.target.value,false);else viewer?.request()}
 });
 document.addEventListener('submit',e=>{if(e.target.id==='seek'){e.preventDefault();frameSet(+e.target.querySelector('input').value)}});
 document.addEventListener('keydown',e=>{
    if(e.isComposing)return;
    if((e.metaKey||e.ctrlKey)&&e.code==='KeyK'){e.preventDefault();openFind();return}
    if(e.altKey||e.metaKey||e.ctrlKey)return;
    if(el('window').open){
       if(state.dialog==='image'&&e.key.startsWith('Arrow')){e.preventDefault();execute('picstep',e.key==='ArrowLeft'||e.key==='ArrowUp'?-1:1)}
       if(e.target.id==='query'&&e.key==='Enter'){let b=el('results').querySelector('button:not(:disabled)');if(b)b.click()}
       return;
    }
    if(e.key==='Escape'){
       if(state.floating){floatClose();reformat()}
       else if(!el('parts').hidden)dismissPart();
       else if(state.zen)zenToggle();
       else stopPlay();
       return;
    }
    if(e.target.matches('input,textarea,select'))return;
    if(e.code==='KeyR'){restoreView();return}
    if(e.code==='KeyF'){zenToggle();return}
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
       e.preventDefault();const jump=e.key==='ArrowLeft'?-1:1;
       if(state.fine&&!e.shiftKey){stopPlay();trackSeek(state.frame+jump,false)}
       else tick(jump);
    }
    if(e.code==='Space'){e.preventDefault();startPlay()}
    if(e.code==='KeyI')directory();
 });
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stopPlay()});
 new ResizeObserver(()=>{viewer?.request();updateImagePos(stillPan);if(state.dialog==='image')updateImagePos(dialogPan)}).observe(el('picture'));
 setupPointer();
}
function noViewer(message){
 failed=true;state.format='two';state.group=-1;state.isolate=null;state.selected=0;
 el('loading').hidden=true;el('parts').hidden=true;repaint(false);
 banner(message||'浏览器无法显示 WebGL 2。已打开渲染图，可以继续读年表和图册。',7200);
}
function init(){
 el('find').innerHTML=icon('search');el('book').innerHTML=icon('library')+'<span>史料室</span>';el('book').title='专题、同机位对照和资料';el('help').innerHTML=icon('help');
 el('primary').innerHTML=Object.entries(pages).map(([id,d])=>action('mode',d.name,id)).join('');
 indexSearch();listeners();repaint(false);
 try{
   viewer=new DomViewer(el('canvas'),updateIndicator);
   syncViewer(true);
   viewer.load().catch(e=>{console.warn(e);if(!viewer.live)noViewer();else{viewer.level='d';viewer.request();banner('高精度数据未加载，当前使用轻量模型。')}});
 }catch(e){console.warn(e);noViewer()}
}
function locationForModel(){
 const [,key,code]=(location.hash.match(/^#(year|step|view|history|assembly|part)\/([A-Za-z0-9_]{1,16})$/)||[]);
 if(!key)return;
 if(el('window').open)modalClose();
 const num=Number(code);
 if(key==='part'&&Number.isInteger(num)&&num>=2&&num<=1992){
   const id=D.sids[1].find(i=>D.objects[i].gid===num);
   if(id===undefined)return;
   const part=D.objects[id];
   if(!viewer||failed){
      const k=D.years.findIndex(r=>part.f.some(([a,b])=>r.frame>=a&&r.frame<=b));
      if(k!==-1)openPage('history',k,{read:true});
      banner('G'+pad(num,4)+'　'+part.n+' · 当前显示原年代图。需要 WebGL 2 才能单独查看构件。',7500);
   }else centerOn(id);
 }else if(key==='year'&&idYear(num)>=0){
   openPage('history',idYear(num),{read:true,detail:false});
 }else if(key==='step'&&Number.isInteger(num)&&num>=1&&num<=26){
   openPage('steps',num-1,{read:true});
 }else if(key==='view'&&Object.values(pages).some(t=>t.keys.includes(code))){
   goKey(code);
 }else if((key==='history'||key==='assembly')&&Number.isInteger(num)&&num>0){
   const which=key==='history';
   if(num>(which?4561:1849))return;
   const index=which?vYear(num):V.min(Math.round((num-1)/72),0,25);
   openPage(which?'history':'steps',index,{read:true,live:true,detail:false});
   if(!failed&&viewer){
     if(!state.fine)toggleTrack();
     trackSeek(num);
   }
 }
}
init();
window.addEventListener('hashchange',locationForModel);
locationForModel();
