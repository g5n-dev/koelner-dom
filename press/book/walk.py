from book.spatial import *
from collections import Counter
from dates import data
meta=json.loads((DATA/'atlas_meta.json').read_text())
layers=list(json.loads((DATA/'groups.json').read_text()))
ages=data('AGE_LEGEND')
cams=json.loads((DATA/'cameras.json').read_text())
fl=('东端初建','中世纪续建与巴洛克时期','修复、长堂与横厅','双塔续建与初期修缮','战前与重开','近现代改造')
def settings(k):
    sc,nm=si[k]
    f=1 if k[0] not in 'RTF' else 1+(int(k[1:])-1)*(72 if k[0]=='R' else 96) if k[0]!='F' else 1 if k=='F1' else 120
    d=cams[k];lens=d['lens']
    return sc,f,nm,d,('正投影' if d['ortho']else '透视'),('%.3f m'%d['ortho'] if d['ortho'] else '%.2f mm'%lens)
@draws('tourindex')
def tourindex(p,_):
 p.start(True)
 p.frame('r13',610,0,470,Hh,'cover',.55,.48)
 p.text(X,83,'07','GB',54,BRASS)
 p.text(152,80,'建筑走读','S',34,FROST,s=2.08)
 p.line(X,116,561,116,DLINE,.73)
 p.lines(X,160,482,'选择一条路径。页上的代号与工程摄影机一一对应。先在场景里设好帧号，再按机位代号找图。','SL',16.28,SOFT,27.61,limit=3)
 rows=[('axes','方向与尺度','图解'),('floormap','平面定位与新旧叠合','图解'),('levels','从地面切到 115 米高','图解'),('v01','从西面双塔走到交叉部','00'),('v12','水平与纵向剖面','04 / 03'),('v15','横断面、钟室与梯道','12'),('v18','案桌上的西立面图','06'),('v20','三代屋架与交叉塔','13'),('phase','现有构件的两种年表','10'),('expand','三十五组构件的分解','11')]
 for j,(k,title,code)in enumerate(rows):
    y=251+j*43
    p.text(X,y,code,'M' if code[0].isnumeric() else 'NM',13.8,BRASS)
    p.text(155,y,title,'NM',14.86,FROST,s=.49)
    p.text(557,y,pageof(k),'M',13,SOFT,'r')
    p.line(X,y+14,561,y+14,DLINE,.51)
    p.go(k,46,y-21,519,38)
 p.chip('index',X,726,160,'回总目录',size=13.16)
 p.text(561,729,pageof(p.key),'GB',23.5,CREAM,'r')
 p.go('axes',503,709,66,38)
 p.go(VIEW['E1'],610,0,470,Hh)
@draws('measure')
def measure(p,_):
 p.header('方向、尺寸与轴线','几何基准','位置以室内地坪和西面入口一端为基准。尺寸单位为米，南立面从南向北看，东在图右。')
 p.frame('@south_print',66,173,458,492,'contain')
 y0=173+492*(.5+78.5/163);d=492/163
 xc=295-72.29*d
 p.line(xc-12,y0,xc+d*144.58+12,y0,INK,.66)
 for v,label,x in [(15.08,'双塔中心',15.08),(79.2,'交叉部',79.2),(120.35,'东端折面',120.35)]:
    xx=xc+v*d;p.line(xx,y0+4,xx,y0+23,TEAL,.51)
    p.text(xx,y0+41,label,'NB',11.3,TEAL,'c')
 p.line(550,180,550,672,THIN,.57)
 p.text(583,206,'外廓与净高','S',19.2,INK)
 p.text(R,206,'m','M',14,RUST,'r')
 for i,(label,val)in enumerate([('全长','144.58'),('横厅总宽','86.25'),('西立面总宽','61.54'),('南塔与北塔','157.22   /   157.18'),('交叉塔','109.12'),('中殿内高','43.35'),('侧廊内高','19.80')]):
    y=249+i*40
    p.text(583,y,label,'NM',14.65,INK)
    p.text(R,y,val,'M',15.11,RUST,'r')
    p.line(583,y+11,R,y+11,THIN,.48)
 p.text(583,549,'模型定位','S',19.2,INK)
 p.lines(583,587,447,'西面外缘为 X = 0，地坪为 Z = 0，正东为 +X，正北为 +Y。横厅中线位于 X = 79.20。两塔中心分别位于 (15.08, ±15.92)。所有轴线为模型参数。','N',14.35,MUTE,24.52,limit=4)
 p.foot('D R P Z2',label='详见配套 A2 图集的平面、屋面与正投影',extra='模型单位    /    m')
