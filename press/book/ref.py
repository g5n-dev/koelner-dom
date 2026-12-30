from book.tech import *
from edition import REGISTRY,SHOTS
HS,MS=json.loads(SHOTS.read_text(encoding='utf8'))
import urllib.parse
from collections import defaultdict
import csv
def rulehead(p,y,labels,l=X,r=R):
    p.line(l,y-21,r,y-21,p.accent,.88)
    for x,t,*opts in labels:p.text(x,y,t,'NB',12.36,p.silver,opts[0]if opts else 'l',s=.5)
    p.line(l,y+10,r,y+10,p.rule,.73)
@draws('archives')
def archives(p,_):
    p.start(True);p.head('检索与复现')
    p.text(X,118,'怎样找回一块石头','S',36.8,FROST,s=1.41)
    p.lines(X,160,465,'在构件索引里搜“十字花”，找到南塔与北塔两件。它们共用一份网格，北边那朵低了四厘米，封顶时也晚了两帧。', 'SL',16.1,SOFT,26.5)
    p.frame('!p23b',X,244,450,355,'contain',goto=tn(23))
    p.line(X,605,501,605,DLINE,.71)
    for j,(t,v)in enumerate([('南塔 · 顶端','157.22'),('北塔 · 顶端','157.18'),('高差','0.04')]):
        x=X+j*158
        p.text(x,629,t,'NM',12.6,SOFT,s=.14)
        end=p.text(x,660,v,'GB',23.43,BRASS)
        p.text(x+end+8,659,'m','M',12.26,SOFT)
    p.text(X,684,'北塔十字花俯视    /    装配第 23 步','NM',13.19,BRASS,s=.38)
    p.line(534,103,534,680,DLINE,.62)
    for j,(k,t,line) in enumerate([
       ('scenes0','选择场景','十四个场景的范围、入口和网格数量'),
       ('actions','查帧号','看一面隔墙消失，或一副屋架被换下'),
       ('launch','从零生成','运行脚本、保留阶段、核对物体与材质'),
       ('script','沿程序回溯','从顶层调用走到构件在六个场景中的名字'),
       ('movies','定位一个镜头','两部影片的时间码、帧号和相应图页'),
       ('gloss0','对照建筑术语','从拉丁十字平面到石匠的十字花'),
       ('refs','查看原文','九十五条来源与正文引用页'),
       ('colophon','版本与图像说明','复原尺度、图像制作和音轨')]):
        x=569;y=109+j*74.4
        p.line(x,y-22,R,y-22,DLINE,.64)
        p.text(x,y+5,suff(j+1),'M',13.64,BRASS)
        p.text(x+53,y+6,t,'S',18.86,FROST,s=.67)
        p.text(x+53,y+32,line,'N',13.6,SOFT,s=.14)
        p.text(R-20,y+5,pageof(k),'M',14,BRASS,'r')
        p.chevron(R-1,y,1,BRASS,4.8)
        p.go(k,x-1,y-17,R-x+4,60)
    p.foot(label='先看一例   /   两朵十字花的数据   '+pageof('scriptb'),target='scriptb',extra='10    工程与查证')
scene_names=[
 ('当前建筑','从 A1 看西南全景，A6 进入中殿。B、E 组转向陈设、登塔和雕刻。','tour'),
 ('历史','H0 看总体。切到 K 组，固定角度观察年代。起止帧覆盖 48 个节点。','chron'),
 ('分步装配','B0 看 26 组构件依次出现。最后一批在第 1801 帧已全部就位。','build'),
 ('纵向剖切','依次看 C1 全堂、C2 中殿与唱诗班、C3 屋架与拱顶。',VIEW['C1']),
 ('水平剖切','D1 正看平面。切到 D2 斜看中殿与两边侧廊的柱网。',VIEW['D1']),
 ('蓝调时刻','N1 从西南看建筑投光。影棚、灯位和天空为独立的布光方案。','back'),
 ('西立面图 F','画面中的墨线为新绘。看两片纸如何拼起中央大窗和两座塔。',VIEW['F1']),
 ('历史特写','物体与 01 共用，时间轴单独定位。标记会自动切到对应的机位。','K4'),
 ('镜头 · 营建史','55 个镜头。将历史状态、图纸与两套建筑布光接到一条时间线上。','film0'),
 ('镜头 · 分步装配','28 个镜头。第 183 帧可见辅助放样线、总长和横厅宽度。','film3'),
 ('分期着色','按一个构件第一次或最近一次进入历史场景的时间着色，两者可切换。','phase'),
 ('构造分解','按 35 个空物体分组控制位移。拉开后看 X5 屋架与高拱。','expand'),
 ('横向剖切与登塔','T1、T2、T3 向东看，T4、T5 向北看。每个机位持续 96 帧。',VIEW['T1']),
 ('屋架与交叉塔','从木脊塔到金属交叉塔。18 个机位每隔 72 帧切换一次。',VIEW['R01'])]
