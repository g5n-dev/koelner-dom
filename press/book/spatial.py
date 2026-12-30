from book.kit import *
@lru_cache(None)
def places():
    return json.loads((DATA/'plane'/'mini.json').read_text())
def cutmap(p,year,x,y,d,fill=None,color=None,weight=.38):
    if not fill and not color:fill=p.fg
    if fill:p.col(fill)
    if color:p.ink(color,weight)
    q=p.c
    path=q.beginPath()
    for poly in places()[str(year)]:
        for ring in poly:
            for i,(a,b)in enumerate(ring):
                (path.lineTo if i else path.moveTo)(x+a*d,Hh-y+b*d)
            path.close()
    q.drawPath(path,stroke=bool(color),fill=bool(fill),fillMode=0)
    return lambda a,b:(x+a*d,y-b*d)
@lru_cache(None)
def relief(name):
    return json.loads((DATA/'plane'/(name+'.simple')).read_text())
def trace(p,name,x,y,d,color=None,weight=.47,bounds=None):
    if not color:color=p.fg
    p.ink(color,weight)
    q=p.c;paths=relief(name)['paths']
    # Trim by clipping rectangle; draw in batches to keep PDF path lengths bounded.
    for j in range(0,len(paths),520):
        a=q.beginPath()
        for line in paths[j:j+520]:
            if bounds and (line[0][0]<bounds[0]-8 or line[0][0]>bounds[1]+8 or line[0][1]<bounds[2]-8 or line[0][1]>bounds[3]+8):continue
            for i,(xi,yi)in enumerate(line):
                (a.lineTo if i else a.moveTo)(x+d*xi,Hh-y+yi*d)
        q.drawPath(a,stroke=True,fill=False)
    return lambda xi,yi:(x+d*xi,y-d*yi)
def north(p,x,y):
    p.text(x,y-30,'N','GB',16,p.fg,'c')
    p.path([(x,y-23),(x-6.2,y+1),(x,y-4)],p.fg,.75,p.fg,True)
    p.path([(x,y-23),(x+6.2,y+1),(x,y-4)],p.fg,.75,None,True)
def scale(p,x,y,meters,d):
    p.ruler(x,y,meters*d,4)
    for div in (0,1,2,4):p.text(x+div*meters*d/4,y+22,'%g'%(div*meters/4)+(' m' if div==4 else ''),'M',10.9,p.silver,'c')
def callout(p,a,b,num,label=None):
    x,y=b
    u,v=a
    p.line(u,v,x,y,p.gold,.91)
    p.circle(u,v,2.4,p.gold,p.paper,.74)
    p.circle(x,y,11,p.gold,p.paper,.84)
    p.text(x,y+3.7,str(num),'NB',10.74,PURE,'c')
    if label:p.text(x+18,y+4,label,'NM',11.3,p.fg)
def dim(p,x,y,z,label,axis=False,col=None,size=12.3):
    col=col or p.gold
    line=lambda a,b,c,d:p.line(x+(b if axis else a),y+(a if axis else b),x+(d if axis else c),y+(c if axis else d),col,.71)
    line(0,0,z,0)
    for t in (0,z):line(t,-9,t,9);line(t-3.6,3.6,t+3.6,-3.6)
    if axis:p.text(x-5.5,y+.5*z,label,'M',size,col,'c',rot=90)
    else:p.text(x+.5*z,y-6,label,'M',size,col,'c')
@draws('map')
def mapfloor(p,_):
 p.header('在柱列之间定位','平面索引','这是模型在地坪以上 3.4512 米处的水平剖切。圆点标记观察对象的位置，高处的设施投影到图上。')
 x=60;y=417;d=4.823
 p.line(x-9,y,x+733,y,THIN,.61,[5,3])
 p.line(x+79.2*d,179,x+79.2*d,655,THIN,.61,[5,3])
 north(p,726,218);scale(p,77,650,20,d)
 f=cutmap(p,2026,x,y,d,fill=INK)
 arr=[
 ((3.6,0),(60,377),'西面正门','B9'),
 ((15.08,-15.92),(127,570),'南塔钟室','B5'),
 ((47.4,0),(261,455),'中殿','A6'),
 ((60.23,6.82),(327,247),'燕巢式管风琴','B3'),
 ((79.2,-39),(536,623),'南横厅大窗','B7'),
 ((79.2,0),(413,382),'交叉部祭坛','B8'),
 ((102.9,-4.4),(546,579),'高唱诗班','B1'),
 ((115.5,20.9),(647,244),'盖罗十字架','B4'),
 ((122.61,0),(672,361),'三王圣龛','B2'),
 ((140.8,0),(755,451),'轴线小堂','A3')]
 for i,(pt,loc,t,k)in enumerate(arr):
    tx,ty=f(*pt);callout(p,(tx,ty),loc,i+1)
    p.go(VIEW[k],loc[0]-13,loc[1]-13,26,26)
    ey=214+i*44
    p.text(807,ey,suff(i+1),'M',12.65,RUST)
    p.text(850,ey,t,'NM',13.65,INK)
    p.text(R,ey,k,'M',12.76,TEAL,'r')
    p.line(807,ey+12,R,ey+12,THIN,.49)
    p.go(VIEW[k],802,ey-20,232,34)
 p.line(784,190,784,643,THIN,.66)
 p.text(809,678,'点击编号或机位转入图页。','N',12.25,MUTE)
 p.foot('P D',label='闭合切线以深色填充，门窗与实体简块均按模型取舍。',extra='场景 04   /   D1')
