const by=id=>document.getElementById(id)
const data=JSON.parse(by('db').textContent)
const meta=data.views,keys=Object.keys(meta)
const small=()=>innerWidth<=980
const esc=x=>String(x).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x))
const fmt=x=>x.toLocaleString('en-US')
const idOf=(k,i)=>k+'_P'+String(i+1).padStart(4,'0')
const tag=(k,add=true)=>k+'　'+(meta[k].year?(meta[k].year+(add?' · ':'')):'')+(add?meta[k].zh:'')
const root=data.online?'../index.html':'../打开这里.html'
const book=(i,n='atlas')=>(data.online?'../reader/':'../阅览室/')+'index.html#'+n+'/'+i
const out=(u,t)=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)} ↗</a>`
const tools=['','剖切线','轮廓','折线与线脚','材料分界']
const ink=['','#9e411c','#112e3a','#506773','#4c7974']
const doc=document.body.classList
const px=by('map'),marks=by('overlay'),stage=by('stage')
const cache=new Map(),live=new Map(),faded=new Set(),filters=new Set()
let view='V01',second='',currentTab='set',generation=0
let w=0,h=0,dpr=1,s=1,baseScale=1,cx=0,cy=0,split=.5,grid=true,reading=false,ruler=false,limit=60
let active=null,isolated=null,a0=null,a1=null,hover=null,request=0,redraw=0,tipTimer=0
const A=()=>cache.get(view),B=()=>cache.get(second)
const axis=k=>['','X','Y','Z'][Math.abs(k)]
const unit=k=>(k<0?'−':'')+axis(k)
const toWorld=([x,y])=>[(x-w/2)/s+cx,(h/2-y)/s+cy]
const toPoint=([x,y])=>[(x-cx)*s+w/2,(cy-y)*s+h/2]
const length=(a,b)=>Math.hypot(b[0]-a[0],b[1]-a[1])
const options=(els,list=keys)=>els.innerHTML=list.map(k=>`<option value="${k}">${esc(tag(k))}</option>`).join('')
const hashKey=()=>view+(second?'+'+second:'')
const label=k=>k+'　'+(meta[k].year||meta[k].zh)
const localPhoto=k=>'SVG/'+k+'.svg'
const comparable=k=>{
 const same=[['V01','V02'],['V05',...keys.slice(16)],['V13','V14'],['V15','V16']].find(g=>g.includes(k))
 return same?same.filter(x=>x!==k):[]
}
function decode64(str){
 if(Uint8Array.fromBase64)return Uint8Array.fromBase64(str)
 const raw=atob(str),arr=new Uint8Array(raw.length)
 for(let j=0;j<arr.length;j++)arr[j]=raw.charCodeAt(j)
 return arr
}
window.KDLines=(k,str)=>live.get(k)?.resolve(decode64(str))
async function raw(k){
 if(data.online){
   const r=await fetch(data.dir+'/'+k+'.bin')
   if(!r.ok)throw Error(k+' 加载失败')
   return new Uint8Array(await r.arrayBuffer())
 }
 const script=document.createElement('script')
 const p=new Promise((resolve,reject)=>{
  live.set(k,{resolve})
  script.onerror=()=>reject(Error('请检查“线稿数据”目录和图号 '+k))
  script.onload=()=>reject(Error('无法读取 '+k))
  script.src=data.dir+'/'+k+'.js'
  document.head.appendChild(script)
 })
 try{return await p}finally{script.remove();live.delete(k)}
}
function prepare(v){
 const buckets=[]
 for(const [ix,g,name,group,mesh,order,origin,sets]of v.parts){
   let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity
   const layers=[]
   for(const [cls,paths]of sets){
     const path=new Path2D()
     let total=0
     for(const line of paths){
       for(let j=0;j<line.length;j+=2){
         const x=line[j]/v.units,y=line[j+1]/v.units
         line[j]=x;line[j+1]=y
         if(j===0)path.moveTo(x,y)
         else path.lineTo(x,y)
         if(x<x0)x0=x;if(y<y0)y0=y
         if(x>x1)x1=x;if(y>y1)y1=y
       }
       total+=line.length/2-1
     }
     layers.push({cls,path,paths,total})
   }
   const id=idOf(v.key,ix)
   buckets.push({key:v.key,id,ix,g,name,group,mesh,order,origin,layers,bounds:[x0,y0,x1,y1]})
 }
 v.parts=buckets
 return v
}
const requests=new Map()
function get(k){
 if(cache.has(k))return Promise.resolve(cache.get(k))
 if(requests.has(k))return requests.get(k)
 const p=(async()=>{
   if(typeof DecompressionStream==='undefined'||typeof Path2D==='undefined')throw Error('此浏览器不支持线稿解压或绘制。')
   const compressed=await raw(k)
   const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('deflate'))
   const obj=await new Response(stream).json()
   if(obj.key!==k||obj.parts.length!==meta[k].n)throw Error('图纸数据不完整')
   const v=prepare(obj)
   if(k===view||k===second)cache.set(k,v)
   return v
 })().finally(()=>requests.delete(k))
 requests.set(k,p)
 return p
}
function say(t,delay=3000){
 clearTimeout(tipTimer)
 const box=by('tip')
 box.hidden=!t;box.textContent=t
 if(delay&&t)tipTimer=setTimeout(()=>box.hidden=true,delay)
}
function openTab(k,force=true){
 currentTab=k
 for(const b of document.querySelectorAll('[data-tab]')){
   b.classList.toggle('active',k===b.dataset.tab)
   by(b.dataset.tab).hidden=k!==b.dataset.tab
 }
 if(force)sidebar(true)
 if(k==='find'){search();by('keyword').focus()}
 if(k==='set'&&doc.contains('open'))positionList()
}
function positionList(){
 const a=by('set').querySelector('.active')
 const box=by('set')
 if(a&&(a.offsetTop<box.scrollTop||a.offsetTop+a.offsetHeight>box.scrollTop+box.clientHeight))box.scrollTop=a.offsetTop-box.clientHeight*.3
}
function sidebar(on){
 doc.toggle('open',on);by('menu').setAttribute('aria-expanded',on)
 if(on)positionList()
}
function list(){
 const heads={V01:'01　平面与立面',V07:'02　剖切',V13:'03　屋架与交叉塔',V17:'04　八幅南立面'}
 by('set').innerHTML=keys.map(k=>`${heads[k]?'<h2>'+heads[k]+'</h2>':''}
  <button data-sheet="${k}" class="${view===k?'active':''}"><b>${k}</b><span>${meta[k].year?meta[k].year+'　':''}${esc(meta[k].zh)}<small>${esc(meta[k].de)}</small></span><i>${meta[k].year?'':'1 / '+meta[k].denom}</i></button>`).join('')
 positionList()
}
function layers(){
 const groups=new Set([view,second].filter(Boolean).flatMap(k=>data.parts[k].map(q=>q[1])))
 const families=meta[view].families
 const box=by('content')
 const prev=box.scrollTop
 box.innerHTML='<h2>线型</h2>'+tools.map((v,k)=>k?`<label><input type="checkbox" data-kind="${k}" ${filters.has(k)?'':'checked'}>${v}<i style="--swatch:${ink[k]}"></i></label>`:'').join('')+
 '<h2>按构造分组</h2>'+families.map((v,k)=>groups.has(k)?`<label><input type="checkbox" data-family="${k}" ${faded.has(k)?'':'checked'}><b>${String(k).padStart(2,'0')}</b>${esc(v)}</label>`:'').join('')+
 '<button id="showAll">恢复全部线条</button>'
 box.scrollTop=prev
}
function search(reset=true){
 if(reset)limit=70
 const norm=t=>t.toLowerCase().replace(/[\s./·_—–-]/g,'')
 const q=norm(by('keyword').value)
 const all=by('allSheets').checked
 const found=[]
 for(const k of all?keys:[view,second].filter(Boolean))for(const [ix,g,n]of data.parts[k]){
  const id=idOf(k,ix)
  if(!q||norm([n,id,meta[k].families[g]].join(' ')).includes(q))found.push([k,ix,id,g,n])
 }
 by('hits').textContent=fmt(found.length)+' 个图块'
 by('results').innerHTML=found.slice(0,limit).map(([k,i,id,g,name])=>`<button data-object="${id}" class="${id===active?.id?'hit':''}"><span>${esc(name)}<small>${id}　·　${esc(meta[k].families[g])}</small></span></button>`).join('')+
 (found.length>limit?'<button id="load">再显示 70 项</button>':!found.length?'<p>没有匹配项。可以勾选跨图纸查找。</p>':'')
}
function caption(){
 const m=meta[view]
 document.title=tag(view)+'　·　科隆大教堂'
 by('title').textContent=second?'':m.de
 by('pick').value=view
 by('prev').disabled=view===keys[0]
 by('next').disabled=view===keys.at(-1)
 by('page').href=book(m.page)
 by('page').textContent='图集 p. '+m.page+' ↗'
 by('pair').setAttribute('aria-pressed',!!second)
 by('second').hidden=!second
 doc.toggle('compare',!!second)
 if(second){
  options(by('target'),comparable(view));by('target').value=second
  by('leftKey').textContent=label(view);by('rightKey').textContent=label(second)
 }
 by('bar').hidden=!second
 by('stats').textContent=second?label(view)+'   /   '+label(second):
  `${m.n} 图块　·　${fmt(m.counts.reduce((a,b)=>a+b))} 线段　·　A1　1∶${m.denom}`
 by('coords').textContent=''
}
function openHash(){
 const [,k,opt,ix]=(location.hash.match(/^#(V\d\d)(?:\+(V\d\d))?(?:\/P(\d{1,4}))?$/)||[])
 const first=keys.includes(k)?k:'V01'
 const other=comparable(first).includes(opt)?opt:''
 load(first,other,ix?Number(ix)-1:null)
}
async function load(k,b='',ix=null){
 const ticket=++generation
 const keep=view===k&&!!A()&&ix===null
 view=k;second=b
 reading=true
 for(const old of cache.keys())if(old!==k&&old!==b)cache.delete(old)
 hideCard(false);measure(false)
 if(!keep){faded.clear();filters.clear();split=.5}
 caption();list();layers()
 if(currentTab==='find')search()
 if(small())sidebar(false)
 by('badge').className=''
 by('badge').textContent='读取线稿　'+k+(b?'　/　'+b:'')
 try{
  await Promise.all([k,b].filter(Boolean).map(get))
  if(generation!==ticket)return
  reading=false;by('badge').textContent=''
  resize(!keep)
  if(ix!=null){
    const part=A().parts.find(p=>p.ix===ix)
    if(part)showCard(part,true)
  }
 }catch(e){
   if(ticket!==generation)return
   by('badge').className='fail'
   by('badge').innerHTML=esc(e.message)+'<br>'+out(data.online?data.zip:localPhoto(k),data.online?'下载图纸包':'打开 A1 矢量图')
 }
}
function go(k,b='',p=null){
 if(!keys.includes(k))return
 if(!comparable(k).includes(b))b=''
 const url='#'+k+(b?'+'+b:'')+(p==null?'':'/P'+String(p+1).padStart(4,'0'))
 if(location.hash===url)openHash()
 else location.hash=url
}
function compare(){
 if(second){go(view);return}
 let k=view
 if(!comparable(k).length)k='V23'
 const opt=comparable(k)
 go(k,opt.includes('V23')?'V23':opt.includes('V19')?'V19':opt[0])
}
function frame(g){
 const [x,y,r,b]=g
 const margin=Math.min(w<700?20:42,w*.075,h*.083)
 return Math.max(.01,Math.min((w-2*margin)/Math.max(.002,r-x),(h-2*margin)/Math.max(.002,b-y)))
}
function reset(){
 const [x,y,r,t]=meta[view].bounds
 s=baseScale=frame(meta[view].bounds);cx=.5*(x+r);cy=.5*(y+t)
 constrain();invalidate(true)
}
function resize(fit=false){
 if(!w)fit=true
 const prev=s/baseScale
 w=stage.clientWidth;h=stage.clientHeight
 if(w<2||h<2)return
 dpr=Math.max(1,Math.min(devicePixelRatio,2.4,Math.sqrt(8500000/(w*h))))
 for(const c of [px,marks]){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}
 if(fit)reset()
 else{baseScale=frame(meta[view].bounds);s=baseScale*prev;constrain();invalidate(true)}
}
function constrain(){
 const [x,y,r,t]=meta[view].bounds
 s=clamp(s,baseScale*.65,baseScale*180)
 cx=clamp(cx,x-w*.27/s,r+w*.27/s)
 cy=clamp(cy,y-h*.27/s,t+h*.27/s)
 by('fit').textContent=Math.round(100*s/baseScale)+'%'
 by('bar').style.left=(100*split)+'%'
 by('handle').setAttribute('aria-valuenow',Math.round(100*split))
}
function zoom(factor,p=[w/2,h/2],publish=false){
 const [x,y]=toWorld(p)
 s=clamp(s*factor,baseScale*.65,baseScale*180)
 cx=x-(p[0]-w/2)/s;cy=y+(p[1]-h/2)/s
 constrain()
 if(publish)invalidate(true);else preview()
}
const intersects=([x,y,r,t],[u,v,a,b])=>r>=u&&x<=a&&t>=v&&y<=b
const onPart=p=>!faded.has(p.g)&&(!isolated||isolated===p.id)
const newCanvas=()=>{
 let c=document.createElement('canvas');c.width=px.width;c.height=px.height;return c
}
function lineImage(v){
 const c=newCanvas(),ctx=c.getContext('2d')
 const range=[cx-w/(2*s),cy-h/(2*s),cx+w/(2*s),cy+h/(2*s)]
 ctx.setTransform(dpr*s,0,0,-dpr*s,dpr*(w/2-cx*s),dpr*(h/2+cy*s))
 ctx.lineCap='round';ctx.lineJoin='round'
 const ps=v.parts.filter(p=>onPart(p)&&intersects(p.bounds,range))
 for(let i=4;i>0;i--){
   if(filters.has(i))continue
   const heavy=i===1
   const lw=clamp(([0,1,.57,.39,.36][i]+Math.log2(s/baseScale)*.21),.38,2.5)
   ctx.lineWidth=lw/s
   ctx.strokeStyle=ink[i]
   ctx.globalAlpha=heavy ? .89 : i===2 ? .91 : .78
   for(const p of ps)for(const layer of p.layers)if(layer.cls===i)ctx.stroke(layer.path)
 }
 if(active&&active.key===v.key&&onPart(active)){
   ctx.globalAlpha=1;ctx.strokeStyle='#cb4717';ctx.lineWidth=2.4/s
   for(const q of active.layers)if(!filters.has(q.cls))ctx.stroke(q.path)
 }
 if(v.buffer?.el){v.buffer.el.width=0;v.buffer.el.height=0}
 v.buffer={el:c,x:cx,y:cy,z:s}
}
function paper(ctx){
 ctx.fillStyle='#fcfbf5';ctx.fillRect(0,0,w,h)
 if(!grid)return
 const step=stepFor(83)
 const [u,v]=toWorld([0,h]),[a,b]=toWorld([w,0])
 ctx.font='11px Mono,monospace';ctx.fillStyle='#657979';ctx.lineWidth=.7;ctx.textBaseline='middle'
 for(let x=Math.ceil(u/step)*step;x<a;x+=step){
   const l=toPoint([x,0])[0]
   ctx.strokeStyle=Math.abs(x)<.00001?'#9db8b4':'#dae2dc';ctx.beginPath();ctx.moveTo(l,0);ctx.lineTo(l,h);ctx.stroke()
   const n=x*Math.sign(meta[view].projection[0])
   if(l>59&&l<w-22)ctx.fillText(digit(n),l+4,13)
 }
 for(let y=Math.ceil(v/step)*step;y<b;y+=step){
   const t=toPoint([0,y])[1]
   ctx.strokeStyle=Math.abs(y)<.00001?'#9db8b4':'#dae2dc';ctx.beginPath();ctx.moveTo(0,t);ctx.lineTo(w,t);ctx.stroke()
   if(t>30&&t<h-27)ctx.fillText(digit(y),8,t-7)
 }
 ctx.font='12px Mono,monospace';ctx.fillStyle='#234851'
 const z=meta[view].projection
 ctx.fillText(axis(z[0])+' / '+axis(z[1]),8,13)
}
const digit=n=>String(Math.round(1e4*n)/1e4)
function stepFor(px0){
 const u=px0/s
 const b=10**Math.floor(Math.log10(u))
 return [b,b*2,b*5,b*10].find(t=>t>=u)
}
function paint(){
 const ctx=px.getContext('2d')
 ctx.setTransform(dpr,0,0,dpr,0,0);paper(ctx)
 const blit=(v,left,right)=>{
    const b=v?.buffer
    if(!b)return
    const [x,y]=toPoint([b.x,b.y]),scale=s/b.z
    ctx.save();ctx.beginPath();ctx.rect(left,0,right-left,h);ctx.clip()
    ctx.drawImage(b.el,x-scale*w/2,y-scale*h/2,w*scale,h*scale)
    ctx.restore()
 }
 blit(A(),0,second?w*split:w)
 if(second)blit(B(),w*split,w)
 overlay()
}
function overlay(){
 const ctx=marks.getContext('2d')
 ctx.setTransform(dpr,0,0,dpr,0,0)
 ctx.clearRect(0,0,w,h)
 const line=stepFor(Math.min(68,w*.11))
 const width=line*s
 ctx.fillStyle='#fcfbf5ea';ctx.fillRect(8,h-31,width+56,26)
 ctx.strokeStyle='#193846';ctx.lineWidth=1.1
 ctx.beginPath();ctx.moveTo(14,h-21);ctx.lineTo(14,h-15);ctx.lineTo(14+width,h-15);ctx.lineTo(14+width,h-21);ctx.stroke()
 ctx.font='11px Mono,monospace';ctx.fillStyle='#193846'
 ctx.fillText(digit(line)+' m',20+width,h-12)
 if(!ruler)return
 const end=a1||hover
 function pin(q){
  const [x,y]=toPoint(q)
  ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.fillStyle='#ac451d'
  ctx.beginPath();ctx.arc(x,y,5,0,7);ctx.fill();ctx.stroke()
 }
 if(a0&&end){
   const [x,y]=toPoint(a0),[r,b]=toPoint(end)
   ctx.strokeStyle='#bb4e1c';ctx.lineWidth=2
   ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(r,b);ctx.stroke()
   const val=length(a0,end).toFixed(3)+' m'
   ctx.font='14px Mono,monospace'
   const q=ctx.measureText(val).width+21
   const mx=clamp((x+r-q)/2,2,w-q-2),my=clamp((y+b)/2-39,10,h-43)
   ctx.fillStyle='#9a3c15';ctx.fillRect(mx,my,q,29);ctx.fillStyle='white';ctx.fillText(val,mx+10,my+19)
 }
 if(a0)pin(a0)
 if(end)pin(end)
}
function invalidate(hard=false){
 clearTimeout(redraw)
 cancelAnimationFrame(request)
 request=requestAnimationFrame(()=>{
  if(reading)return
  if(hard){if(A())lineImage(A());if(B())lineImage(B())}
  paint()
 })
}
function preview(){
 cancelAnimationFrame(request)
 request=requestAnimationFrame(paint)
 clearTimeout(redraw)
 redraw=setTimeout(()=>invalidate(true),110)
}
function closest(pos,radius=9,snap=false){
 const v=second&&pos[0]>w*split?B():A()
 if(!v)return null
 const [x,y]=toWorld(pos),d=radius/s
 let best=d*d,item=null,where=null,vertex=null,vDist=(d*.73)**2
 const bounds=[x-d,y-d,x+d,y+d]
 for(const part of v.parts){
   if(!onPart(part)||!intersects(part.bounds,bounds))continue
   for(const layer of part.layers){
     if(filters.has(layer.cls))continue
     for(const p of layer.paths)for(let i=2;i<p.length;i+=2){
       const a=p[i-2],b=p[i-1],c=p[i],e=p[i+1]
       if((a<x-d&&c<x-d)||(a>x+d&&c>x+d)||(b<y-d&&e<y-d)||(b>y+d&&e>y+d))continue
       const u=c-a,t=e-b
       const f=clamp(((x-a)*u+(y-b)*t)/(u*u+t*t||1),0,1)
       const qx=a+f*u,qy=b+f*t,ds=(qx-x)**2+(qy-y)**2
       if(ds<best){best=ds;item=part;where=[qx,qy]}
       if(snap){
         const da=(a-x)**2+(b-y)**2,dc=(c-x)**2+(e-y)**2
         if(da<vDist){vDist=da;vertex=[a,b]}
         if(dc<vDist){vDist=dc;vertex=[c,e]}
       }
     }
   }
 }
 return item?{item,point:vertex||where}:null
}
function focus(p){
 const [x,y,u,v]=p.bounds
 s=clamp(frame(p.bounds)*.79,baseScale,baseScale*145)
 cx=(x+u)/2;cy=(y+v)/2
 if(w>850)cx+=w*.075/s
 else cy-=h*.096/s
 if(second)split=p.key===view ? .78 : .22
 constrain()
}
function hideCard(refresh=true){
 const old=!!active||!!isolated
 active=isolated=null
 by('card').hidden=true
 if(old&&refresh)invalidate(true)
 if(old&&location.hash.includes('/P'))history.replaceState(null,'','#'+hashKey())
}
function showCard(p,zoomIn=false){
 if(!p||ruler)return
 active=p
 if(isolated&&isolated!==p.id)isolated=null
 const title=p.name.replace(/^(现|剖|研|平|T\d)\s+/,'')
 const count=p.layers.reduce((a,b)=>a+b.total,0)
 by('card').innerHTML=`<button data-close aria-label="关闭">×</button><b>${p.id}　·　${meta[p.key].families[p.g]}</b>
 <h3 title="${esc(p.name)}">${esc(title)}</h3><p>Blender ${String(meta[p.key].scene).padStart(2,'0')}　/　${esc(p.group)}　·　${fmt(count)} 条线段</p>
 <button data-center>定位</button><button data-only>${isolated?'显示其余':'单独查看'}</button>
 <button data-name>查同名</button>`
 by('card').hidden=false
 if(zoomIn)focus(p)
 if(!second)history.replaceState(null,'','#'+p.key+'/P'+String(p.ix+1).padStart(4,'0'))
 invalidate(true)
}
function measure(on){
 ruler=on;hover=a0=a1=null
 by('ruler').setAttribute('aria-pressed',on)
 px.classList.toggle('measuring',on)
 if(on){
   hideCard()
   say('依次点取两个位置。靠近线条时吸附，按住 Alt 可关闭。',4600)
 }else say('')
 overlay()
}
function clickMap(pos,noSnap,rad){
 if(reading)return
 const found=noSnap&&ruler?null:closest(pos,rad,ruler)
 if(ruler){
   const p=found?.point||toWorld(pos)
   if(a0&&!a1){
     a1=p;hover=null
     const v=meta[view]
     const [i,j]=v.projection
     const delta=k=>((a1[k]-a0[k])*Math.sign(v.projection[k])).toFixed(3)
     say('投影距离 '+length(a0,a1).toFixed(3)+' m　·　Δ'+axis(i)+' '+delta(0)+'　Δ'+axis(j)+' '+delta(1),0)
   }else{a0=p;a1=hover=null;say('再点一次确定终点',2600)}
   overlay()
 }else if(found)showCard(found.item)
 else hideCard()
}
function changeLayer(){
 hideCard(false);a0=a1=null;say('');layers();invalidate(true)
}
function toggleGrid(){
 grid=!grid;by('grid').setAttribute('aria-pressed',grid);paint()
}
function modal(head,txt,small='KÖLNER DOM　 /　 矢量图纸'){
 by('article').innerHTML=`<div class="kicker">${esc(small)}</div><h2>${esc(head)}</h2>${txt}`
 if(!by('dlg').open)by('dlg').showModal()
 by('dlg').scrollTop=0
}
function note(k){
 const d=meta[k]
 const [a,b]=d.projection
 const foot=d.year?`<h3>${esc(d.when)}　 /　${esc(d.title)}</h3><p>${esc(d.history)}</p><p>${esc(d.note)}</p>
  <p>手册资料代码　${esc(d.refs)}</p>${out(book(d.book,'handbook'),'手册 p. '+d.book)} ${out(root+'#time/'+d.year,'年代细读')}`:''
 return `<h3>${esc(tag(k))}</h3>${foot}<p>Blender 基础版　·　场景 ${String(d.scene).padStart(2,'0')} ${d.area||''}${d.frame?'　第 '+d.frame+' 帧':''}<br>
 图面向右为 ${unit(a)}，向上为 ${unit(b)}。坐标按模型原轴显示，单位为米。</p>
 <small>${fmt(d.n)} 个图块　 /　${fmt(d.paths)} 条单线或折线　 /　A1 原幅 1∶${d.denom}</small>
 <p>${out(book(d.page),'A2 图集 p. '+d.page)} ${!data.online?out(localPhoto(k),'A1 矢量版'):''}</p>`
}
function details(){
 modal('图纸说明',[view,second].filter(Boolean).map(note).join('')+
 '<small>图中线条由模型提取。隐藏图层只会移走已显示的线，遮挡关系按该视图计算。细处和重叠表面可能有省略。投影距离不含视线方向上的深度，仅适合比较模型。</small>')
}
function save(){
 const links=data.online?out(data.zip,'下载 24 份 SVG 与 DXF'): [view,second].filter(Boolean).map(k=>
   `<h3>${esc(tag(k))}</h3>${out(localPhoto(k),'A1 矢量图 · SVG')}${out('DXF/'+k+'.dxf','CAD · DXF')}`).join('')+'<h3>图纸与构件</h3>'+out('图纸与构件.csv','CSV 索引')
 modal('图纸与索引',links+`<p>SVG 的图组与 DXF 的图块共用编号，例如 V01_P0001。CAD 模型空间的一个单位为一米。A1 打印请按原尺寸，避免使用“适合页面”。</p>
 <p>${out(book(meta[view].page),'对读 A2 图集')}${out(root+'#build/1','26 道工序')}</p><small>建筑与年代均按本项目的模型出图，不能代替现场测绘和施工图。</small>`)
}
function help(){
 modal('读一张线图',`<p>点线条查构件。拖动画面平移，滚轮或双指缩放。点上方百分比回到全图。左侧还可以用块名、塔名、部件或乐器查找。</p>
 <h3>对照</h3><p>历史图 V17 至 V24 与今日南立面 V05 使用同一套坐标，拖动橙色分界线比较。V01 与 V02、V13 与 V14、V15 与 V16 也各自成对。其他图会先跳到停工与完工的对照。</p>
 <h3>量距</h3><p>点两个位置，读线图上的距离和两个方向的分量。点第三个位置可重新开始。默认吸附到最近的端点或线段，按 Alt 暂停吸附。结果是投影值，斜向构件的空间长度请查三维工程。</p>
 <h3>快捷键</h3><p>← →　换图　　 M　目录　　 L　图层　　 /　查找<br>C　对照　　 R　量距　　 G　网格　　 F　复位<br>Esc　退出当前工具或收起侧栏</p>
 <small>全图以米为单位。颜色区分剖切与可见棱线。线图按固定视点生成，局部轮廓、细部和相交处可能省略。隐藏一条线不会补画其后方的几何。</small>`)
}
const points=new Map()
const pos=e=>{const rect=px.getBoundingClientRect();return [e.clientX-rect.left,e.clientY-rect.top]}
const mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2]
let gesture=null,shiftBar=false,hoverTask=0
function dragStart(pinch=false){
 const [p,q]=Array.from(points.values())
 if(!p)return
 gesture={p,pos:q?mid(p,q):p,center:[cx,cy],size:s,dist:q?Math.max(1,length(p,q)):0,moved:pinch||!!q}
}
px.addEventListener('pointerdown',e=>{
 if(e.button!==0||reading)return
 px.setPointerCapture(e.pointerId)
 points.set(e.pointerId,pos(e))
 dragStart()
 px.classList.add('drag')
})
px.addEventListener('pointermove',e=>{
 const p=pos(e),[u,v]=toWorld(p),ax=meta[view].projection
 by('coords').textContent=axis(ax[0])+' '+(u*Math.sign(ax[0])).toFixed(3)+'　'+axis(ax[1])+' '+v.toFixed(3)+' m'
 if(!points.has(e.pointerId)){
   if(ruler&&!a1&&!reading){
     cancelAnimationFrame(hoverTask)
     hoverTask=requestAnimationFrame(()=>{if(!ruler||a1)return;hover=e.altKey?toWorld(p):closest(p,9,true)?.point||toWorld(p);overlay()})
   }
   return
 }
 if(!gesture)return
 points.set(e.pointerId,p)
 const [pt,q]=Array.from(points.values()),now=q?mid(pt,q):pt
 if(!gesture.moved&&length(now,gesture.pos)<4)return
 gesture.moved=true
 const [x,y]=gesture.center
 const [a,b]=gesture.pos
 if(q&&gesture.dist)s=clamp(gesture.size*length(pt,q)/gesture.dist,baseScale*.65,baseScale*180)
 cx=x+(a-w/2)/gesture.size-(now[0]-w/2)/s
 cy=y-(b-h/2)/gesture.size+(now[1]-h/2)/s
 constrain();preview()
})
function endDrag(e){
 if(!points.has(e.pointerId))return
 points.delete(e.pointerId)
 if(points.size){dragStart(true);return}
 px.classList.remove('drag')
 const p=pos(e)
 if(gesture&&!gesture.moved&&e.type==='pointerup'&&length(p,gesture.pos)<5)clickMap(p,e.altKey,e.pointerType==='touch'?14:8)
 else if(gesture?.moved)invalidate(true)
 gesture=null
}
for(const kind of ['pointerup','pointercancel','lostpointercapture'])px.addEventListener(kind,endDrag)
px.addEventListener('wheel',e=>{
 e.preventDefault()
 const t=e.deltaMode===1?e.deltaY*14:e.deltaY
 if(!reading)zoom(Math.exp(-clamp(t,-180,180)*.0028),pos(e))
},{passive:false})
px.addEventListener('dblclick',e=>{
 if(!ruler&&active)showCard(active,true)
 else if(!ruler)zoom(1.75,pos(e),true)
})
px.addEventListener('pointerleave',()=>{by('coords').textContent='';hover=null;overlay()})
by('handle').onpointerdown=e=>{e.stopPropagation();shiftBar=true;by('handle').setPointerCapture(e.pointerId)}
function bar(k){
 split=clamp(k,.06,.94);constrain();paint()
}
by('handle').onpointermove=e=>{if(shiftBar)bar(pos(e)[0]/w)}
by('handle').onlostpointercapture=()=>shiftBar=false
by('handle').onkeydown=e=>{
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){bar(split+(e.key==='ArrowLeft'?-.025:.025));e.preventDefault();e.stopPropagation()}
}
function choose(id){
 const k=id.slice(0,3),ix=Number(id.slice(5))-1
 if(!keys.includes(k))return
 if(k!==view&&k!==second){go(k,'',ix);return}
 const p=cache.get(k)?.parts.find(q=>q.ix===ix)
 if(p){
  measure(false);isolated=null;faded.delete(p.g);filters.clear();layers()
  if(small())sidebar(false)
  showCard(p,true)
 }
}
by('home').href=root
options(by('pick'))
by('pick').onchange=e=>go(e.target.value,second)
by('target').onchange=e=>go(view,e.target.value)
by('keyword').oninput=by('allSheets').onchange=()=>search()
by('keyword').onkeydown=e=>{if(e.key==='Enter')by('results').querySelector('button')?.click()}
by('content').onchange=e=>{
 const d=e.target.dataset,kind='kind'in d
 const list=kind?filters:faded
 const v=Number(kind?d.kind:d.family)
 if(e.target.checked)list.delete(v);else list.add(v)
 changeLayer()
}
const actions={
 menu:()=>{if(!doc.contains('open')||currentTab!=='set')openTab('set');else sidebar(false)},
 layers:()=>{if(!doc.contains('open')||currentTab!=='content')openTab('content');else sidebar(false)},
 hide:()=>sidebar(false),shade:()=>sidebar(false),ruler:()=>measure(!ruler),pair:compare,grid:toggleGrid,
 prev:()=>go(keys[keys.indexOf(view)-1],second),next:()=>go(keys[keys.indexOf(view)+1],second),
 fit:reset,plus:()=>zoom(1.45,undefined,true),minus:()=>zoom(1/1.45,undefined,true),
 showAll:()=>{faded.clear();filters.clear();changeLayer()},
 load:()=>{limit+=70;search(false)},more:details,help,save,
 full:async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{sidebar(false);say('此设备可用浏览器菜单切换显示模式。')}}
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button,#shade')
 if(!b)return
 const d=b.dataset
 if(d.sheet)go(d.sheet)
 else if(d.tab)openTab(d.tab)
 else if(d.object)choose(d.object)
 else if('close'in d)hideCard()
 else if('center'in d&&active)showCard(active,true)
 else if('only'in d&&active){
    if(second){const k=active.key,id=active.id,ix=active.ix;history.replaceState(null,'','#'+k+'/P'+String(ix+1));load(k,'',ix).then(()=>{if(active?.id===id){isolated=id;showCard(active,true)}});return}
    isolated=isolated?null:active.id;showCard(active,!!isolated)
 }
 else if('name'in d&&active){
   by('keyword').value=active.name.replace(/^(现|剖|研|平|T\d)\s+/,'').replace(/\.\d+$/,'')
   by('allSheets').checked=true;openTab('find')
 }
 else if(Object.hasOwn(actions,b.id))actions[b.id]()
})
document.addEventListener('keydown',e=>{
 if(by('dlg').open||e.metaKey||e.ctrlKey)return
 if(e.key==='Escape'){
    if(e.target.matches('input')){e.target.blur();return}
    if(active)hideCard()
    else if(ruler)measure(false)
    else if(small()&&doc.contains('open'))sidebar(false)
    else if(second)go(view)
    else sidebar(false)
    return
 }
 if(e.target.matches('input,textarea,select'))return
 const id={arrowleft:'prev',arrowright:'next',m:'menu',l:'layers',f:'fit',g:'grid',c:'pair',r:'ruler','?':'help','+':'plus','=':'plus','-':'minus'}[e.key.toLowerCase()]
 if(id){actions[id]();e.preventDefault()}
 if(e.key==='/'){e.preventDefault();openTab('find')}
})
new ResizeObserver(()=>resize()).observe(stage)
window.addEventListener('hashchange',openHash)
window.addEventListener('resize',()=>{if(small()&&innerHeight<470)sidebar(false)})
document.fonts.ready.then(()=>{if(w)paint()})
sidebar(!small())
openHash()

