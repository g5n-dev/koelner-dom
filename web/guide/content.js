// Hand drawn icon set.
const icons={
 left:"M14.5 5 7.5 12l7 7",right:"M9 5l7 7-7 7",previous:"M5 5v14m14-14L9 12l10 7Z",next:"M19 5v14M5 5l10 7-10 7Z",
 play:"M6 4 19 12 6 20Z",pause:"M7 5v14m10-14v14",x:"M5 5l14 14M19 5 5 19",
 search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6.5 6.5",
 help:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM9 9a3 3 0 1 1 4.3 2.7Q12 12.3 12 14m0 3v.2",
 library:"M12 5Q9 2 2 4v15q7-2 10 1 4-3 10-1V4q-7-2-10 1v15",
 cube:"M2.6 6.8 12 1.6l9.4 5.2v10.4L12 22.4l-9.4-5.2ZM3 7l9 5 9-5m-9 5v10",
 still:"M3 3h18v18H3V3ZM3 17l6-7 4 5 2.8-3.1L21 18M17 7a1.3 1.3 0 1 1-2.6 0 1.3 1.3 0 0 1 2.6 0Z",
 expand:"M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",shrink:"M9 3v6H3m12-6v6h6m0 6h-6v6M3 15h6v6",
 plus:"M12 4v16M4 12h16",minus:"M4 12h16",reset:"M4.2 11A8.3 8.3 0 1 1 7 18.3M4 4v7h6",
 fit:"M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5M8 8h8v8H8Z",
 clip:"M5 8V5l10-3 4 3v9M5 11v8l4 3 10-3v-2M2 9l7 5 13-4-5-4Zm7 9V14M5 5l4 3 10-3m-10 3v6",
 options:"M3 6h4m4 0h10M3 12h10m4 0h4M3 18h5m4 0h9M11 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm6 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm-5 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z",
 lens:"M3 8V4h5m8 0h5v4m0 8v4h-5m-8 0H3v-4m13-4a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z",
 projection:"M4 5l16-2v18L4 19Zm7 2h5v10h-5Zm-7 2h7m-7 6h7",
 link:"M4 20 19 5M6 5h13v13",down:"M5 9l7 7 7-7",
 arrow:"M3 12h18m-7-7 7 7-7 7",layers:"M2 7l10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
 list:"M8 5h13M8 12h13M8 19h13M3 5h.2m-.2 7h.2m-.2 7h.2",save:"M4 15v5h16v-5M12 3v13m-5-5 5 5 5-5",
 eye:"M2 12Q12-3 22 12 12 27 2 12Zm13 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
 loc:"M2 12h5m10 0h5M12 2v5m0 10v5m7-10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Z",
 lock:"M5 10h14v11H5Zm3 0V7a4 4 0 1 1 8 0v3m-4 4v3",
};
const icon=(k)=>`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65"><path d="${icons[k]||icons.right}"/></svg>`;
const el=id=>document.getElementById(id),selectAll=(s,r=document)=>[...r.querySelectorAll(s)],
 pad=(n,l=2)=>(''+n).padStart(l,'0'),fmt=n=>n.toLocaleString('en-US'),
 esc=s=>String(s).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;'),
 row=(s,c='')=>`<div class="row ${c}">${s}</div>`,wrap=s=>`<div class="wrap">${s}</div>`,
 action=(act,body,value='',opt='',title='')=>`<button data-act="${act}" data-v="${esc(value)}" class="${opt}" ${title?'title="'+esc(title)+'" aria-label="'+esc(title)+'"':''}>${body}</button>`,
 small=(text)=>`<p class="small">${text}</p>`,
 note=(h,s)=>`<div class="box"><span class="hint">${h}</span><p>${s}</p></div>`,
 psg=s=>`<p>${s}</p>`,
 line=(a,h,t,v)=>action(a,`<span>${h}</span><span>${t}</span>${icon('arrow')}`,v,'linkline'),
 badge=(a,b)=>`<div class="rubric"><i>${a}</i>${b}</div>`,
 fat=h=>`<h1 class="${h.length>=11?'long':''}">${h}</h1>`,
 table=pairs=>`<dl class="tabular">${pairs.map(([k,s])=>`<dt>${k}</dt><dd>${s}</dd>`).join('')}</dl>`,
 card=(h,s)=>`<div class="tail"><span class="hint">${h}</span>${s}</div>`,
 boxToggle=(act,vals,selected)=>`<div class="switch">${vals.map(([k,txt])=>action(act,txt,k,k===selected?'on':'')).join('')}</div>`,
 lineBreak='<div class="rule"></div>',seq=(prefix,n,wide=false)=>Array.from({length:n},(_,i)=>prefix+(wide?pad(i+1):i+1));
