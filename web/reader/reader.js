const el=id=>document.getElementById(id)
const R=JSON.parse(el('data').textContent)
const escapeText=v=>String(v).replace(/[<>&'"]/g,x=>'&#'+x.charCodeAt(0)+';')
const pad=n=>String(n).padStart(3,'0')
const narrow=()=>window.innerWidth<=980
const copyMode=()=>document.body.classList.contains('prose')
const filename={handbook:'科隆大教堂_营建史与建模手册.pdf',atlas:'科隆大教堂_建筑图集_A2.pdf'}
const title={handbook:'营建史与建模手册',atlas:'建筑图集'}
const names=['handbook','atlas']
const home=R.offline?'../打开这里.html':'../index.html'
const clean=s=>s.replace(/\s+/g,'').toLowerCase()
let book='',num=0,zoom=1,wide=false,filter='',openMark=false
const page=()=>R[book][num-1]
const go=n=>{location.hash=book+'/'+Math.max(1,Math.min(Math.round(n),R[book].length))}
const path=i=>book+'/'+pad(i)+'.webp'
const rstyle=v=>'left:'+v[0]+'%;top:'+v[1]+'%;width:'+v[2]+'%;height:'+v[3]+'%'
const destination=to=>typeof to==='number'?'#'+book+'/'+to:to
const caption=to=>typeof to==='number'?pad(to)+'　'+R[book][to-1].title:new URL(to).hostname
function markMatches(txt){
 const val=el('query').value.trim()
 if(!val)return escapeText(txt)
 const key=val.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')
 const regex=new RegExp('('+key+')','gi')
 return txt.split(regex).map((s,i)=>i%2?'<mark>'+escapeText(s)+'</mark>':escapeText(s)).join('')
}
function excerpt(p,i){
 const tex=p.words.map(q=>q[4]).join(' ')
 let more=''
 if(book==='handbook'){
  more=(R.chronology[i]||R.steps[i]||R.shots[i]||[]).flat().join(' ')
  if(i>=224&&i<=233)more+=' '+Object.values(R.refs).filter(v=>v[3]===i).map(v=>v[2]).join(' ')
 }
 return tex+' '+more
}
function refreshIndex(){
 const items=[]
 R[book].forEach((p,i)=>{
  const content=excerpt(p,i+1)
  if(filter&&!clean(p.title+' '+content).includes(filter)&&filter!==String(i+1))return
  let teaser=''
  if(filter){
   const raw=content.replaceAll('\n',' ')
   const start=raw.toLowerCase().indexOf(el('query').value.trim().toLowerCase())
   if(start>=0)teaser='<small>'+markMatches(raw.slice(Math.max(0,start-14),start+36))+'…</small>'
  }
  items.push(`<a data-target="${i+1}" class="${p.level===1?'major ':''}${i+1===num?'current':''}" href="#${book}/${i+1}"><b>${pad(i+1)}</b><span>${markMatches(p.title)}</span>${teaser}</a>`)
 })
 el('index').innerHTML=items.join('')
 el('result').textContent=filter?'找到 '+items.length+' 页　/　'+R[book].length:'目录　/　'+R[book].length+' 页'
 markPage()
}
function markPage(){
 const current=el('index').querySelector('.current')
 current?.classList.remove('current')
 const item=el('index').querySelector('[data-target="'+num+'"]')
 if(item){
   item.classList.add('current')
   const nav=el('index')
   if(item.offsetTop<nav.scrollTop||item.offsetTop+item.offsetHeight>nav.scrollTop+nav.clientHeight)
      nav.scrollTop=item.offsetTop-.34*nav.clientHeight
 }
}
function setOpen(yes){
 document.body.classList.toggle('open',yes);el('toggle').setAttribute('aria-expanded',yes)
 resize();markPage()
}
function link(l,absolute){
 const to=l[4],txt=caption(to)
 return `<a href="${escapeText(destination(to))}" aria-label="${escapeText(txt)}" title="${escapeText(txt)}" ${absolute?'style="'+rstyle(l)+'"':''} ${typeof to==='number'?'':'class="out" target="_blank" rel="noopener"'}>${absolute?'':escapeText(txt)}</a>`
}
function mark(){
 const blocks=page().words
 const match=new Set()
 if(filter){
  const parts=blocks.map(q=>clean(q[4])),txt=parts.join('')
  for(let start=txt.indexOf(filter);start>=0;start=txt.indexOf(filter,start+filter.length)){
   let offset=0
   parts.forEach((chunk,i)=>{
     if(offset<start+filter.length&&offset+chunk.length>start)match.add(i)
     offset+=chunk.length
   })
  }
 }
 el('highlights').innerHTML=Array.from(match).map(i=>'<i style="'+rstyle(blocks[i])+'"></i>').join('')
}
const tab=' target="_blank" rel="noopener"'
const smLink=(j,txt='')=>'<a href="#handbook/'+Number(j)+'">'+escapeText(txt||'P. '+pad(j))+'</a>'
const subheading=s=>'<h2>'+escapeText(s)+'</h2>'
const paragraph=s=>'<p>'+markMatches(s)+'</p>'
const muted=s=>'<p class="muted">'+markMatches(s)+'</p>'
function source(code,full){
 const [idx,name,url,p,refs]=R.refs[code]
 const source='<a href="'+escapeText(url)+'"'+tab+'>'+markMatches(name)+' ↗</a>'
 return '<section class="ref"><strong>'+pad(idx).slice(-2)+' · '+escapeText(code)+'</strong>'+source+
 (full?'<div class="cite">'+refs.map(j=>smLink(j,pad(j))).join('')+'</div>':smLink(p))+'</section>'
}
function layout(groups){
 if(book==='atlas'&&num>1){
   const words=page().words
   const legend=words.filter(w=>w[0]>14&&w[0]<17&&w[1]>90).map(w=>w[4])
   const refs=words.filter(w=>w[0]>=50&&w[0]<53&&w[1]>93).flatMap(w=>w[4].split('\n')).filter(k=>R.refs[k])
   const scale=words.find(w=>w[0]>=68&&w[0]<74&&w[1]>90)?.[4]
   const lead=legend.map(paragraph).join('')+muted((scale?scale+'　·　':'')+'A2　三维模型投影示意')
   const content=num===2?R.atlas.slice(2).map((t,j)=>'<a href="#atlas/'+(j+3)+'">'+markMatches(t.title)+'</a>').join(''):
    groups.filter(q=>q.y>7&&q.y<90).map(q=>{
       const s=q.text.replaceAll('\n','　')
       if(s.length<=12)return '<span class="tag">'+markMatches(s)+'</span>'
       return paragraph(s)
    }).join('')
   return lead+subheading(num===2?'图版索引':'图中标注')+content+
    (refs.length?subheading('资料与引用页')+refs.map(k=>source(k,false)).join(''):'')
 }
 if(book==='handbook'){
  if(R.chronology[num]){
   const [d,f,h,arch,look,note,refs]=R.chronology[num]
   return muted(d+'　·　场景 01 / 07　第 '+f+' 帧')+paragraph(h)+paragraph(arch)+
    subheading('看图')+paragraph(look)+subheading('复原范围')+paragraph(note)+
    subheading('资料与引用页')+refs.map(k=>source(k,false)).join('')
  }
  if(R.steps[num]){
   const [goal,how,verify,a,b,n,f,next,ye]=R.steps[num]
   return muted('场景 02　第 '+(a===b?a:a+'–'+b)+' 帧　·　新增 '+n+' 件')+subheading(goal)+paragraph(how)+
    subheading('核对')+paragraph(verify)+smLink(next,'本步细节　'+next)+smLink(ye,'对读年表　'+ye)
  }
  if(R.shots[num]){
   return R.shots[num].map(([id,t,label,line,pg,a,b])=>'<section class="shot">'+
    muted(id+'　·　'+t+'　/　'+a+'–'+b+' 帧')+subheading(label)+paragraph(line)+
    '<a href="'+home+'#film/'+id[0]+'/'+a+'"'+tab+'>放映 ↗</a><a href="'+home+'#study/'+id+'"'+tab+'>对照 ↗</a>'+smLink(pg)+'</section>').join('')
  }
  if(num>=224&&num<=233){
   return subheading(page().words[1][4])+muted('点资料名查看原文，点页码返回引用它的图页。')+
    Object.keys(R.refs).filter(k=>R.refs[k][3]===num).map(k=>source(k,true)).join('')
  }
 }
 return groups.map(v=>{
   const parts=v.text.split('\n')
   if(parts.length>1&&/^\d{3,5}$/.test(parts[0])&&/[=().]/.test(parts[1]))return '<pre><b>'+escapeText(parts.shift())+'</b> '+markMatches(parts.join(' '))+'</pre>'
   return paragraph(parts.join('　'))
 }).join('')
}
function reading(){
 const p=page()
 const groups=[]
 for(const block of p.words){
   const [x,y,w,h,txt]=block
   if(book==='handbook'&&(y<5||y>92)&&num>1)continue
   const str=txt.replace(/[ \t]+\n/g,'\n').trim()
   if(!str||clean(str)===clean(p.title))continue
   const last=groups.at(-1)
   if(last&&!str.includes('\n')&&!last.text.includes('\n')&&last.text.length>=8&&x>=last.x-1.8&&x<=last.x+6&&last.h<4.2&&h<4.2&&y>=last.y&&y-last.y<=last.h+1.4&&str.length>1){
     const prev=last.text
     last.text+=/[A-Za-z0-9]$/.test(prev)&&/^[A-Za-z0-9]/.test(str)?' '+str:str
     last.y=y;last.h=h
   }else groups.push({x,y,h,text:str})
 }
 const links=[...new Map(p.links.map(l=>[l[4],l])).values()]
 el('text').innerHTML=`<small>${title[book]}　 /　${pad(num)}　 ·　 图文摘读</small><h1>${markMatches(p.title)}</h1>
 <button id="readPic" aria-label="查看原图"><img src="${path(num)}" alt="${escapeText(p.title)}"><span>查看图版 ↗</span></button>
 ${layout(groups)}
 <details><summary>本页链接　${links.length}</summary>${links.map(l=>link(l,false)).join('')}</details>`
 el('readPic').onclick=()=>{setText(false);if(innerWidth<700&&innerHeight>500)magnify(1.65)}
}
function setText(enabled){
 document.body.classList.toggle('prose',enabled)
 el('center').hidden=enabled
 el('text').hidden=!enabled
 el('read').setAttribute('aria-pressed',enabled)
 el('read').title=enabled?'返回图版':'图文摘读'
 if(enabled)reading()
 resize()
 el('scroll').scrollTop=0;el('scroll').scrollLeft=0
}
function resize(){
 if(!book||copyMode())return
 const scroll=el('scroll'),p=page()
 const pad0=window.innerWidth<690?7:window.innerHeight<520?6:18
 el('center').style.setProperty('--pad',pad0+'px')
 const ww=scroll.clientWidth-2*pad0,hh=scroll.clientHeight-2*pad0
 const full=Math.min(ww,hh*p.w/p.h)
 const base=wide?ww:full
 const w=Math.max(1,base*zoom)
 const plate=el('paper')
 plate.style.width=w+'px';plate.style.height=(w*p.h/p.w)+'px'
 el('fit').textContent=Math.round(w/full*100)+'%'
 el('minus').disabled=zoom<=.65
 el('plus').disabled=zoom>=5
 el('wide').setAttribute('aria-pressed',wide)
}
function magnify(m){
 const doc=el('scroll')
 const x=(doc.scrollLeft+.5*doc.clientWidth)/doc.scrollWidth
 const y=(doc.scrollTop+.5*doc.clientHeight)/doc.scrollHeight
 if(m===0){zoom=1;wide=false}
 else zoom=Math.max(.65,Math.min(5,zoom*m))
 resize()
 doc.scrollLeft=x*doc.scrollWidth-.5*doc.clientWidth
 doc.scrollTop=y*doc.scrollHeight-.5*doc.clientHeight
}
function show(){
 const [type,n]=location.hash.slice(1).split('/')
 const next=names.includes(type)?type:'handbook',changed=book!==next
 book=next
 num=Math.max(1,Math.min(R[book].length,Math.round(Number(n))||1))
 if(changed){
   el('query').value='';filter=''
   refreshIndex()
   el('books').value=book
   el('jump').max=String(R[book].length)
   el('max').textContent='/ '+R[book].length
   el('download').href=R.offline?'../'+filename[book]:R.repo+'Koelner_Dom_'+(book==='atlas'?'Atlas':'Handbook')+'.pdf'
 }
 const p=page()
 document.title=p.title+' · '+title[book]+'｜科隆大教堂'
 el('label').textContent=p.title
 el('prev').disabled=num===1
 el('next').disabled=num===R[book].length
 el('jump').value=num
 el('print').alt=p.title
 el('print').src=path(num)
 el('links').innerHTML=p.links.map(l=>link(l,true)).join('')
 const extra=(book==='handbook'?R.related:R.byPlate)[num]||[]
 const routes={guide:'科隆大教堂_互动导览.html',drawing:'矢量图纸/index.html',panorama:'科隆大教堂_时光全景.html',figures:'科隆大教堂_柱像图鉴.html'}
 el('related').innerHTML=extra.map(([dest,label])=>{
   const [tool,section]=dest.split('#')
   const href=dest.startsWith('#')?home+dest:'../'+(R.offline?routes[tool]:tool+'/index.html')+'#'+section
   return `<a href="${escapeText(href)}" target="_blank" rel="noopener">${escapeText(label)} ↗</a>`
 }).join('')
 el('summary').textContent='P. '+pad(num)+'　·　'+p.links.length+' 处链接'
 markPage();mark()
 if(copyMode())reading()
 el('related').scrollLeft=0
 el('scroll').scrollTop=0;el('scroll').scrollLeft=0
 resize()
 if(!copyMode()&&zoom>1)el('scroll').scrollLeft=(el('scroll').scrollWidth-el('scroll').clientWidth)/2
 if(narrow())setOpen(false)
}
el('prev').onclick=()=>go(num-1);el('next').onclick=()=>go(num+1)
el('back').href=home
el('go').onsubmit=e=>{e.preventDefault();go(Number(el('jump').value)||num)}
el('jump').onfocus=()=>el('jump').select()
el('books').onchange=e=>{location.hash=e.target.value+'/1'}
el('plus').onclick=()=>magnify(1.3);el('minus').onclick=()=>magnify(1/1.3)
el('wide').onclick=()=>{wide=!wide;zoom=1;resize()}
el('fit').onclick=()=>magnify(0)
el('read').onclick=()=>setText(!copyMode())
el('room').addEventListener('click',e=>{if(narrow()&&e.target===el('room'))setOpen(false)})
el('toggle').onclick=()=>setOpen(!document.body.classList.contains('open'))
el('x').onclick=()=>setOpen(false)
el('find').onclick=()=>{setOpen(true);el('query').focus();el('query').select()}
el('toggleLinks').onclick=()=>{
 openMark=!openMark
 el('links').classList.toggle('visible',openMark)
 el('toggleLinks').setAttribute('aria-pressed',openMark)
}
el('index').onclick=e=>{if(e.target.closest('a')&&narrow())setOpen(false)}
el('query').oninput=e=>{
 filter=clean(e.target.value.trim());refreshIndex();mark()
 el('index').scrollTop=0
 if(copyMode())reading()
}
el('query').onkeydown=e=>{
 if(e.key==='Enter'){el('index').querySelector('a')?.click();e.preventDefault()}
 if(e.key==='Escape'){el('query').value='';el('query').dispatchEvent(new Event('input'));el('query').blur()}
}
el('screen').onclick=async()=>{
 try{
  if(document.fullscreenElement)await document.exitFullscreen()
  else await document.documentElement.requestFullscreen()
 }catch{setOpen(false);magnify(0)}
}
document.addEventListener('keydown',e=>{
 if(e.target.matches('input,select,textarea'))return
 if(e.key==='ArrowLeft'||e.key==='PageUp')go(num-1)
 else if(e.key==='ArrowRight'||e.key==='PageDown')go(num+1)
 else if(e.key==='/')el('find').click()
 else if(e.key==='Escape')setOpen(false)
 else if(e.key==='+'||e.key==='=')magnify(1.3)
 else if(e.key==='-')magnify(1/1.3)
 else if(e.key==='0')magnify(0)
 else if(e.key==='Home')go(1)
 else if(e.key==='End')go(R[book].length)
 else return
 e.preventDefault()
})
let down=null
el('scroll').addEventListener('touchstart',e=>{down=e.touches.length===1?e.touches[0]:null},{passive:true})
el('scroll').addEventListener('touchend',e=>{
 if(!down||zoom>1||wide||copyMode()||e.changedTouches.length!==1)return
 const dx=e.changedTouches[0].clientX-down.clientX,dy=e.changedTouches[0].clientY-down.clientY
 if(Math.abs(dx)>80&&Math.abs(dx)>Math.abs(dy)*1.5)go(num+(dx>0?-1:1))
 down=null
},{passive:true})
window.addEventListener('resize',resize)
window.addEventListener('hashchange',show)
show()
setOpen(!narrow())
if(window.innerWidth<=550&&book==='handbook')setText(true)