@draws('scenes')
def sc_list(p,j):
    ids=range(8*j,[8,14][j])
    p.header('场景索引','工程导航',['切换场景后，在时间轴的当前帧框输入数字。按数字键盘 0 进入或退出当前相机。','物件数只统计网格物体，包含该场景中随帧显隐的各批物件。每行右侧页码进入相应图页。'][j],['00 / 07','08 / 13'][j])
    rulehead(p,187,[(X,'编号'),(118,'场景'),(315,'帧范围'),(447,'物件','r'),(490,'内容与看法'),(R-13,'图页','r')])
    for h,i in enumerate(ids):
        y=230+h*61.5
        nm,txt,k=scene_names[i];sc=scenes[i]
        p.text(X,y+3,suff(i),'GB',22.5,RUST,s=.32)
        p.text(118,y+1,nm,'S',16.24,INK,s=.51)
        p.text(315,y,'1–'+str(sc['last']),'M',13.7,INK)
        p.text(447,y,format(sc['mesh_objects'],','),'M',13.7,MUTE,'r')
        raised=len(wrap(txt,449,'N',13.95))>1
        p.lines(490,y+1-(10 if raised else 0),449,txt,'N',13.95,INK,20.74,limit=2)
        p.text(R-18,y,pageof(k),'M',13.8,TEAL,'r')
        p.chevron(R-1,y-5,1,TEAL,3.66)
        p.go(k,X,y-28,PW+3,57)
        p.line(X,y+29,R,y+29,THIN,.53)
    if j:
       p.rect(X,589,PW,91,DEEP)
       p.text(X+21,620,'切换固定机位','NB',13.87,BRASS,s=.48)
       p.lines(X+178,618,763,'在大纲视图里搜索编号，选中相机，把指针放回三维视图，按 Ctrl 加数字键盘 0。无数字键盘时，在场景属性里改活动相机。带自动切镜的场景会在标记处再次换机。','N',14.52,FROST,24.46,limit=2)
    p.foot(label='内部文本    /    在 Scripting 工作区的文本编辑器中打开编号说明。',extra='关键帧    '+pageof('actions'))
    p.go('actions',703,716,148,31)
@draws('bookmarks')
def bookmarks(p,_):
    p.header('关键帧速查','工程导航','先按左侧编号选择场景，再输入帧号。每行可跳到相应图解。相邻历史标记相隔 96 帧，跨越的年数各不相同。','01 / 13')
    rulehead(p,184,[(X,'场景'),(148,'帧号'),(340,'观察点'),(603,'变化'),(R-15,'详见','r')])
    rows=[
       ('01 / 07','1057 · 1345','临时墙与壁画','K6 机位向西看，先有墙，后有画。','K6'),
       ('01 / 07','1441 · 2017','半截南塔','南塔上方有吊机，北塔仍然低矮。',hn(1525)),
       ('01 / 07','2397 → 2398','墙的最后一帧','回到 K6，看拱廊首次向西贯通。','K4'),
       ('01 / 07','2816 → 2817','1883 年的换架','同一段高唱诗班上方，木架换成铁架。',VIEW['R06']),
       ('01 / 07','3265 · 3361 · 3457','北横厅的战损','用 K1 对照战前保护和两次战损状态。','K1'),
       ('01 / 07','3553 · 3649','低天花与管风琴','用 K3 看临时天花退出，拱顶重现。','K3'),
       ('02','937 · 1225 · 1585','三个装配标记','看屋架、交叉塔与两朵十字花。','build'),
       ('06','1 → 73','西立面图 F','从北塔残片切到双片并列。',VIEW['F3']),
       ('10','1 → 97','首次与最近出现','P4 对照北横厅几片战后重建的高拱。','phaseb'),
       ('11','1 · 239 · 481','部件的分离与复位','在 X2 机位逐段检查各构造组。','expandb'),
       ('12','1 · 97 · 193','三道横向剖切','依次查长堂、横厅与双塔。',VIEW['T1']),
       ('12','289 · 385','南塔内侧','先看钟室、梯井，再靠近螺梯。',VIEW['T5']),
       ('13','1 · 73 · 145','旧脊塔的轮廓','从全高木塔到截短后的形制。',VIEW['R01']),
       ('13','217 · 289 · 361','三代屋架','橡木、冷杉和铁架逐一对照。',VIEW['R05']),
       ('13','1153 · 1225','高处的装饰','看天使的翅片和星的十九个尖角。',VIEW['R17'])]
    for i,(s,f,t,u,k)in enumerate(rows):
        y=217+i*32.74
        p.text(X,y,s,'M',13.4,RUST)
        p.text(148,y,f,'NM',14.21,TEAL)
        p.text(340,y,t,'NM',14.67,INK,s=.2)
        p.text(603,y,u,'N',14.07,INK,w=355)
        p.text(R-14,y,pageof(k),'M',13.17,TEAL,'r')
        p.chevron(R-1,y-4.6,1,TEAL,3.2)
        p.go(k,X-2,y-20,PW+4,31.5)
        p.line(X,y+9,R,y+9,THIN,.49)
    p.foot(label='所有历史年份在第 01 至 06 章。装配步骤另见第 08 章。',extra='分镜    '+pageof('movies'))
    p.go('movies',706,716,147,31)

def tern(p,num,tt,txt,x,y,w,z=14.88,d=23.6,cap=5):
    p.line(x,y-23,x+w,y-23,p.rule,.63)
    p.text(x,y+3,str(num),'M',13.72,p.gold)
    p.text(x+42,y+4,tt,'S',18.07,p.fg,s=.55)
    return p.lines(x,y+37,w,txt,'N',z,p.fg,d,limit=cap)
