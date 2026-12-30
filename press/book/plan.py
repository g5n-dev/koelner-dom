from pathlib import Path
import json, re
import catalog,craft,method,studies,tournotes
from backstory import essays,sources
from edition import meta
D=meta('scenes')
scenes=D['scenes']
years=catalog.records
H={r['y']:r for r in years}
SC=catalog.parts
K={
1:('北横厅的五个时刻',[1939,1943,1945,1948,1956],1945,'看拱心下的横肋。1943 年与 1945 年，拱壳大面积消失。1948 年先装低天花，待高处修好，视线才重新抵达拱心。','H W W3 W4 W5'),
2:('最后一道横拱',[1943,1945,1956],1956,'看同一片高窗上方的弧线。横拱还留在两侧柱束之间，原本与它相接的石拱壳却已消失。1956 年的观察点里，拱壳再次封闭。','W5 W3 W'),
3:('低天花下的管风琴',[1948,1956],1956,'从相同高度仰望。临时天花缩小了空间，管风琴要适应较低的顶。1956 年长堂重新开放，整个空间的声学条件也跟着改变。','W3 W4 Or'),
4:('从东侧看临时墙',[1322,1449,1863],1863,'高唱诗班先行启用，西边用临时山墙隔开。十四世纪后期，墙上有了壁画。1863 年长堂高拱完工，临时墙随即拆除。','L H C'),
5:('圣龛与外罩的去留',[1322,1690,1864,1889],1889,'先看铁栅，再看巴洛克外罩。1864 年圣龛被迁走，外罩仍留在原地。1889 年移除外罩后，轴线小堂才又露出深处的墙面。','T T2 T3 Sk'),
6:('隔墙上部的壁画',[1322,1449,1863],1863,'第二幅图中的基督与两位圣徒按文字和留存资料重新构图。到第三幅图，机位和高度未改，视线却可以越过原来的墙面。','L H')
}
various=['北塔与钟室','西门与石塔','长堂与横厅','东端与圣物','维护与工匠']
tourgroups=[
 ('入口上方的双塔',['A1','A2']),
 ('从屋顶读平面',['A3','A9']),
 ('彼得门的进深',['A4','B9']),
 ('轴线上两处祭坛',['A6','B8']),
 ('唱诗班里的两件珍宝',['B1','B2']),
 ('十字架与管风琴',['B4','B3']),
 ('南窗的内外',['A8','B7']),
 ('雨水怎样离开墙面',['A7','E3']),
 ('塔内的钟与梯',['B5','E2']),
 ('进入镂空塔冠',['A5','E1']),
 ('从交叉塔上回望',['B6']),
 ('地坪以上三米多',['D1','D2']),
 ('纵切一座教堂',['C1']),
 ('高墙与拱顶背面',['C2','C3']),
 ('长堂与横厅的断面',['T1','T2']),
 ('切开两座西塔',['T3']),
 ('南塔内部的高度变化',['T4','T5']),
 ('图 F 的第一块残片',['F1','F2']),
 ('西立面图重新拼合',['F3']),
 ('两代木脊塔',['R01','R02']),
 ('截短的塔与最早的屋架',['R03','R04']),
 ('唱诗班改换屋架',['R05','R06']),
 ('铅板下的承重骨架',['R07','R08']),
 ('交叉部上空的轮廓变化',['R09','R10']),
 ('新覆层与天使像',['R11','R12']),
 ('小钟与螺梯',['R13','R14']),
 ('铁鞋与下部拉环',['R15','R16']),
 ('天使与伯利恒之星',['R17','R18'])]
VIEW={k:'v%02d'%(i+1)for i,(_,lst)in enumerate(tourgroups)for k in lst}
assert set(VIEW)==set(tournotes.tour)
si={}
for i in [0,3,4,6,10,11,12,13]:
 for nm in scenes[i]['cameras']:
    k=nm.split()[0];name=re.sub(r'^(现|·)\s*','',nm.split('·',1)[-1].strip())
    si[k]=(i,name)
