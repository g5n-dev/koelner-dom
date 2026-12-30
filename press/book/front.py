from book.kit import *
@draws('cover')
def cover(p,_):
 p.start(True)
 p.frame('@ride_night',454,0,744,Hh,'cover',.35,.49)
 p.line(62,52,62,712,FAWN,.81)
 p.star(104,86,27,BRASS,.96)
 p.text(154,95,'KÖLNER DOM','GB',27.85,FROST,s=4.3)
 p.text(102,204,'莱 茵 河 畔    /    科 隆','NB',13.11,SOFT,s=1.69)
 p.text(95,304,'科隆大教堂','SB',75.3,FROST,s=3.35)
 p.text(101,360,'营建史与 Blender 建模手册','SL',24.1,CREAM,s=1.5)
 p.line(101,410,404,410,DLINE,.93)
 p.text(98,482,'313','G',63,BRASS,s=.52)
 p.line(199,463,254,463,BRASS,1.53)
 p.text(272,482,'2026','G',63,BRASS,s=1.03)
 p.text(102,527,'BAUGESCHICHTE  /  KONSTRUKTION','M',12.05,SOFT,s=1.57)
 p.text(102,675,'建筑研究与数字重建','NB',14.12,FROST,s=1.72)
 p.text(102,708,'中文版    ·    '+str(len(keys))+' 页','NM',12.97,SOFT,s=.74)
 p.arrow(352,702,48,BRASS)
 p.text(420,708,'目录','NM',13.74,BRASS,s=.81)
 p.go('index',0,0,W,Hh)
@draws('preface')
def preface(p,_):
 p.start()
 p.frame('k6_1449',0,0,516,Hh,'cover',.53,.5,goto='K6')
 x=560
 p.htag(x,66,'1322  /  1863','序')
 p.text(x,145,'一面存在了','S',43,INK,s=1.3)
 p.text(x,210,'五百年的墙','S',43,INK,s=1.3)
 lines=[
 '想象站在十四世纪科隆大教堂的唱诗班里，背对高祭坛，朝今天的双塔方向望去。目光很快就停住了。前面有一面墙。',
 '1322 年，东端已能举行礼仪，未完的工地被隔在墙外。后来，人们在墙的上部画上基督、彼得与保罗。几代工匠和朝圣者都曾在这幅画下抬头。',
 '直到 1863 年，长堂高拱才合拢。墙被拆了。今天站在这里，能顺着中殿一直望到西面。从前几百年里天天可见的那幅画，也随着空间的贯通消失了。',
 '本书从这面墙开始。想知道一座教堂怎样建成，除了看它留下什么，也得追问建造过程中撤走了什么。']
 p.line(x,247,R,247,RUST,1.15)
 p.stack(x,288,R-x,lines,'SL',16.32,INK,27.86,13.3,613)
 p.chip('K6',x,658,R-x,'在同一位置看三次',prefix='K6',size=14.55)
 p.line(x,696,R,696,THIN,.57)
 p.text(x,731,'左图为壁画原位推演   /   参阅 L、H','N',12.18,MUTE,s=.28)
 p.go(REF['L'],x,706,241,34)
 p.text(R,735,'002','GB',23,INK,'r')
 p.go('index',941,705,90,38)
@draws('index')
def index(p,_):
 p.header('总目录','阅读入口','点击标题或页码跳转。普通页右上角可返回目录，右下角翻页。正文下方的文献代号通往资料索引。')
 p.line(X,177,R,177,RUST,.86)
 p.text(X,223,'沿年代读','S',23.3,INK)
 p.text(575,223,'跟着模型做','S',23.3,INK)
 p.line(539,204,539,673,THIN,.61)
 for i,ent in enumerate(SC):
    x=X;y=269+58*i;t=ch(i+1);n,title,span,tag=ent;w=450
    p.text(x,y,n,'M',14.8,RUST)
    p.text(x+48,y,title,'NM',16.76,INK,s=.5,w=223)
    p.text(x+293,y,span,'GB',17.4,MUTE)
    p.text(x+w,y,pageof(t),'M',14.8,TEAL,'r')
    p.line(x,y+18,x+w,y+18,THIN,.56)
    p.go(t,x-2,y-22,w+7,40)
 for x,k,t in [(X,'tracks','18 篇建筑专题'),(296,'tracksb','15 篇史料考证')]:p.chip(k,x,634,204,t,size=13.2)
 p.chip('chron',X,675,450,'时间总览与模型年份',size=14.0)
 for i,(k,rows)in enumerate([('tour',[('floormap','带着平面逛教堂'),('phase','构件分期'),('expand','构造分解')]),('build',[('q01','第一步至第二十六步'),('order','装配读法')]),('methods',[('m02','尖拱'),('m03','拱壳'),('m04','塔冠'),('m06','时间线')]),('archive',[('launch','重建'),('stage','提取'),('movies','影片'),('gloss0','术语'),('refs','文献')])]):
    a=575;y=269+i*88
    p.text(a,y,plan[k]['sec'],'M',14.8,RUST)
    p.text(a+48,y,plan[k]['title'].split('    ')[1],'NM',16.76,INK,s=.49)
    p.text(R,y,pageof(k),'M',14.8,TEAL,'r')
    p.go(k,a,y-21,R-a,28)
    for kl,tx in rows:
        l=p.text(a,y+31,tx,'N',12.85,TEAL,s=.18)
        p.go(kl,a,y+11,l+3,24)
        a+=l+29
    p.line(575,y+48,R,y+48,THIN,.56)
 p.chip('read',575,634,455,'怎样查找场景和帧号',size=14.0)
 p.chip('limits',575,675,455,'史料、模型与推演的边界',size=14.0)
 p.foot(label='科隆大教堂   /   营建史与 Blender 建模手册',extra='共 '+str(len(plan))+' 页')