@draws('launch')
def launch(p,_):
    p.header('从空白文件重建','工程复现','只想看或改模型时，直接打开 Koelner_Dom.blend。要调整母版并重新生成所有场景，再用本页命令。','Blender  5.2  LTS')
    tern(p,'01','放好文件','在“重建与索引”目录打开终端。脚本内含几何、纹样、历史年份、相机参数与说明。命令在新进程里启动空白会话。',X,194,462)
    tern(p,'02','选定输出','下方用 rebuilt.blend 保存完整工程，另写一份统计。两个名字都要换成未使用过的路径。目录名含空格时加英文双引号。',556,194,474)
    p.rect(X,307,PW,140,DEEP)
    p.text(75,337,'在终端执行一整行','NB',13.4,BRASS,s=.63)
    p.text(1006,337,'命令行路径已配置时','NM',12.7,SOFT,'r')
    p.text(75,373,method.howto.splitlines()[1],'M',13.48,FROST,w=928)
    p.line(75,392,1006,392,DLINE,.63)
    p.text(75,423,'若在 macOS 使用常见安装位置，替换开头的','N',13.55,SOFT)
    p.text(355,423,'blender','M',13.8,BRASS)
    p.arrow(426,418,40,SOFT)
    p.text(491,423,'"/Applications/Blender.app/Contents/MacOS/Blender"','M',13.6,FROST)
    tern(p,'03','先明确生成范围','两道短横线之后的参数交给脚本。默认生成 14 场景。加 --no-copy 只做场景 01 的历史主体和关键帧，适合反复检查几何。保留默认的同名文件保护。',X,493,461,14.8,23.15)
    tern(p,'04','用结果检验改动','脚本使用 Blender 自带的 Python 模块和 NumPy，无需外部贴图。执行结束先检查退出状态，再打开新工程。对照下一节的统计表，确认预期之外的部分没有变化。',556,493,474,14.8,23.15)
    p.line(X,637,R,637,THIN,.57)
    p.chip('test',X,671,455,'用统计文件核验')
    p.chip('script',556,671,474,'跟读脚本的主程序')
    p.foot(label='主脚本    Koelner_Dom.py     /     使用后台模式。脚本从空白会话生成，请勿粘贴进正在编辑的工程。')
@draws('stage')
def stage(p,_):
    p.header('提取一份独立的阶段副本','工程复现','副本固定在所选帧，只留一组可见构件、灯光和一台相机。选好下列一条命令，在“重建与索引”文件夹中执行。','stagecopy.py',True)
    examples=[
       ('列出所有标记','--list','只打印表格，不写模型。'),
       ('取停工期全景','--year 1525 --out y1525.blend','选取场景 01。'),
       ('从墙前向西看','--year 1449 --camera K6 --out wall.blend','指定固定机位。'),
       ('检查换屋架','--history-frame 2817 --out y1883.blend','精确指定历史帧。'),
       ('装配到第 18 步','--step 18 --out s18.blend','累计到交叉塔就位。'),
       ('只提取屋架','--step 14 --only-step --out trusses.blend','单组自动构图。'),
       ('定在装配中途','--build-frame 935 --out f935.blend','输入场景 02 的帧号。')]
    rulehead(p,187,[(X,'用途'),(225,'终端命令'),(828,'结果')])
    for i,(t,cm,msg)in enumerate(examples):
       y=227+i*42.9
       p.text(X,y,t,'NM',14.2,BRASS)
       p.text(225,y,'python3 stagecopy.py '+cm,'M',13.28,FROST,w=574)
       p.text(828,y,msg,'N',13.55,SOFT)
       p.line(X,y+13,R,y+13,DLINE,.49)
    tern(p,'A','文件位置与运行环境','保留原目录，脚本会在上一级查找 Koelner_Dom.blend。也可用 --source 指定工程。若本机没有独立 Python，用下面的 Blender 命令前缀替换 python3 stagecopy.py。',X,547,459,14.4,22.48,5)
    tern(p,'B','只有一个瞬间','年份在标记之间时，按区间比例取最近的帧。取景前查图或查表。副本写出后会自动回读，检查位置和面数。目标文件已存在时停止。',556,547,474,14.4,22.48,5)
    p.text(X,681,'blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P stagecopy.py --','M',13.91,BRASS)
    p.foot(label='单步提取时自动去掉摄影地面和局部灯，仅保留日光。完整的关键帧仍在原工程。',extra='历史和装配')