const pages={
 tour:{name:'全貌',title:'建筑巡览',keys:[...seq('A',9),...seq('B',9),...seq('E',3)],scene:'00'},
 history:{name:'营建史',title:'六章营建史',keys:D.years.map(r=>'H'+r.y),scene:'01'},
 steps:{name:'分步构建',title:'建模与装配',keys:seq('Q',26,true),scene:'02'},
 sections:{name:'剖面',title:'纵剖、平面与横切',keys:[...seq('C',3),...seq('D',2),...seq('T',5)],scene:'03'},
 dates:{name:'分期',title:'构件分期',keys:seq('P',4),scene:'10'},
 split:{name:'分解',title:'构造分解',keys:seq('X',5),scene:'11'},
 roofs:{name:'屋架与塔',title:'脊塔、屋架与交叉塔',keys:seq('R',18,true),scene:'13'},
 paper:{name:'图纸 F',title:'西立面图 F',keys:seq('F',3),scene:'06'}
};
const vol={cases:'18 个专题',compare:'同机位对照',photos:'图像',people:'总建筑师',bells:'钟组',methods:'建模原理',citations:'资料出处'};
const nowModels=D.sids[1].filter(i=>D.objects[i].p);
const analysisModels=nowModels.filter(i=>D.objects[i].d);
const ageSets=[0,1].map(m=>D.age.map((a,i)=>analysisModels.filter(id=>D.objects[id][m?'v':'u']===i)));
const expSets=D.enames.map((a,i)=>analysisModels.filter(id=>D.objects[id].e===i));
const aboutStages=['场地、基台与柱列','从围护到高窗','拱、扶壁与屋顶','西端双塔与陈设'];
const labels={A:'建筑',B:'堂内与陈设',E:'登塔与石雕',T:'横向切片',C:'纵向切片',D:'平面',P:'建筑分期',X:'构造分解',F:'立面图',R:'屋架与交叉塔'};
const compareRows=[
 ['K1','北横厅·战时与重开',[1939,1943,1945,1948,1956],0,2,'损毁的高拱留下空洞。改选 1948 与 1956，看临时天花怎样退出。'],
 ['K2','幸存的横拱',[1943,1945,1956],1,2,'比较同一片高窗上方的横拱。拱壳消失后，一道横拱还留在两侧柱束之间。'],
 ['K3','临时顶与管风琴',[1948,1956],0,1,'屋面下方的临时天花缩小了空间。1956 年长堂重开，礼仪与听觉环境也随之改变。'],
 ['K4','唱诗班西端的临时墙',[1322,1449,1863],1,2,'从东端回看。长堂和横厅尚未完成时，临时山墙将唱诗班围合起来。'],
 ['K5','轴线小堂的圣龛',[1322,1690,1864,1889],1,2,'拖动中线看金龛迁走后仍留在原位的外罩。再选择 1889 年，看外罩移除后留下的空位。'],
 ['K6','临时墙的上部壁画',[1322,1449,1863],1,2,'十九世纪高拱合拢，临时墙拆除。图案据相关资料重新设计，保留壁画原位关系。']
];
const specialTimes=[
 [2397,'K6','1863 年拆墙前'],[2398,'K6','拆墙后'],[2816,'H1880','1883 年换架前'],[2817,'H1880','换架后'],[3789,'B6','1965 年取下星'],[3797,'B6','1966 年安回星'],[4497,'B6','克拉拉钟归来前'],[4498,'B6','2023 年归来']
];
const tipAbout='模型依据公开尺寸、平面、历史图版与文字进行建筑推演。空间关系和构件年代用于研究与演示。遗存、工地、装饰、彩窗、雕像和局部战损经过重构，不能据此推定精确原状或施工尺寸。';
const idYear=y=>D.years.findIndex(r=>r.y===+y);
const caption=k=>D.cams[k]?.name||k;
const linkSet=(ks)=>ks.map(k=>{const [n,url]=D.sources[k];return `<a target="_blank" rel="noopener noreferrer" href="${esc(url)}"><code>${k}</code>${esc(n)} ↗</a>`}).join('');
const references=(ks)=>`<details><summary>资料出处 · ${ks.length} 条</summary><div class="reftext">${linkSet(ks)}</div>${small('点击原文链接时需要联网。')}</details>`;
const yrLink=y=>line('year',y,D.years[idYear(y)].marker,y);
const topicLink=n=>line('topic','№ '+pad(n),D.cases[n-1].title,n-1);
const facts=list=>`<dl class="facts">${list.map(([n,v,u])=>`<div><dd><b>${n}${u?'<small>'+u+'</small>':''}</b></dd><dt>${v}</dt></div>`).join('')}</dl>`;
const ft=frame=>`<span class="mono">${pad(frame,4)}</span>`;
const stdNav=s=>`<div class="wrap">${s}</div>`;
const klist=(keys)=>stdNav(keys.map(k=>action('key',k+' '+shortCaption(k),k,'flexbtn')).join(''));
function shortCaption(k){return caption(k).replace(/^西南 · |^.+? · (?=屋架)/,'').replace('图纸全览','图纸').replace('构件分期','分期').slice(0,10)}
function objText(id){const o=D.objects[id];return D.objects[o.src]||o}
function ruler(n){return n<.11?(n*1000).toFixed(0)+' mm':n<1?(n*100).toFixed(1)+' cm':Number(n.toFixed(2))+' m'}
function vYear(f){return V.min(Math.round((f-1)/96),0,47)}
function panelNotes(k){
 const item=D.notes[k],num=+k.slice(1),g=k[0];
 let h=caption(k),title=h;
 if(k==='A1')title='西南全景';
 let head=badge(k,item.r)+fat(title);
 if(k==='A1')head+=facts([['144.58','全长','m'],['86.25','横厅宽','m'],['157.22','南塔高','m']]);
 if(k==='A2')head+=facts([['157.18','北塔','m'],['157.22','南塔','m'],['4','高差','cm']]);
 if(k==='A6')head+=facts([['43.35','中殿净高','m'],['19.80','侧廊净高','m']]);
 let tail='';
 if(g==='F'){
    head+=`<div style="margin:0 0 17px">${boxToggle('paper',[[1,'北塔一片'],[2,'两片重聚']],state.paper)}</div>`;
    tail+=line('key','A2','正面看两座塔','A2');
 }
 if(k==='A1')tail+=`<div class="tail">${action('year',icon('play')+' 从公元 313 年读起',313,'wide')}${line('year','1248','从哥特式教堂奠基读起',1248)}${line('key','T1','切开长堂，看五廊结构','T1')}</div>`;
 if(k==='B5'||k==='R14')tail+=line('volume','12','十二口钟的铸造与位置','bells');
 if(k==='B6'||k==='T2')tail+=line('key','R07','拆看交叉塔铁架','R07');
 if(k==='A3')tail+=line('key','D1','从平面看七座小堂','D1');
 if(k==='A5')tail+=line('key','E1','从里面看石冠','E1');
 if(k==='A6')tail+=line('comparison','K4','拆墙前后对照',3);
 if(k==='B2')tail+=line('comparison','K5','比较圣龛与外罩',4);
 if(k==='A7')tail+=line('key','T1','对照长堂横剖','T1');
 if(k==='A8')tail+=line('key','B7','从堂内看南窗','B7');
 if(k==='D1')tail+=line('key','A9','对照屋面俯视','A9');
 if(k==='R06')tail+=`<div class="tail">${action('special','2816 帧 · 木架',2,'flexbtn')} ${action('special','2817 帧 · 铁架',3,'flexbtn')}</div>`;
 const j=g==='R'?['13',1+72*(num-1)]:g==='T'?['12',1+96*(num-1)]:g==='F'?['06',state.paper===1?1:73]:[g==='C'?'03':g==='D'?'04':'00',1];
 tail+=`<div class="tail">${item.y&&k!=='A1'?yrLink(item.y):''}${item.study?topicLink(item.study):''}${references(item.refs)}</div>`;
 if(k==='A1')tail+='<div style="height:14px"></div>'+small(tipAbout);
 return head+psg(item.a)+note('观察',item.b)+tail+sceneLink(j[0],j[1],k);
}
function sceneLink(scene,f,k){return `<div class="tail"><p class="small">Blender　场景 ${scene}　·　${k}　·　第 ${fmt(f)} 帧</p></div>`}
function panelDate(){
 let f=state.frame,r=D.years[state.idx],c=D.parts[r.part];
 let cam=curCam(),near=cam.startsWith('J');
 let head=badge('0'+(r.part+1),c[1])+`<div class="bigdate">${r.y}<span>${r.when.startsWith(r.y+' 年')?r.when.slice(String(r.y).length).trim():'定位年 · '+r.when}</span></div>`+fat(r.title);
 const compare={1322:3,1449:5,1690:4,1863:3,1864:4,1889:4,1939:0,1943:1,1945:1,1948:2,1956:2}[r.y];
 let aux='';
 const special=specialTimes.findIndex(d=>d[0]===f);
 if(special!==-1){
   const first=special&~1;
   const titles=['长堂与东端贯通','1883 · 东端木架改铁','星的修整与复位','交叉塔 · 克拉拉钟'];
   aux+=card(titles[first/2],wrap(specialTimes.slice(first,first+2).map(([a,c,h],i)=>action('special',h,first+i,'flexbtn'+(a===f?' on':''))).join('')));
 }
 if(state.fine)aux+=small('逐帧模式显示原工程的显隐和总览相机。标题和正文取最近的年代标记。');
 if(f!==r.frame&&!state.fine)aux+=note('当前第 '+f+' 帧',`${cam.startsWith('K')?'已切换到专用观察机位。':''}此处位于年代标记之间，正文说明最近的标记。本站采用非等时年表，不能将每一帧直接换算为日历日期。`);
 if(compare!==undefined)aux+=line('comparison',compareRows[compare][0],'拖动比较 · '+compareRows[compare][1],compare);
 if([1816,1842,1880].includes(r.y))aux+=line('key','F1','打开西立面图 F','F1');
 if([1860,1880,1889].includes(r.y))aux+=line('key','R04','比较唱诗班三代屋架','R04');
 let v=D.cases.filter(x=>x.year===r.y).map(x=>topicLink(x.n)).join('');
 let b=psg(r.a)+psg(r.b)+note('在模型里看',r.look)+small(r.note);
 let seek=`<details><summary>按原工程帧号定位</summary>${small('场景 01 与 07 共用 4,561 帧。输入任意帧号，或跳到下列变化的前后。')}<form id="seek" class="row"><input aria-label="帧号" type="number" min="1" max="4561" value="${f}" required style="width:108px;padding:6px"><button class="flexbtn" type="submit">前往</button></form><div style="height:12px"></div>${wrap(specialTimes.map(([a,s,h],i)=>action('special',h,i,'flexbtn')).join(''))}</details>`;
 return head+aux+b+v+seek+references(r.refs)+sceneLink(near?'07':'01',f,cam.startsWith('H')?'H0':cam);
}
function panelStep(){
 const z=D.craft[state.idx],n=z.n;
 let h=badge('STEP '+pad(n),aboutStages[n<=4?0:n<=11?1:n<=18?2:3])+fat(z.title);
 const selected=boxToggle('focusstep',[[0,'累积'],[1,'标出本步'],[2,'只看本步']],state.stepMode);
 return h+(state.fine?small('逐帧模式显示当下已就位的构件。正文与数量取最近的完整工序。'):'')+facts([[fmt(z.nobj),'本步物体'],[fmt(z.nf),'本步面数'],[fmt(z.frame),'就位帧']])+selected+
 `<div style="margin-top:18px">${psg(z.action)}</div>`+note('检查 · '+z.why,z.check)+
 action('stepItems',icon('list')+' 查看本步的构件',n,'wide outline')+
 card('源脚本 · Koelner_Dom.py',`<div class="monolist">${z.func.map((fn,j)=>esc(fn)+'()　L'+z.ln[j]).join('<br>')}</div>`)+
 table([['进入模型',z.first===z.last?'第 '+z.first+' 帧':'第 '+z.first+' 至 '+z.last+' 帧'],['镜头场景 09','第 '+z.film.join(' 至 ')+' 帧']])+
 small('这是当代模型的装配次序。真实工程跨越多个世纪，停建、拆除与复建请查「营建史」。')+
 line('volume','07','建模原理与重建方法','methods')+(idYear(z.year)>=0?yrLink(z.year):'')+
 sceneLink('02',state.fine?state.frame:z.frame,'B0');
}
function panelAge(k){
 const m=state.phase;
 let ids=ageSets[m],list=D.age.map((a,i)=>action('agepick',`<i style="background:#${a[3]}"></i><span>${a[1]}<br><small>${a[2]}</small></span><b>${fmt(ids[i].length)}</b>`,i,state.agepick===i?'on':'')).join('');
 return badge(k,'1,480 个建筑与陈设物体')+fat('同一座堂的六种年代')+
 boxToggle('phase',[[0,'首次出现'],[1,'最近一次出现']],m)+
 `<div class="ageitems">${list}</div>`+small('点按色组单独查看，再点一次恢复全体。右侧为物体数量。')+
 note('怎样读两张分期图','选择高窗，比较它首次安装和战后重新放回的时间。两种颜色都指向同一件模型物体。')+
 psg('一件模型物体可以包含多块石材，也可能是后加的钟或座席。数量和着色都不能折算成原石保存率。')+line('key','P4','对照复建后的高拱','P4')+sceneLink('10',m?97:1,k);
}
function panelSplit(k){
 let list=D.enames.map((g,i)=>action('grouppick',`<b>${pad(i+1)}</b><span>${g}</span><b>${expSets[i].length}</b>`,i,i===state.group?'on':'')).join('');
 return badge(k,'35 个构造组')+fat(caption(k))+
 `<div style="margin:0 0 16px">${boxToggle('index',pages.split.keys.map((x,i)=>[i,x]),state.idx)}</div>`+
 psg('拖动下方滑杆，把屋面、铁架、拱壳和石墙逐层拉开。正殿两边的飞拱分向南北，西塔向西移出，放射小堂朝东展开。')+
 small('分离距离用于说明层次。这里的运动路径不表示历史施工次序。')+
 `<div style="margin:13px 0">${wrap([1,43,93,139,183,239].map(x=>action('splitframe',x===1?'合拢':x===239?'展开':'第 '+x+' 帧',x,'flexbtn')).join(''))}</div>`+
 card('点击组名单独查看',`<div class="grouplist">${list}</div>`)+sceneLink('11',state.split,k);
}
function mainText(){
 let c=curCam();
 return state.mode==='history'?panelDate():state.mode==='steps'?panelStep():state.mode==='dates'?panelAge(c):state.mode==='split'?panelSplit(c):panelNotes(c);
}
