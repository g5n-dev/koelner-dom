from book.kit import *
chapterpics=['r05','r04','r06','r22','r23','r32']
# Fragments not represented by special cameras are paired with an orthographic study from the same model.
repls={313:('@first313_print','罗马城区段  ·  推演俯视'),873:('@area873_print','旧堂两端后殿  ·  屋面俯视'),1050:('@area1164_print','扩建后的五廊  ·  以 1164 年屋面作对照'),1248:('@epoch1248_print','旧堂西段与新基础  ·  南向投影'),1525:('r06','南塔吊机与临时低屋顶  ·  放大图'),1880:('@epoch1880_print','落成时的双塔与交叉塔  ·  南向投影'),1996:('@plan_print','今日低位切面  ·  对照钟楼、长堂与东端')}
@draws('chapter')
def chapter(p,n):
 code,title,period,tag=SC[n-1];rows=[r for r in years if r['part']==n-1]
 p.start(True)
 p.frame(chapterpics[n-1],555,0,525,Hh,'cover',(.41,.54,.18,.32,.55,.54)[n-1],.43)
 p.line(555,0,555,Hh,FAWN,.76)
 p.text(X,57,'KÖLNER DOM','GB',16,CREAM,s=2.12);p.text(500,56,'营 建 史','NB',12.4,SOFT,'r',s=1.45)
 p.line(X,75,500,75,DLINE,.8)
 p.text(X-2,155,code,'G',83,BRASS)
 p.text(500,153,period,'GB',26,SOFT,'r',s=1.12)
 p.text(X-2,221,title,'SB',41.8,FROST,s=2,w=465)
 p.lines(X,263,451,tag,'SL',16.5,SOFT,26,limit=2)
 p.line(X,317,500,317,DLINE,.8)
 p.text(X,345,'年代标记','NB',12.36,BRASS,s=1.21)
 p.text(500,345,'%02d   个观察点'%len(rows),'NM',12.04,SMOKE,'r')
 step=min(43,305/max(len(rows)-1,1))
 for i,t in enumerate(rows):
    row=380+step*i;k=hn(t['y'])
    p.text(X,row,str(t['y']),'M',14.88,BRASS)
    p.text(X+74,row-.5,t['title'],'NM',14.36,FROST,s=.13,w=318)
    p.text(500,row,pageof(k),'M',13.4,SOFT,'r')
    p.go(k,X-1,row-19,453,25)
 p.line(X,710,500,710,DLINE,.72)
 p.chip('index',X,740,145,'回总目录',size=12.5)
 p.text(500,741,pageof(p.key),'GB',22,CREAM,'r',s=.72)
 p.go(keys[p.number],439,718,66,33)
 p.go(hn(rows[0]['y']),555,0,525,Hh)
@draws('history')
def history(p,r):
 yr=r['y'];frame=r['frame']
 h='h'+str(yr);f='j'+str(yr)
 p.start();p.head('年代   '+suff(r['n'])+'  /  48')
 p.text(X-1,114,str(yr),'GB',66,RUST,s=.14)
 p.line(211,76,211,115,THIN,.77)
 p.text(235,109,r['title'],'S',30.25,INK,s=.72,w=536)
 p.text(R,87,r['when'],'NB',13.3,TEAL,'r',s=.25,w=221)
 p.text(R,111,'01   /   %04d   f'%frame,'M',12.65,MUTE,'r',s=.19)
 p.go('actions',822,94,210,24)
 yw=134;w=482;hi=352
 p.frame(h,X,yw,w,hi,'cover',.5,.45)
 if yr in repls:
    alt,caption=repls[yr]
    p.frame(alt,548,yw,w,hi,'contain' if alt.startswith('@') else 'cover',.5,.42)
    if alt.startswith('@'):p.rect(548,yw,w,hi,None,THIN,.51)
 else:
    caption=r['marker']
    p.frame(f,548,yw,w,hi,'cover',.5,.5)
 p.htag(X,511,'01','全貌    /    第 '+str(frame)+' 帧')
 p.htag(548,511,'B' if yr in repls else '07',caption if yr in repls else 'J'+str(yr)+'    /    '+caption,482)
 p.line(X,526,R,526,THIN,.53)
 textend=p.stack(X,554,554,[r['a'],r['b']],'SL',15.56,INK,24.7,5,694)
 p.line(627,543,627,691,THIN,.55)
 y=553
 for i,(lab,n)in enumerate([('观察',r['look']),('注记',r['note'])]):
    tagc=TEAL if i==0 else RUST
    p.text(650,y,lab,'NB',12.55,tagc,s=.54)
    y=p.lines(692,y,338,n,'N',13.44,INK if i==0 else MUTE,21.92)+11.13
 assert y-33<=697,(p.key,y)
 p.foot(r['refs'],label='第 '+suff(r['part']+1)+' 章    /    '+SC[r['part']][1],target=ch(r['part']+1),extra='时间总览   '+pageof('chron'))
 p.go('chron',730,719,123,30)