@draws('test')
def test(p,_):
    p.header('核对尺度、数量和用材','工程复现','工程采用公制。向东为 X 正向，向北为 Y 正向，Z 从教堂地坪向上计。顶点坐标经过物体变换后再读。','m   /   1.000')
    for j,(val,t)in enumerate([('144.58','建筑全长'),('86.25','横厅总宽'),('157.22','南塔顶端'),('157.18','北塔顶端')]):
        x=X+250*j
        p.line(x,172,x+227,172,TEAL,.87)
        p.text(x,221,val,'GB',40.8,RUST)
        p.text(x,250,t,'NM',14.6,MUTE,s=.39)
    rulehead(p,308,[(X,'统计范围'),(332,'网格物体','r'),(510,'独立网格','r'),(747,'独立多边形','r'),(R,'按物体展开后的多边形','r')])
    for j,(t,ix)in enumerate([('00    今日',0),('01    全年代',1),('02    装配',2),('10    分期',10),('11    分解',11)]):
        y=345+j*34.7;a=scenes[ix]
        p.text(X,y,t,'NM',14.77,INK)
        for k,x in zip(['mesh_objects','unique_meshes','unique_polys','all_polys'],[332,510,747,R]):
            p.text(x,y,format(a[k],','),'M',14.43,TEAL,'r')
        p.line(X,y+10,R,y+10,THIN,.51)
    tern(p,'A','同一块网格有多少件','同一片窗复用十次，独立网格计一次，展开按十份计算。全工程含 861 份网格数据、6,984,703 个独立多边形。各场景之间也共享网格，不能把分场景数字直接相加。',X,546,465,14.95,23.55,5)
    tern(p,'B','一扇窗只改一个位置','全文件登记 147 份材质，内嵌五张图像。只改一件时，先另存工程，再按网格名旁的用户数，让所选物体单独持有网格。材质也可独立复制。截面场景要按新形体重建。',555,546,475,14.95,23.55,5)
    p.foot('D R',label='表中保留各场景的所有网格物体，包括只在其他帧出现的物体。摄影地面按实际配置计入。',target='axes')
main_table=[
 ('materials','生成表面材质与纹样'),('site','地坪基准与展台'),('west','西端与两座塔'),('enrich','西端的精细雕饰'),('ascent','登塔路线与石螺梯'),('body','长堂和唱诗班'),('waterspouts','突出墙外的排水雕刻'),('flyers','飞扶壁和外墩'),('transepts','横厅门面和两翼'),('roofs','屋架与屋面'),('crossing','中央交叉塔'),('olds','早期遗址和旧堂'),('works','各段工程中的临时设施'),('magi','三王圣龛与历代外罩'),('sanctuary','高祭坛与席位'),('nave_furniture','中殿陈设及礼仪空间'),('milestones','历史事件与战时变化'),('fill_lights','局部补光'),('illumination cameras','世界环境与相机'),('key_history','设置年代显隐'),('scene_build','组织 00 至 07 场景'),('kino_film','追加后六个场景'),('add_guide','加入说明与阅读设置'),('record','按参数写统计文件'),('save','压缩保存工程')]
def dfn(k):
    j=next(i+1 for i,t in enumerate(source)if t.startswith('def '+k+'('))
    return str(j)
@draws('main')
def mainindex(p,_):
    p.header('主程序与函数索引','程序入口','左侧行号按源文件末尾的调用顺序排列。右侧是函数定义的起始行。许多步骤交换材料、轴线和模板，改动后应完整重跑。','8720 — 8744')
    for block in range(2):
        x=X+block*509;w=471
        rulehead(p,184,[(x,'调用'),(x+66,'函数'),(x+241,'作用'),(x+w,'定义行','r')],x,x+w)
        for i,(keys,tx)in enumerate(main_table[block*13:block*13+13]):
            id0=8720+block*13+i;y=217+i*31.37
            assert all(k+'('in source[id0-1]for k in keys.split())
            p.text(x,y,str(id0),'M',13.38,MUTE)
            p.text(x+66,y,keys.replace(' ',' + '),'M',13.38,TEAL,w=163)
            p.text(x+241,y,tx,'N',13.45,INK,w=155)
            p.text(x+w,y,'/'.join(dfn(k) for k in keys.split()),'M',13.18,RUST,'r',w=66)
            p.line(x,y+9,x+w,y+9,THIN,.51)
    p.rect(X,627,PW,63,DEEP)
    p.text(X+15,653,'第 8741 行','NB',13,BRASS)
    p.text(X+127,653,'kino_film  连用两次生成两条镜头时间线，随后加入以下四个场景。','NM',13.37,FROST)
    for j,n in enumerate(['phase_scene','exploded_scene','transverse_study','tower_study']):
        x=X+127+211*j
        p.text(x,678,n,'M',12.89,SOFT)
        p.text(x+170,678,dfn(n),'M',12.7,BRASS,'r')
    p.foot(label='函数定义可按名称搜索。第 32 行起重置当前后台会话，运行前请核对第 210 页说明。',target='launch')