@draws('read')
def read(p,_):
 p.header('从模型进入历史','阅读方法','从同一件构件出发，可以问它何时出现、安装在哪里、如何成形，或今天该怎样修护。')
 a=[
 ('01 + 07','查一个年代','在场景 01 输入某页右上角的帧号，看当时整座建筑的状态。切到 07，输入同一帧号，从近处看墙、塔或工地。有专用镜头的页面标出 J 和年份。','H1322','从第 1057 帧进入 1322 年'),
 ('02','跟做一个步骤','每一工序有累计图和新增构件图。先在 02 拖到对应节点，观察它和上一步的关系。要单独修改，请用阶段提取器导出这一步。','q14','第 14 步的铁屋架'),
 ('00 + 03—06','从表面看到内部','机位代号对应对象名的开头。用大纲视图查找相机，选中后将鼠标移到三维视图，按 Ctrl 加小键盘 0，或从视图菜单设置活动相机。','tour','从 52 个角度读建筑'),
 ('08—13','读影片、剖面和年代','08、09 是剪辑好的镜头时间线。10、11 显示不同时期与分解关系。12 切过两塔和横厅，13 依次展示木架、铁架和交叉塔的细节。','scenes1','查场景帧段与用途')]
 for i,(lab,title,t,k,u)in enumerate(a):
    x=X+(i%2)*510;y=186+249*(i//2)
    p.line(x,y,x+470,y,RUST,.89)
    p.text(x,y+31,lab,'M',13.3,RUST,s=.46)
    p.text(x,y+72,title,'S',22.5,INK,s=.88)
    p.lines(x,y+107,470,t,'N',14.35,INK,23.66,limit=4)
    p.chip(k,x,y+211,470,u,size=13.36)
 p.foot(label='在有拍摄切换的场景中，拖动时间轴会回到该帧的摄影机。',extra='工程   3.1')
@draws('limits')
def limits(p,_):
 p.start(True);p.head('版本说明')
 p.frame('@crossnew_night',735,82,254,597,'contain')
 p.text(X,124,'哪些细节可以确定','S',34.6,FROST,s=.75)
 arr=[
 ('可核实的尺寸','公开资料给出总长、横厅宽度、塔高和拱顶高度。模型按米设置，定位以这些数值和公开平面为依据。小比例图纸有取整与读图误差。'),
 ('可核实的事件','奠基、祝圣、典礼、迁移与修护有文献记录。史料有分歧时保留约年或并列说法。年号是观察点，精确日期以正文和原始文献为准。'),
 ('由资料推演的形体','早期教堂、旧堂遗存、脚手架、木吊机、局部战损与临时封墙依据现有线索复原。石雕、人物、窗画和纹饰用新绘图案与独立造型表达。'),
 ('供观察的处理','剖面填色、分解位移、摄影补光、材质老化和展台都服务于观察。城市周边只保留简单参照。模型不具备测绘精度，也没有进行结构安全验算。')]
 for i,(title,body)in enumerate(arr):
    y=162+i*125
    p.line(X,y,674,y,DLINE,.71)
    p.text(X,y+31,suff(i+1),'M',13.85,BRASS)
    p.text(X+48,y+31,title,'S',17.68,BRASS)
    p.lines(X+48,y+65,576,body,'N',14.23,FROST,23,limit=3)
 p.foot('P D H A',label='全部资料与出处   '+pageof('refs'),target='refs',extra='交叉塔   /   今貌')
@draws('chrono')
def chrono(p,_):
 p.header('时间的真实长度','年代总览','横向距离按年数成比例。上图看全程，中图放大哥特式主体的 632 年，下图展开落成之后的修护史。')
 p.line(X,174,R,174,THIN,.69)
 def axis(y,lo,hi,bars,marks,cap):
    xmin=62;w=953
    f=lambda v: xmin+w*(v-lo)/(hi-lo)
    p.text(X,y-67,cap,'S',18.1,INK,s=.51)
    p.text(R,y-68,str(lo)+' — '+str(hi),'M',13.67,RUST,'r',s=.23)
    for a,b,lab,col in bars:
        xa=f(a);b=f(b)-xa
        p.rect(xa,y-36,b,34,col)
        if lab:p.text(xa+b/2,y-13,lab,'NM',13.2,PURE,'c',s=.6,w=b-12)
    for r in years:
        if lo<=r['y']<=hi:
            a=f(r['y']);p.line(a,y+1,a,y+8,TEAL,.75)
    for a,dx in marks:
        x=f(a);p.line(x,y-42,x,y+13,INK,.67)
        p.text(x+dx,y+33,str(a),'M',12.78,INK,'c',s=.05)
        if a in H:p.go(hn(a),x+dx-20,y+14,40,26)
 axis(278,313,2026,[(313,873,'早期聚落与教堂',BLUE),(873,1248,'旧主教座堂',TEAL),(1248,1880,'哥特式营建期',RUST),(1880,2026,'修护期',INK)],[(313,0),(873,0),(1248,0),(1880,0),(2026,0)],'从主教见载到今天')
 axis(420,1248,1880,[(1248,1322,'东端',RUST),(1322,1525,'长堂、横厅与塔脚',TEAL),(1525,1842,'长期停建、维护与修复准备',BLUE),(1842,1880,'续建',INK)],[(1248,0),(1322,0),(1525,0),(1842,0),(1880,0)],'从奠基到庆典')
 axis(562,1880,2026,[(1880,1939,'完成陈设与常态修护',INK),(1939,1945,'',RUST),(1945,1956,'重建',BLUE),(1956,2026,'开放、修护与城市保护',TEAL)],[(1880,0),(1939,-3),(1945,3),(1956,0),(1996,0),(2026,0)],'庆典之后')
 p.lines(X,642,970,'细刻线是 48 个模型观察点。为便于逐一观看，场景 01 将相邻节点统一隔开 96 帧，首个节点在第 1 帧。图中 1525 为近似分界。东端早于 1322 年分段启用，修护也贯穿始终。','N',14.1,MUTE,23.4,limit=3)
 p.foot('H C L09 L12',label='停工究竟是哪一年   '+pageof('l05'),target='l05')
@draws('subjects')
def subjects(p,group):
 soc=group=='soc'
 items=essays if soc else studies.cases
 p.header('城市与档案' if soc else '建筑与工匠','专题索引  '+('02' if soc else '01'),'点击篇名跳到正文。专题分布在六个年代章节之间，右侧页码与本书页脚一致。')
 switch='tracks' if soc else 'tracksb'
 p.chip(switch,756,110,274,('建筑与工匠' if soc else '城市与档案'),size=14.2)
 for j in range(2):
    x=X+508*j
    p.line(x,182,x+472,182,RUST,.85)
    for i,c in enumerate(items[j*9:(j+1)*9]):
        y=217+53*i;ix=c['n'];target=ln(ix) if soc else sn(ix)
        p.text(x,y,suff(ix),'M',13.2,RUST)
        p.text(x+40,y,c['topic' if soc else 'rubric'],'NM',12.58,MUTE,s=.29,w=109,minimum=.62)
        p.text(x+164,y,c['title'],'NM',14.51,INK,w=251)
        p.text(x+472,y,pageof(target),'M',14.1,TEAL,'r')
        p.go(target,x-1,y-22,477,39)
        p.line(x,y+16,x+472,y+16,THIN,.44)
 if soc:
    for i,(k,t)in enumerate([('masters','查阅历任总匠与总建筑师'),('bells','查阅钟组名录'),('refs','按代号查找全部文献')]):
        p.chip(k,558,535+53*i,472,t,size=14.8)
 p.foot(label='按年份阅读   /   从第一章开始   '+pageof('c1'),target='c1',extra=str(len(items))+' 篇')