@draws('overlay')
def overlay(p,_):
 p.header('从旧堂望向新堂','叠合图','同一地坪标高、同一组坐标。先看铁锈色轮廓中的两端后殿，再辨认浅色底图中后来的哥特式大堂。')
 x=154;d=5.43;y=419
 f=cutmap(p,2026,x,y,d,fill='#BCCAC6')
 p.line(50,y,1013,y,BLUE,.52,[9,4,2.1,4])
 cutmap(p,1164,x,y,d,color=RUST,weight=.67)
 for xi in (15.08,79.2,120.35):
    p.line(f(xi,0)[0],177,f(xi,0)[0],624,TEAL,.47,[4,3])
 width=111
 for xi,text,pos in [(15.08,'西塔中心',204),(79.2,'交叉部',169),(120.35,'折面起点',204)]:
    a=f(xi,0)[0]
    p.rect(a-width/2,pos-15,width,19,PAPER)
    p.text(a,pos,text,'NB',12.6,TEAL,'c')
 north(p,1008,218)
 scale(p,62,646,20,d)
 for i,(v,tx,yy,t) in enumerate([((22.64,0),221,613,'旧堂西后殿'),((115.,0),788,610,'旧堂东后殿')]):
    a,b=f(*v)
    p.path([(a,b),(tx,yy-28),(tx,yy-18)],RUST,.72)
    p.circle(a,b,2.85,RUST)
    p.rect(tx-50,yy-13,100,17,PAPER);p.text(tx,yy,t,'NB',12.8,RUST,'c')
 p.rect(815,639,15,8,'#BCCAC6')
 p.text(839,648,'2026','M',13,INK)
 p.rect(912,639,15,8,None,RUST,.8)
 p.text(936,648,'1164','M',13,INK)
 p.lines(X,686,977,'旧堂边界根据模型推演。庭院、后殿、外侧廊以轮廓表示，不能据此判读真实墓葬、墙厚或发掘槽的位置。','N',13.72,MUTE,limit=1)
 p.foot('A O L13 P',label='对读    旧主教座堂的双向布局   '+pageof(hn(873)),target=hn(873),extra='Z = 3.4512 m')
@draws('plans')
def plans(p,_):
 p.header('三道墙与一条中轴线','平面对照','同高切片，从西向东读。深色是此时已经就位的部分。橙线在几种可见边界上做了重点提示。')
 terms=[(1265,'西段用临时墙收口',78.8,18.2),(1322,'唱诗班以西尚未接通',87.05,7.6),(1525,'西塔外墙高低不一',4.87,17.88),(1863,'拆去隔墙，东端接入全堂',0,0)]
 for i,(year,tag,xv,w)in enumerate(terms):
    x=50+505*(i%2);y=285+267*(i//2);d=2.26
    ox=x+69;p.line(x,y,ox+395,y,THIN,.59,[5,3])
    f=cutmap(p,year,ox,y,d,fill=TEAL)
    if xv:
        a,b=f(xv,w);c,e=f(xv,-w);p.line(a,b,c,e,RUST,2.17)
    else:
        a,b=f(14,0);c,e=f(118,0);p.arrow(a,b,c-a,RUST)
    p.text(x,y+117,year,'GB',24.55,RUST)
    p.text(x+72,y+115,tag,'NM',13.4,INK)
    p.text(x+462,y+115,pageof(hn(year)),'M',12.38,TEAL,'r')
    p.go(hn(year),x,y-104,465,240)
 p.line(X,438,R,438,THIN,.56);p.line(539,181,539,691,THIN,.56)
 p.foot('H L P',label='旧堂和附属用房有以实体概括的部分，色块不等于砌体厚度。',extra='Z = 3.4512 m')
@draws('levels')
def levels(p,hi):
 p.header('双塔是怎样收细的' if hi else '一座建筑的七个高度','等高剖切   '+('02' if hi else '01'),
          '取两塔与交叉部一段，逐层抬升。同一比例下，看方形塔座怎样让位于八角和细肋。' if hi else '在模型里把一张水平面向上抬。图中只描出切面碰到的部分，切线中断处常是窗洞或空腔。',dark=True)
 rows=[('ground','地坪上方'),('gallery','侧廊与高墙之间'),('high','高侧窗与外侧扶壁'),('attic','石塔与屋架')] if not hi else [('bells','塔身与钟室'),('octagon','八角塔与交叉塔'),('spire','透空石冠')]
 for j,(name,label) in enumerate(rows):
    if not hi:
        left=X+504*(j%2);w=476;cy=286+266*(j//2);d=2.579;cx=left+45
    else:
        left=X+j*335;w=307;cy=355;d=3.151;cx=left+7
    h=117 if not hi else 148
    p.clip(left,cy-h,w,h*2)
    trace(p,name,cx,cy,d,CREAM,.468)
    p.unclip()
    ly=cy+h+9 if not hi else cy+h+33
    p.text(left+12,ly,label,'NM',14.28,FROST)
    p.text(left+w-12,ly,'Z = %.4f m'%relief(name)['offset'],'M',12.64,BRASS,'r')
    if not hi and j<2:p.line(left,ly+15,left+w,ly+15,DLINE,.5)
    if hi and j>0:p.line(left-14,204,left-14,548,DLINE,.56)
 if hi:
    scale(p,X+10,634,40,d)
    p.lines(294,624,720,'在 115 米以上，东端的大屋面和交叉塔都已经退出切片。只剩两座西塔的石肋、花窗和角部附饰。要从下方看向塔顶，请到 E1。','N',14.26,SOFT,24.32,limit=3)
    p.go(VIEW['E1'],291,591,727,85)
 p.foot('D P',label='源自今日模型的水平剖切线。数字是取样标高，不能用作实地测量值。',extra='模型剖切   /   2026')