@draws('fields')
def fields(p,_):
    p.header('工程中的构件数据','取用实例','在构件索引里按名称查找。下表选出 33 列中的一部分。坐标是世界坐标，年代和帧号分别记录。','1,992   ×   33')
    with open(REGISTRY,encoding='utf-8-sig')as f:
        data=list(csv.reader(f))
    assert len(data)==1993 and len(data[0])==33
    a,b=[d for d in data if d[0]in ['南塔 · 十字花','北塔 · 十字花']]
    def pair(*ix):
        return ['    /    '.join(d[i-1] for i in ix)for d in [a,b]]
    vals=[('01、07 中的名字',1),('图层与模型年代',2,3),('历史可见帧',4),('00 中的名字',5),('装配步骤与就位帧',7,9),('网格数据与共用数',11,12),('顶点与多边形',13,14),('原点的 X、Y、Z',15,16,17),('最高处的 Z',23),('分期着色组',26),('分解控制组',30),('分解位移 X、Y、Z',31,32,33)]
    w=609
    rulehead(p,185,[(X,'字段'),(259,'南塔'),(466,'北塔')],X,X+w)
    for i,(t,*ix)in enumerate(vals):
        y=217+i*31.3
        p.text(X,y,t,'NM',13.61,MUTE)
        for j,v in enumerate(pair(*ix)):p.text(259+207*j,y,v,'NM',13.6,TEAL if i in [2,4,8]else INK,w=194)
        p.line(X,y+9,X+w,y+9,THIN,.46)
    p.line(683,166,683,670,THIN,.67)
    p.frame('@caps_print',711,171,319,242,'contain',goto=tn(23))
    p.text(711,446,'一高一低','S',20.54,INK,s=.77)
    p.lines(711,480,313,'十字花的网格相同，差别在原点的高度。Y 的符号指明南北。两件最终在 X 方向一同移向西侧，在 Z 方向一同上升。','SL',15.77,INK,25.11,limit=5)
    p.chip(tn(23),711,627,319,'构造细节')
    p.chip('expandb',711,666,319,'构件分解')
    p.lines(X,619,w,'模型年代含起年、不含止年。历史可见帧含首尾。两朵十字花在装配时先后就位，第 1585 帧才是统一的第 23 步标记。相隔的两帧是模型为便于观察安排的间隔。','N',14.51,INK,23.89,limit=3)
    p.foot('D',label='米制坐标。图层与分解控制组使用工程内的原名。',extra='第 23 步   /   十字花')

@draws('movies')
def movies(p,_):
    p.header('两部影片与 Blender 分镜','镜头索引','第 08、09 场景保存原生摄影机和物体关键帧。对应的 MP4 在渲染后加上中文字幕与原创器乐配乐，全片无旁白。','24 fps   /   2560 × 1440',True)
    for i,(t,l,n,im0,tx,ids)in enumerate([
       ('营建史','04:15','55 镜    /    14 章节','@film10','先看旧堂的屋顶与新地基如何同时出现。影片按历史事件取景，同一年代常有几个角度。','film0 film1 film2'),
       ('分步装配','01:52','28 镜    /    28 章节','@film07','片头、片尾各一个镜头，中间 26 道工序每步四秒。在构件就位前后暂停，对照第 08 章的两幅分步图。','film3 build order')]):
        x=X+505*i;w=475
        p.frame(im0,x,175,w,w*.5625,'contain')
        p.text(x,486,t,'S',23.14,FROST,s=.74)
        p.text(x+w,485,l,'GB',23.4,BRASS,'r',.5)
        p.text(x,517,'场景   '+suff(8+i)+'     /     '+n,'NM',13,SOFT,s=.26)
        p.lines(x,556,w,tx,'SL',15.7,FROST,24.14,limit=3)
        for j,k in enumerate(ids.split()):
            b=x+j*(w+11)/3
            p.line(b,637,b+150,637,DLINE,.74)
            p.chip(k,b,667,150,[['01–19 镜','20–37 镜','38–55 镜'],['全镜头','工序表','读法']][i][j],size=13.2)
    p.foot(label='分镜表的入点以零为起点。第一帧在成片是 00:00:00，在工程是第 1 帧。',extra='剪辑    /    83 镜')