def camera_info(p,k,x,y,w):
    sc,f,nm,d,kind,lens=settings(k);note=tournotes.tour[k]
    p.text(x,y,k,'M',14.3,p.gold)
    p.text(x+46,y,nm,'NB',14.3,p.fg,s=.31,w=w-218,minimum=.68)
    p.text(x+w,y,'场景  %02d    /    第 %d 帧'%(sc,f),'NM',12.36,p.silver,'r',w=163)
    p.line(x,y+14,x+w,y+14,p.rule,.63)
def references(p,k,x,y,w):
    r=tournotes.tour[k]
    h=hn(r['y']);s=sn(r['study'])
    sc,f,nm,d,kind,lens=settings(k)
    form=('正投影尺度  'if d['ortho'] else '透视焦距  ')+lens
    p.text(x,y,form,'NM',11.9,p.silver,w=147)
    p.text(x+w-137,y,'年代   '+str(r['y'])+'   /   '+pageof(h),'NM',11.68,p.accent,'r',w=118)
    p.text(x+w,y,'专题   '+suff(r['study'])+'   /   '+pageof(s),'NM',11.68,p.accent,'r',w=115)
    p.go(h,x+w-255,y-16,120,22);p.go(s,x+w-114,y-16,120,22)
def para(k):
    d=tournotes.tour[k];a=d['a'];b=d['b']
    if k=='F1':b='在场景 06 设到第 1 帧，先看单片。模型以线条和纸张重新绘制图面，案桌与工具为情境示意。'
    if k=='B6':b='到场景 13 逐层查看。先找石拱顶上方的八只铁鞋，再沿八角鼓座向上看到顶端的星。'
    return a+b
def drawing(p,k,x,y,w,h):
    tag=pic(k)
    target='r12' if k=='F3' else tag
    a,b=dims(im(target))
    r=(a/b)/(w/h)
    mode='cover'if .925<r<1.09 else 'contain'
    p.frame(target,x,y,w,h,mode,bg='#EDE9DE' if mode=='contain'and a/b>.88 else None)
    if a/b<=.88 and mode=='contain' and w-h*a/b>111:
        for xx in [x+20,x+w-20]:
            p.line(xx,y+7,xx,y+h-7,THIN,.51)
            p.line(xx-4,y+7,xx+4,y+7,p.gold,.68);p.line(xx-4,y+h-7,xx+4,y+h-7,p.gold,.68)
        tx='正投影' if cams[k]['ortho']else ('案桌机位' if k.startswith('F') else '透视机位')
        p.text(x+36,y+h/2,tx,'NM',10.84,p.silver,'c',s=1.2,rot=90)
        p.text(x+w-33,y+h/2,'KÖLNER DOM   /   '+k,'GB',11.6,p.silver,'c',s=1.24,rot=270)
@draws('tour')
def tour(p,index):
    title,ks=tourgroups[index]
    p.header(title,'建筑走读    /    '+suff(index+1),right=suff(index+1)+'    /    28')
    if len(ks)==2:
        p.line(540,143,540,685,THIN,.53)
        for j,k in enumerate(ks):
            x=X+j*510;w=470
            drawing(p,k,x,137,w,357)
            camera_info(p,k,x,522,w)
            body=para(k)
            z=fitzsize(body,'SL',w,14.73,4,minimum=13)
            p.lines(x,565,w,body,'SL',z,INK,23.43,limit=4)
            references(p,k,x,681,w)
    else:
        k=ks[0];d=tournotes.tour[k]
        sc,f,nm,settings0,kind,lens=settings(k)
        if k in ('T3','C1','B6'):
            x=663
            hero={'T3':'r29','C1':'r10','B6':'r34'}[k]
            p.frame(hero,X-5,135,584,554,'contain')
            p.text(x,188,k,'GB',51,RUST,s=.92)
            p.text(R,183,'场景  %02d    /    第 %d 帧'%(sc,f),'NM',13.33,MUTE,'r')
            p.line(x,208,R,208,THIN,.67)
            p.text(x,253,nm,'S',23.76,INK,s=.35)
            p.text(x,286,d['r'],'NB',13.4,TEAL)
            p.stack(x,339,R-x,[d['a'],d['b'].replace('切到「屋架」','到场景 13')],'SL',16.23,INK,27.25,12.5,510)
            p.text(x,557,kind+'    /    '+lens,'NM',13.42,MUTE)
            p.line(x,581,R,581,THIN,.71)
            p.chip(hn(d['y']),x,621,R-x,plan[hn(d['y'])]['label'],prefix=str(d['y']),size=14.35)
            p.chip(sn(d['study']),x,666,R-x,size=14.37)
        else:
            assert k=='F3'
            p.frame('r12',X,144,675,407,'contain')
            p.frame('F3',754,144,276,407,'contain')
            camera_info(p,'F3',X,581,675)
            p.lines(X,625,675,para('F3'),'SL',15.9,INK,25.54,limit=3)
            p.text(754,581,'F1  /  第 120 帧','NM',14.59,RUST)
            p.lines(754,622,275,'右图沿案桌的中线正看，用同一台相机对照上页的北塔残片。','N',14.2,MUTE,23.15,limit=3)
    refs=list(dict.fromkeys([w for k in ks for w in tournotes.tour[k]['refs']]))
    p.foot(refs,label='平面定位   '+pageof('floormap'),target='floormap',extra='场景索引   '+pageof('scenes0'))
    p.go('scenes0',683,719,170,28)