def pic(k):return 'Z'+k[1:] if k[0]=='R' else k
def hn(year):return 'H'+str(year)
def kn(n):return 'K'+str(n)
def qn(n):return 'q%02d'%n
def sn(n):return 's%02d'%n
def ln(n):return 'l%02d'%n
def ch(n):return 'c%d'%n
def rn(n):return 'r%02d'%n
def tn(n):return 't%02d'%n
def mn(n):return 'm%02d'%n
def suff(n):return '%02d'%n
keylist=list(sources)
REF={k:'src%02d'%(i//10+1) for i,k in enumerate(keylist)}
plan={}
sec='';root='';rubric=''
def leaf(key,title,method,val=None,level=1,label=None):
    assert key not in plan,key
    plan[key]=dict(ix=len(plan)+1,title=title,method=method,data=val,level=level,sec=sec,root=root,rubric=rubric,label=label or title,key=key)
def part(key,n,r,title,method,val=None):
 global sec,root,rubric
 sec,root,rubric=n,key,r
 leaf(key,title,method,val,0)
part('start','00','导读','科隆大教堂','cover')
leaf('intro','一面存在了五百年的墙','preface')
leaf('index','总目录','index')
leaf('read','从模型进入历史','read')
leaf('limits','哪些细节可以确定','limits')
leaf('chron','时间的真实长度','chrono')
leaf('tracks','专题索引 · 建筑与工匠','subjects','tech')
leaf('tracksb','专题索引 · 城市与档案','subjects','soc')
for c,(code,title,period,tag) in enumerate(SC):
    n=c+1
    part(ch(n),code,title,code+'    '+title,'chapter',n)
    for r in years:
        if r['part']!=c:continue
        y=r['y']
        leaf(hn(y),str(y)+'    '+r['title'],'history',r,label=r['title'])
        for e in essays:
            if e['year']==y:
                leaf(ln(e['n']),'考证   '+e['title'],'interleave',e,2,e['title'])
        for z in studies.cases:
            if z['year']==y:
                leaf(sn(z['n']),'专题   '+z['title'],'study',z,2,z['title'])
        if y==1824:leaf('masters','历任总建筑师与总匠','masters')
        if y==1924:leaf('bells','十二口钟的尺寸与年代','bells')
        for j,item in K.items():
            if item[2]==y:leaf(kn(j),'同机位   '+item[0],'compare',j,2,item[0])
part('tour','07','建筑走读','07    建筑走读','tourindex')
leaf('axes','方向、尺寸与轴线','measure')
leaf('floormap','在柱列之间定位','map')
leaf('overlay','从旧堂望向新堂','overlay')
leaf('plans','三道墙与一条中轴线','plans')
leaf('levels','一座建筑的七个高度','levels',0)
leaf('levels2','双塔是怎样收细的','levels',1)
for j,t in enumerate(tourgroups):leaf('v%02d'%(j+1),t[0],'tour',j)
leaf('phase','构件分期与两种年代表达','phase',1)
leaf('phaseb','从高处辨认复建与换件','phase',2)
leaf('expand','一座建筑分成三十五组','expand',1)
leaf('expandb','检查构件分离方向','expand',2)
leaf('expandc','屋架、屋皮和拱顶','expand',3)
part('build','08','分步构建','08    二十六道建模工序','buildindex')
leaf('order','怎样跟着模型做一遍','order')
for w in craft.steps:
 j=w['n']
 leaf(qn(j),suff(j)+'   '+w['title'],'step',w,label=w['title'])
 leaf(tn(j),suff(j)+'   新增构件与操作细节','pieces',w,2,label=w['title']+' · 新增构件')
part('methods','09','形体与算法','09    形体与算法','methodindex')
for j,w in enumerate(method.lessons):leaf(mn(j+1),w[1],'lesson',j)
part('archive','10','工程与查证','10    工程与查证','archives')
for j in range(2):leaf('scenes'+str(j),'场景索引    '+['00—07','08—13'][j],'scenes',j)
leaf('actions','关键帧速查','bookmarks')
leaf('launch','从空白文件重建','launch')
leaf('stage','提取一份独立的阶段副本','stage')
leaf('test','核对尺度、数量和用材','test')
leaf('script','主程序与函数索引','main')
leaf('scriptb','工程中的构件数据','fields')
leaf('movies','两部影片与 Blender 分镜','movies')
for j in range(3):leaf('film%d'%j,'营建史镜头表    '+str(j+1),'movie',j)
leaf('film3','分步装配镜头表','movie',3)
for j in range(3):leaf('gloss%d'%j,'术语小辞典    '+str(j+1),'gloss',j)
leaf('refs','文献与原始资料','refs')
for i in range(0,len(sources),10):leaf(REF[keylist[i]],'资料   %02d — %02d'%(i+1,min(i+10,len(keylist))),'refslist',i,2)
leaf('colophon','版本与图像说明','colophon')
leaf('back','尾页','back')
keys=list(plan)
def pageof(k):return str(plan[k]['ix']).zfill(3)
for k in list(VIEW.values())+list(REF.values())+[ln(i)for i in range(1,16)]+[sn(i)for i in range(1,19)]+[hn(y)for y in H]+[kn(i)for i in K]:
 assert k in plan,k
BOOK_TITLE='科隆大教堂  ·  营建史与 Blender 建模手册'