@draws('interleave')
def interleave(p,e):
 p.start(True)
 p.head('史料考证    /    '+suff(e['n']))
 w=416
 p.text(X,110,e['topic'],'S',24.6,BRASS,s=1.64)
 p.text(X,144,e['phrase'],'NM',13.8,SOFT,s=.51)
 p.frame(e['fig'],X-14,174,w+28,371,'contain')
 p.line(X,579,X+w,579,DLINE,.74)
 p.text(X,604,'图版','NB',12.3,BRASS,s=.42)
 p.lines(X+52,604,w-52,e['caption'],'N',13.2,SOFT,22.1,limit=4)
 x=514;u=516
 p.text(x,121,e['title'],'SB',32,FROST,s=.87,w=u)
 p.line(x,147,R,147,FAWN,.93)
 p.stack(x,186,u,e['lines'],'SL',16.3,FROST,27.88,13.21,555)
 p.line(x,579,R,579,DLINE,.74)
 for i,(n,c) in enumerate(e['call']):
    a=x+176*i
    if i:p.line(a-18,604,a-18,667,DLINE,.66)
    p.text(a,633,n,'G' if '²' not in n and '°' not in n else 'N',34.4 if ' ' not in n else 24.7,BRASS,w=151,minimum=.68)
    p.text(a,662,c,'NM',13,SOFT,s=.15,w=157)
 p.foot(e['refs'],label='全部考证   '+pageof('tracksb'),target='tracksb',extra='对读    '+str(e['year'])+'    '+pageof(hn(e['year'])))
 p.go(hn(e['year']),682,719,170,30)