@draws('phase')
def phase(p,num):
    if num==1:
        p.header('同一件构件，两个时间','分期着色','场景 10 中有 1,480 件物体。第 1 帧按它们首次进入模型的时期着色，第 97 帧按最近一次进入的时期着色。')
        for i,(tag,title)in enumerate([('P1','首次可见'),('P1_97','最近一次进入')]):
            x=X+503*i;p.frame(tag,x,167,477,311,'cover',.5,.42)
            p.htag(x,502,'P1',title+'    /    第 '+str([1,97][i])+' 帧')
        c1=Counter(v['start']for v in meta.values());c2=Counter(v['last']for v in meta.values())
        for j,(_,period,label,col)in enumerate(ages):
            x=X+(j%2)*503;y=551+39*(j//2)
            p.rect(x,y-12,24,13,'#'+col)
            p.text(x+39,y,period,'NM',13.46,INK,s=.19)
            p.text(x+161,y,label,'NM',13.46,INK)
            p.text(x+472,y,'%d   /   %d'%(c1[j],c2[j]),'M',13.33,TEAL,'r')
        p.lines(X,674,PW,'右列数字依次为两种分期下的件数。共有 194 件改色，涵盖重装、位置变化和战后复建。颜色无法给每一块原石断年。','N',13.72,MUTE,limit=1)
    else:
        p.header('从高处辨认复建与换件','分期着色','把摄影机固定在 P4，来回切换两帧。高窗、拱壳与外侧扶壁可能在不同的时刻回到模型中。')
        for i,(k,s)in enumerate([('P2','南侧立面    /    1'),('P3','向下看扶壁    /    1'),('P4','高拱最早出现    /    1'),('P4_97','高拱再度合拢    /    97')]):
            a=X+i%2*499;b=166+i//2*269
            p.frame(k,a,b,481,221,'contain' if i<2 else 'cover',bg='#ECE6DA' if i<2 else None)
            p.htag(a,b+24+221,k[:2],s+' 帧')
    p.foot('C H W W3',label='分期用的是模型显隐区间，点击本行看构件索引的读法。',target='scriptb',extra='场景 10   /   P1–P4')
@draws('expand')
def expand(p,i):
    if i==1:
        p.header('一座建筑分成三十五组','构造分解','场景 11 的三十五个父级物体控制可见构件的位移。各组在第 239 帧全部展开，停留到第 301 帧。')
        for j,k in enumerate(['X2_1','X2_43','X2_93','X2_139','X2_183','X2']):
            x=X+j%3*333;y=168+j//3*264
            p.frame(k,x,y,314,215,'contain',bg='#ECE7DB')
            p.htag(x,y+238,'X2',['原位   001','基台   043','西端   093','外墙   139','低拱与扶壁   183','完整分解   239'][j])
    elif i==2:
        p.header('检查构件分离方向','构造分解','每个编号对应一个父级物体。数值是完全展开时的位移向量，依次为东、北、上三个方向，单位为米。')
        for j,code in enumerate(layers):
            col=j//18;a=X+501*col;y=194+j%18*28.56
            tr=next(l['travel'] for l in meta.values() if l['code']==code)
            p.text(a,y,suff(j+1),'M',12.23,RUST)
            p.text(a+43,y,code,'NM',13.57,INK,w=240)
            for i,v in enumerate(tr):
                p.text(a+318+79*i,y,('%g'%v).replace('-','−'),'M',13.34,TEAL if v else MUTE,'r')
            p.line(a,y+9.5,a+477,y+9.5,THIN,.38)
    else:
        p.header('屋架、屋皮和拱顶','构造分解','先从 X1 和 X3 找出高拱与屋架，再用 X4 俯看双塔。X5 把镜头移到东端，能分清几层结构的上下关系。')
        for j,k in enumerate('X1 X3 X4 X5'.split()):
            x=X+j%2*498;y=162+j//2*265
            p.frame(k,x,y,355,238,'contain',bg='#ECE7DB')
            p.text(x+371,y+46,k,'GB',27,RUST)
            p.lines(x+371,y+82,103,si[k][1],'NM',14.67,INK,22.7,limit=3)
            p.lines(x+371,y+161,108,['反看东端小堂','沿轴线排列的跨','核对出挑方向','看清铅板厚度示意'][j],'N',12.82,MUTE,20,limit=4)
    p.foot(label='拆解位移只为讲解空间关系。第 481 帧全部回到原位。',extra='场景 11   /   X1–X5')