def mtcode(t):return '%02d:%02d:%02d'%(t//1440,(t//24)%60,t%24)
timeline=[2026,313,550,873,970,1050,1164,1230,1248,1248,1265,1300,1322,1322,1322,1322,1322,1360,1380,1449,1525,1690,1796,1804,1816,1816,1824,1842,1848,1855,1860,1860,1863,1868,1876,1880,1880,1880,1906,1918,1924,1939,1943,1945,1948,1956,1971,1996,1998,2005,2007,2026,2026,2026,2026]
assert len(timeline)==len(HS)
def linkshot(m,i):
    if m:return ('build' if i==1 else qn(i-1)if i<28 else qn(26))
    return {1:'intro',25:sn(7),26:VIEW['F3'],54:'back',55:'colophon'}.get(i,hn(timeline[i-1]))
@draws('movie')
def shotgrid(p,j):
    mi=j==3
    if mi:
        p.header('分步装配镜头表','镜头索引','每镜 96 帧。第一镜与第二十八镜展示完成状态。按镜名打开对应的装配图解。','09   /   01–28')
        for c in range(2):
            x=X+511*c;w=469
            rulehead(p,190,[(x,'镜'),(x+44,'入点'),(x+148,'帧范围'),(x+264,'镜名'),(x+w-7,'页','r')],x,x+w)
            for i,v in enumerate(MS[14*c:14*(c+1)]):
                y=227+i*34.32
                g=linkshot(True,v['n'])
                p.text(x,y,suff(v['n']),'M',13.47,RUST)
                p.text(x+44,y,mtcode(v['start']),'M',13.28,TEAL)
                p.text(x+148,y,str(v['start']+1)+'–'+str(v['end']),'M',13.07,MUTE)
                p.text(x+264,y,v['title'],'NM',14.22,INK,w=156)
                p.text(x+w-7,y,pageof(g),'M',13.09,TEAL,'r')
                p.go(g,x-2,y-20,w+4,32)
                p.line(x,y+11,x+w,y+11,THIN,.51)
    else:
        arr=HS[[0,19,37][j]:[19,37,55][j]]
        p.header('营建史镜头表','镜头索引','每行列出成片中第一个画面的时间、场景 08 的首尾帧以及取材场景的帧号。点镜名跳到相应的年代或专题。','08   /   '+suff(arr[0]['n'])+'–'+suff(arr[-1]['n']))
        rulehead(p,182,[(X,'镜'),(102,'入点'),(223,'08 帧范围'),(357,'取材场景与帧'),(542,'时间题签'),(730,'镜名'),(R-10,'页','r')])
        for i,v in enumerate(arr):
            y=214+i*25.78
            g=linkshot(False,v['n'])
            t0,t1=v['src']
            p.text(X,y,suff(v['n']),'M',13.06,RUST)
            p.text(102,y,mtcode(v['start']),'M',13.08,TEAL)
            p.text(223,y,str(v['start']+1)+'–'+str(v['end']),'M',13.08,INK)
            p.text(357,y,v['sc']+'  /  '+str(t0)+('–'+str(t1) if t1!=t0 else ''),'M',12.65,MUTE)
            p.text(542,y,v['sup'],'N',13.62,INK,w=169)
            p.text(730,y,v['title'],'NM',13.88,INK,w=240)
            p.text(R-10,y,pageof(g),'M',13.1,TEAL,'r')
            p.go(g,X-2,y-17,PW+4,24.5)
            p.line(X,y+7.53,R,y+7.53,THIN,.46)
    p.foot(label='入点按分、秒、帧读取，每秒 24 帧。帧范围包含首尾两帧。',target='movies',extra='两部影片   '+pageof('movies'))
    p.go('movies',718,716,139,31)

glossary=[
 ('拉丁十字平面','lateinisches Kreuz','Latin cross','长轴和较短的横向轴线相交。中殿与向两侧伸出的横厅构成十字。','floormap'),
 ('长堂','Langhaus','nave and aisles','西端与交叉部之间纵向延伸的部分，包含中殿和两边共四条侧廊。','axes'),
 ('中殿','Mittelschiff','central nave','长堂中央最高、最宽的一廊。从西门向东看，它通往交叉部。',VIEW['A6']),
 ('侧廊','Seitenschiff','aisle','与中殿并行的低廊。科隆长堂每边各有内外两条，合成五廊。',VIEW['D2']),
 ('横厅','Querhaus','transept','沿南北方向伸展，与长堂正交。南北两端各有一片独立的门面。',VIEW['T2']),
 ('交叉部','Vierung','crossing','纵向高廊与横厅交会的中央区域。四周有大墩，屋脊上另立一座小塔。',qn(3)),
 ('高唱诗班','Hochchor','high choir','东端高起的核心礼仪空间。高祭坛和有雕刻的座席都在这里。',hn(1322)),
 ('回廊','Chorumgang','ambulatory','绕过唱诗班东端的通道。沿回廊能依次进入呈扇形布置的礼拜堂。',qn(4)),
 ('放射礼拜堂','Radialkapelle','radiating chapel','向东端外圈凸出、各有中轴的小礼拜堂。科隆有七座。',hn(1265)),
 ('轴线小堂','Achskapelle','axial chapel','东端七座小堂中与全堂纵轴重合的一座。三王圣龛曾长期放在这里。','K5'),
 ('开间','Joch','bay','相邻支承轴线之间的一格。顶上常有一组独立的拱肋和拱壳。',mn(1)),
 ('束柱','Bündelpfeiler','clustered pier','围绕中心柱体布置多根附柱。目光可沿附柱向上追到拱的起点。',tn(3)),
 ('尖拱','Spitzbogen','pointed arch','本模型用两段对称圆弧在顶点相交。净跨与拱高共同决定圆心。',mn(2)),
 ('肋架拱顶','Rippengewölbe','rib vault','突出的石肋沿边界和对角线汇入拱心，石肋之间填入曲面的拱壳。',mn(3)),
 ('横拱','Gurtbogen','transverse arch','横跨一廊、把前后两格拱顶分开的拱。北横厅战损图里有一条特别显眼。','K2'),
 ('三拱廊','Triforium','triforium','大拱廊与高窗之间窄而连续的一层小拱。在这里不能按名称推算孔数。',tn(7)),
 ('高侧窗','Obergadenfenster','clerestory window','开在中殿或唱诗班上部墙面、位置高于两侧低屋顶的窗。',qn(11)),
 ('飞扶壁拱','Strebebogen','flying buttress arch','从外侧扶壁墩跨过侧廊屋顶，抵住高墙，帮助传递拱顶的侧推力。',qn(15)),
 ('扶壁墩','Strebepfeiler','buttress pier','墙外加厚、逐级收小的石墩。飞扶壁拱的外端与它相接。',tn(15)),
 ('屋架','Dachstuhl','roof truss system','承托屋面的一组构架，在石拱顶上方。科隆的不同段落并未同时换成铁架。',sn(17)),
 ('营造工坊','Dombauhütte','cathedral workshop','聚集设计、施工、保护与修复人员的组织。也指他们工作的场所。',sn(2)),
 ('图 F','Riss F','drawing F','为科隆西立面留下的大幅中世纪立面图。两部分在十九世纪重新相认。',sn(7)),
 ('窗花格','Maßwerk','tracery','在石窗框内部细分窗洞的花格，尤其是直窗梃顶部交织的弧形部分。',mn(4)),
 ('吐水兽','Wasserspeier','gargoyle','把雨水引到墙外的突出式排水口，末端常雕成动物或怪兽。',sn(15)),
 ('小尖塔','Fiale','pinnacle','立在墩顶和塔角等位置的细小尖形构件，远看层层叠在主塔轮廓周围。',qn(21)),
 ('塔冠','Turmhelm','spire','钟室以上最终收尖的上部构造。两座西塔顶上的镂空石肋围成八角轮廓。',qn(22)),
 ('十字花','Kreuzblume','crocketed finial','尖塔或小山花顶端带有叶饰的石制顶花。从上方可见花瓣沿十字伸出。',tn(23)),
 ('交叉塔','Vierungsturm','crossing tower','立在交叉部上方的塔。今天所见的金属塔与西端两座石塔构造不同。',sn(18)),
 ('圣龛','Reliquienschrein','reliquary shrine','在本书中多指三王圣龛，即容纳圣物的金银器。外罩和铁栅各自独立。',sn(5)),
 ('奉献礼','Weihe','consecration','将教堂或祭坛奉献给礼仪使用的仪式。书中也称祝圣。完工与祝圣可分在不同年份。',hn(1322))]
@draws('gloss')
def gloss(p,j):
    p.header(['平面与礼仪空间','柱、拱与屋顶','工坊、装饰与陈设'][j],'术语小辞典','在本书中的用法，按建筑位置和主题排列。沿行点入正文，看这些词在一座具体建筑里指向哪里。',suff(j+1)+' / 03')
    rulehead(p,188,[(X,'中文'),(232,'德语'),(437,'英语'),(639,'释义'),(R-13,'页','r')])
    for i,(cn,de,en,sub,k)in enumerate(glossary[j*10:j*10+10]):
        y=228.4+i*49.04
        p.text(X,y,cn,'S',15.88,INK,s=.58)
        p.text(232,y,de,'NM',14.05,TEAL,w=195)
        p.text(437,y,en,'G',17.15,RUST,w=186)
        p.lines(639,y-9.16,330,sub,'N',13.38,INK,19.85,limit=2)
        p.text(R-15,y,pageof(k),'M',13.21,TEAL,'r')
        p.chevron(R-1,y-4.6,1,TEAL,3.3)
        p.line(X,y+22.55,R,y+22.55,THIN,.49)
        p.go(k,X-2,y-24,PW+4,45)
    p.foot(label='平面与空间    '+pageof('gloss0')+'       构架    '+pageof('gloss1')+'       工坊与陈设    '+pageof('gloss2'),extra='术语    /    30 条')
    for i,x in enumerate([50,184,281]):p.go('gloss'+str(i),x,719,[114,89,132][i],28)

refHeads=['营建年表、考古与西立面图','钟、战损、遗产与圣物','圣龛、唱诗班与堂内陈设','石雕、战时保护与工坊档案','中世纪图像、门廊与复建','战后工程、总匠、石料与技艺','交叉塔、钟与屋架材料','铁架图版、影像与专题研究','人物、城市空间与政治背景','记忆、玻璃与当代艺术方案']
@draws('refs')
def listrefs(p,_):
    p.header('文献与原始资料','资料目录','正文页脚的字母是资料代码。点代码到本章，点资料名称查阅原文。外部链接需要联网。','95   /   10',True)
    for i,t in enumerate(refHeads):
        x=X;y=193+i*47.82
        p.line(x,y-19,x+520,y-19,DLINE,.63)
        p.text(x,y+8,suff(10*i+1)+'–'+suff(min(10*i+10,len(sources))),'M',13.57,BRASS)
        p.text(x+93,y+8,t,'NM',15.27,FROST,s=.34)
        p.text(x+502,y+8,pageof(REF[keylist[10*i]]),'M',14,BRASS,'r')
        p.chevron(x+520,y+3,1,BRASS,3.76)
        p.go(REF[keylist[10*i]],x-1,y-16,526,45)
    p.line(X,652,X+520,652,DLINE,.63)
    x=615;w=415
    tern(p,'01','先找年代','教堂和营造工坊的年表提供工程节点。涉及一件器物或一组彩窗的细节，优先对照实物条目、修复记录和图版。',x,197,w,14.91,24.18)
    tern(p,'02','对照图和文字','老照片能记录拱壳落下后的破口，却很难指明一块石头何时松动。把同一角度的影像与施工记录分开核读。',x,365,w,14.91,24.18)
    tern(p,'03','保留问题','图 F 的作者与时间有不同判断。看原图页面，再读 L02。图中轮廓、石工实际完成的建筑与模型里的局部处理也应分别看待。',x,533,w,14.91,24.18)
    p.foot(label='前 75 项与工程、导览的资料代码一致。L01 至 L20 补充本书考证所用的原文。',extra='阅读范围    '+pageof('limits'))
    p.go('limits',704,715,153,34)
@lru_cache(None)
def reference_map():
    cache={}
    if 'H313' not in metadata:
        cache=json.loads((DATA/'references.json').read_text())
    cache.update(metadata)
    records=defaultdict(list)
    for k in plan:
        if k not in cache:continue
        for ref in cache[k].get('cites',[]):
            if k not in records[ref]:records[ref].append(k)
    return records
def domain(u):
    n=urllib.parse.urlsplit(u).netloc.removeprefix('www.')
    return n
@draws('refslist')
def refsection(p,start):
    seq=keylist[start:start+10]
    p.header(refHeads[start//10],'原文链接','点击名称或域名打开原文。右侧最多列四个引用本项的图页，点页码可返回正文。','%02d — %02d'%(start+1,start+len(seq)))
    rulehead(p,189,[(X,'序'),(100,'代码'),(178,'来源与条目'),(552,'域名'),(845,'引用页选例')])
    for i,z in enumerate(seq):
        y=229+i*48.98;nm,url=sources[z];p0=reference_map()[z]
        p.text(X,y,suff(start+i+1),'M',13.21,MUTE)
        p.text(100,y,z,'M',14.76,RUST)
        p.text(178,y,nm,'NM',14.56,TEAL,w=355)
        p.text(552,y,domain(url),'N',13.15,MUTE,w=267)
        assert p0,z
        r=p0 if len(p0)<=4 else [p0[round((len(p0)-1)*j/3)] for j in range(4)]
        for k,g in enumerate(r):
            x=845+k*48
            p.text(x,y,pageof(g),'M',13.56,TEAL)
            p.line(x,y+5,x+24.4,y+5,TEAL,.5)
            p.go(g,x-4,y-20,37,31)
        p.web(z,X-1,y-24,771,44)
        p.line(X,y+16,R,y+16,THIN,.57)
    if start==90:
        p.rect(X,485,PW,176,DEEP)
        p.text(X+23,526,'在原文里找到问题','S',19.5,BRASS,s=.65)
        p.lines(X+23,563,913,'沿 L19 找到主教座堂收藏的艺术竞赛资料，读参赛者如何解释自己的方案。再到 L20 核对评选通告，区分设计意图、评审结论与实物。模型没有把竞赛选出的方案表现为已经完成的壁画。','N',15.23,FROST,24.8,limit=3)
        p.chip(ln(14),X+23,637,338,'返回专题   '+essays[-2]['title'],col=BRASS,size=13.56)
    p.foot(label='资料目录    '+pageof('refs')+'    /    部分链接直接打开图版或 PDF。',target='refs',extra='出处    '+suff(start//10+1)+' / 10')
@draws('colophon')
def version(p,_):
    p.header('版本与图像说明','卷末','科隆大教堂    /    营建史与 Blender 建模手册','3.1    /    2026')
    left=[
        ('时间范围','从 313 年的主教记载到 2026 年的修护工作，取 48 个节点。早期记录的日期有时只表明文献或遗存的年代。模型用具体年份安放“约某年”或一段时期的形态。'),
        ('形体与精度','参考公布的尺寸、平面、照片和建造史料，程序化构造整座建筑。局部截面来自模型实体。并未逐石测量，也未作结构验算。请勿把图纸当作施工或修缮依据。'),
        ('图像与复原','石像、彩窗、铭饰和纸上墨线为新作。早期遗址、旧堂、临时工地、局部战损和复建表现含推演。图中只显示部分环境，地面与灯光用于观察。')]
    right=[
        ('底本与图版','工程以 Blender 5.2.1 LTS 制作。建筑彩图取自 Cycles 渲染。独立构件图、轮廓与水平切面从网格投影或求交绘出，部分线条经过筛选和简化。'),
        ('配套读物','配套 A2 图集侧重成组图版。离线互动导览可绕行、剖切和逐帧查看。快速预览简化了材质、投影和照明，细看风化和透光时可用原生机位渲染。'),
        ('文字与声音','正文为中文编写，文献依原始发布语言链接。排印使用 Noto Serif SC、Noto Sans SC、Cormorant Garamond 与 IBM Plex Mono。影片采用 Sound 生成的原创器乐配乐。')]
    for j,col in enumerate((left,right)):
        x=X+j*513
        for i,(t,b)in enumerate(col):
            tern(p,suff(1+i+j*3),t,b,x,198+i*171,467,14.7,23.59,5)
    p.foot(label='工程内的文本可脱离本书独立使用。程序行号、构件名称和关键帧依本版工程。',extra='返回目录   '+pageof('index'))
    p.go('index',687,720,159,29)
@draws('back')
def back(p,_):
    p.start(True)
    p.frame('night',0,0,656,Hh,'cover',.45,.5)
    p.line(655.9,0,655.9,Hh,FAWN,.65)
    x=710
    p.star(x+20,92,22.3,BRASS,.9)
    p.text(x,187,'当塔尖落定以后','S',28.21,FROST,s=1.24)
    p.stack(x,246,308,[
        '1880 年，十字花安放到塔顶。三年后，工匠又在高唱诗班上方，拆下一副藏在屋面下的木架。',
        '要找这次很难从广场看见的改动，回到第 2816 帧，把时间向前拨一格。'],'SL',16.3,SOFT,27.1,19,508)
    p.line(x,553,1026,553,DLINE,.68)
    p.chip(sn(17),x,590,316,'再看一次换架',col=BRASS)
    p.chip('index',x,633,316,'回到总目录',col=SOFT)
    p.text(x,720,'KÖLNER DOM','GB',16.88,FROST,s=2.88)
    p.text(1025,720,pageof('back'),'M',13.75,BRASS,'r')
    p.go('start',x-2,693,317,39)