@draws('study')
def study(p,w):
 p.header(w['title'],'建筑专题   '+suff(w['n']),right=w['meta'])
 pics=w['photos'];x=558
 # Cluster the photographs by their original proportions. Keep numbered captions outside the frames.
 if len(pics)==2:boxes=[(50,143,466,234),(50,422,466,234)]
 elif len(pics)==4:boxes=[(50+i%2*239,143+i//2*274,227,216)for i in range(4)]
 else:
    boxes=[(50,143,466,285),(50,484,227,165),(289,484,227,165)]
    if w['n'] in [7,10]:boxes=[(50,143,227,254),(289,143,227,254),(50,452,466,199)]
 for i,((key,desc),(a,b,width,height))in enumerate(zip(pics,boxes)):
    orig='R'+key[1:] if key.startswith('Z')else key
    target=VIEW.get(orig)
    if not target and key[0] in 'hj':target=hn(int(key[1:]))
    if not target and key.startswith('k'):target=kn(int(key[1]))
    if not target and key.startswith('t'):target=qn(int(key[1:]))
    pix=dims(im(key));ratio=pix[0]/pix[1]/(width/height)
    mode='cover' if .76<ratio<1.37 else 'contain'
    p.frame(key,a,b,width,height,mode,.5,.44,bg='#E9E5DC',goto=target)
    p.text(a,b+height+21,suff(i+1),'M',11.75,RUST)
    p.text(a+27,b+height+21,desc,'NM',12.12,INK,w=width-26,minimum=.67)
 p.line(536,144,536,680,THIN,.5)
 p.text(x,165,w['rubric'],'NB',13.9,TEAL,s=1.34)
 p.line(x,188,R,188,TEAL,1)
 p.stack(x,223,R-x,w['lines'],'SL',16.01,INK,26.32,13.63,545)
 p.line(x,570,R,570,THIN,.67)
 p.text(x,599,'观察方法','NB',12.4,RUST,s=1.24)
 p.lines(x,629,R-x,w['tip'],'N',14.17,MUTE,23.27,limit=3)
 p.foot(w['refs'],label='专题索引   '+pageof('tracks'),target='tracks',extra='对读    '+str(w['year'])+'    '+pageof(hn(w['year'])))
 p.go(hn(w['year']),686,719,170,30)
@draws('compare')
def compare(p,j):
 title,times,yr,info,ref=K[j]
 p.header(title,'同机位对照   '+suff(j),right='K'+str(j)+'    /    '+str(len(times))+' × 01',dark=True)
 def add(i,x,y,w,h,d=False):
    yr=times[i];src=f'k{j}_{yr}'
    p.frame(src,x,y,w,h,'cover',.5,.48,goto=hn(yr))
    p.text(x,y+h+24,str(yr),'GB',23,BRASS,s=.78)
    p.text(x+w,y+h+21,('第 '+str(H[yr]['frame'])+' 帧'),'NM',11.7,SOFT,'r')
 if len(times)<=3:
    w=480 if len(times)==2 else 316;gap=(980-len(times)*w)/(len(times)-1)
    h=w*.75;y=163 if len(times)==2 else 189
    for i in range(len(times)):add(i,X+(w+gap)*i,y,w,h)
    yy=581 if len(times)==2 else 509
    p.line(X,yy,R,yy,DLINE,.72);p.htag(X,yy+33,'01','固定摄影机')
    p.lines(306,yy+33,724,info,'SL',16.35,FROST,26.4,limit=3)
    if len(times)==3:
       p.text(306,yy+132,'在历史场景选择 '+kn(j)+'，依次输入各图下方的帧号。','NM',13.8,SOFT,s=.15)
 else:
    for i in range(len(times)):add(i,X+333*(i%3),145+(i//3)*283,314,225)
    x=716 if len(times)==5 else 383;u=R-x
    p.line(x,438,R,438,DLINE,.78)
    p.htag(x,465,'01','固定摄影机')
    p.lines(x,505,u,info,'SL',15.5,FROST,26.7,limit=5)
    p.lines(x,641,u,'在历史场景选择 '+kn(j)+'，依次输入各图下方的帧号。','NM',13.5,SOFT,21.9,limit=2)
 p.foot(ref,label='点击图像跳到对应年代',extra='机位    '+kn(j))
@draws('masters')
def masters(p,_):
 p.header('历任总建筑师与总匠','人物志','据营造工坊名录。中世纪常凭一份文书判断任职上下限，年份之间的空白仍予保留。')
 for i,(name,rr)in enumerate([('中世纪工坊',studies.masters[:9]),('十九世纪以来',studies.masters[9:])]):
    x=X+i*506
    p.text(x,199,name,'S',21.3,RUST,s=.81)
    p.line(x,216,x+474,216,RUST,.99)
    for j,(year,who)in enumerate(rr):
        yy=248+j*39
        p.text(x,yy,year,'NM',13.35,MUTE,w=185)
        p.text(x+194,yy,who,'NM',15.6,INK,w=279)
        p.line(x,yy+9,x+473,yy+9,THIN,.52)
 p.lines(X,638,PW,'中世纪的总匠负责设计和工地，经费另有人管理。1823 年阿勒特任职与 1824 年固定作坊建成，是两件相邻的事。1880 年双塔封顶时，在任的是理查德·福伊格特尔。','SL',15.5,INK,25.63,limit=3)
 p.foot('Ma Ge Y3 L09',label='对读    谁在管理这座工地   '+pageof(sn(2)),target=sn(2))
@draws('bells')
def bells(p,_):
 p.header('两座塔上的十二口钟','钟组档案','按现行座堂钟组名录的顺序排列。右侧线条的长度与实物钟口直径成正比。')
 for x,t,a in [(X,'位置','l'),(135,'名称','l'),(389,'铸造年代','l'),(599,'质量约数  /  kg','r'),(739,'直径  /  mm','r'),(834,'相对宽度','l')]:p.text(x,193,t,'NB',12.6,TEAL,a)
 p.line(X,205,R,205,TEAL,.88)
 for j,(nm,y,kg,diam)in enumerate(studies.bells):
    b=232+j*34.97
    t='南塔' if j==0 else '交叉塔' if j==8 else ''
    if j==8:p.line(X,b-25,R,b-25,RUST,1.06)
    p.text(X,b,t,'NB',14,RUST)
    p.text(135,b,nm,'NM',15,INK)
    p.text(389,b,y,'NM',14.4,MUTE)
    p.text(599,b,format(kg,','),'M',14.71,INK,'r')
    p.text(739,b,format(diam,','),'M',14.71,INK,'r')
    h=168*diam/3210
    p.rect(835,b-10,h,8.92,TEAL if j<8 else RUST)
    p.line(135,b+10.1,R,b+10.1,THIN,.42)
 p.lines(X,660,PW,'看 B5 机位里的圣彼得大钟，铭文年、铸造年和就位年各不相同。最后四口钟在交叉塔内，克拉拉钟 2023 年重新回到这组钟的行列。','SL',15.05,INK,23,limit=2)
 p.foot('Ks K Kb Kl',label='对读    最老的钟不一定最早就位   '+pageof(sn(11)),target=sn(11))
