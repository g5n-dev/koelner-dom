from book.spatial import *
from book.tech import source,direct
from math import acos,tan
@draws('methodindex')
def methodindex(p,_):
 p.start(True);p.head('建模原理表')
 p.frame('@westfront_night',614,78,410,609,'contain')
 p.text(X,130,'七个可以复算的问题','S',34.2,FROST,s=.87)
 p.lines(X,175,487,'轴网决定拱的宽度，半径决定尖拱的曲线。再把曲线转成曲面、转动成塔冠。每一节都可以在交付脚本中找到对应的表达式。','SL',15.65,SOFT,26.66,limit=3)
 p.line(X,270,551,270,BRASS,.89)
 for i,z in enumerate(method.lessons):
    y=313+i*51.68;k=mn(i+1)
    p.text(X,y,suff(i+1),'M',14.4,BRASS)
    p.text(98,y,z[0],'NM',13.25,SOFT)
    p.text(226,y,z[1],'NM',14.64,FROST,s=.16,w=269)
    p.text(548,y,pageof(k),'M',13.66,p.accent,'r')
    p.line(X,y+17,551,y+17,DLINE,.62)
    p.go(k,X-2,y-24,508,39)
 p.foot(label='图中的米数与无量纲参数用于解释建模过程，尺寸均以数字标注为准。',extra='建模原理    /    07')
def field(p,x0,y0,w,h,dx=26,c='#DBE1D7'):
 for j in range(int(w/dx)+1):p.line(x0+j*dx,y0,x0+j*dx,y0+h,c,.37)
 for j in range(int(h/dx)+1):p.line(x0,y0+j*dx,x0+w,y0+j*dx,c,.37)
def hint(p,x,y,t,c=TEAL):
 p.rect(x-4,y-15,8+width(t,'NM',12.26),21,PAPER)
 p.text(x,y,t,'NM',12.26,c)
def math1(p):
    x=48;y=342;d=3.376
    field(p,50,170,488,337,25)
    f=cutmap(p,2026,x,y,d,fill=INK)
    for x0 in [23.9,33.22,40.86,48.50,56.14,63.78,71.80,86.60,94.40,101.72,109.04,116.36]:
        a=f(x0,0)[0];p.line(a,y-99,a,y+102,BLUE,.49,[4,2])
    for offset in [0,7.4,15.45,23.025,-7.4,-15.45,-23.025]:
        p.line(49,y-d*offset,449,y-d*offset,RUST,.55,[5,3])
    for t in range(-90,91,30):
        a=t*pi/180
        p.line(*f(120.35,0),*f(120.35+24*cos(a),24*sin(a)),RUST,.69)
    for t,lab,dy in [(79.2,'X = 79.20',-163),(120.35,'C',-112)]:
        a,b=f(t,0)
        p.circle(a,b,4.8,RUST,PURE,.78)
        p.line(a,b-5,a,b+dy+17,RUST,.78)
        hint(p,a-18,b+dy+10,lab,RUST)
    dim(p,f(23.9,0)[0],476,(71.8-23.9)*d,'47.90 m')
    hint(p,69,205,'北向  +Y')
    hint(p,417,478,'东向  +X')
    p.text(X,558,'交叉部与后殿的两个中心','S',20.1,INK)
    p.text(X,595,'(79.20, 0)        C = (120.35, 0)','M',15.86,RUST)
    p.lines(X,637,486,'放射段围绕 C 展开。直段与扇形段相交时，线网的连接顺序和点位本身同样重要。','N',14.1,MUTE,23.3,limit=2)
def math2(p):
 x=285;y=463;unit=51;a=3;h=5;r=(a*a+h*h)/(2*a)
 fld=unit*r
 field(p,52,164,477,354,25.5)
 C1=(x+unit*(r-a),y);C2=(x-unit*(r-a),y)
 p.line(x,161,x,504,THIN,.87,[4,4])
 for t in [C1,C2]:
    p.line(*t,x,y-unit*h,RUST,.91)
 p.line(x-4*unit,y,x+4*unit,y,INK,.74)
 for j in (-1,1):
    m=x+j*unit*(a-r)
    for dx,w,c in [(0,2.19,INK),(.18,.87,RUST),(.28,1.36,TEAL),(.43,.83,TEAL)]:
        u=acos((r-a)/(r+dx));rr=unit*(r+dx)
        pts=[(m+j*rr*cos(u*t/80),y-rr*sin(u*t/80))for t in range(81)]
        p.path(pts,c,w)
    p.circle(m,y,3.82,RUST,PURE,.89)
    p.circle(x+j*unit*a,y,3.72,INK,PURE,.84)
 p.circle(x,y-h*unit,3.9,INK,PURE,.85)
 p.text(C1[0]-4,y+21,'C1','M',11.9,RUST,'r')
 p.text(C2[0]+4,y+21,'C2','M',11.9,RUST)
 dim(p,x-3*unit,y+41,6*unit,'2a = 6 m')
 dim(p,65,y-5*unit,5*unit,'h = 5 m',True)
 hint(p,339,335,'R',RUST)
 hint(p,301,220,'拱顶',TEAL)
 p.text(X,552,'双圆心尖拱的内轮廓','S',19.6,INK)
 p.text(X,594,'R = (a² + h²) / (2a) = 17 / 3 m','NM',16.57,RUST)
 p.lines(X,637,482,'从 C1 画左半弧。最外一道线脚沿同一圆心向外增加 0.43 米。图上的四条弧共用同一条起拱线。','N',14.05,MUTE,23.38,limit=2)
def math3(p):
    # Wire diagram. Re-evaluate a pair of half webs using vault() from the model.
    w,d=7.64,14.8;S=31.764;H=43.35
    co=cos(.68);si=sin(.68)
    def world(x,y,z):
        u=co*x-si*y
        v=si*x+co*y
        return (287+u*24.11,443-v*10.18-(z-33.6)*22.13)
    def surf(a,b,u,v):
        sp=hypot(a[0]-b[0],a[1]-b[1])
        m=((a[0]+b[0])/2,(a[1]+b[1])/2)
        e=H-(.155 if sp<11 else .16);h=36.72 if sp<11 else S
        k=min(.988,(.5*sp/(e-h))**2)
        def f(q):return sqrt(max(0,u*(1+q-u*q)))
        z0=h+(e-h)*f(k)
        z1=S+(H-S)*f(.872)
        z=z0+(z1-z0)*v+.168*sin(v*pi)*sin(u*pi)
        return world(*(a[i]*(1-u)+m[i]*u*(1-v)for i in (0,1)),z)
    pts=[(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]
    for a in pts:
        b=world(*a,31.764);c=world(*a,30.7)
        p.line(*b,*c,THIN,.72)
    p.path([world(*q,30.7)for q in pts],THIN,.61,closed=True)
    # Upper vertex is shared; shaded facets are separated for legibility.
    rows=[]
    for i in (1,2,0,3):
        a,b=pts[i],pts[(i+1)%4]
        for l,r in [(a,b),(b,a)]:
            v=[[surf(l,r,1-cos(i*pi/32),j/6)for j in range(7)]for i in range(17)]
            for ii in range(16):
                for j in range(6):
                    q=[v[ii][j],v[ii][j+1],v[ii+1][j+1],v[ii+1][j]]
                    rows.append((sum(y for x,y in q),q,['#C4D8D2','#E0E6D9','#F0DFC7','#E2C8AB'][i]))
    for _,q,c in sorted(rows):p.path(q,BLUE,.39,c,True)
    for i,(a,b)in enumerate(zip(pts,pts[1:]+pts[:1])):
        p.path([surf(a,b,1-cos(j*pi/80),1)for j in range(41)],RUST,1.58)
        if i in (0,3):
            for a1,b1 in [(a,b),(b,a)]:p.path([surf(a1,b1,1-cos(j*pi/80),0)for j in range(41)],INK,1.26)
    p.circle(*world(0,0,H),4.1,RUST,PAPER,1)
    hint(p,297,208,'拱心  43.35',RUST)
    p.text(X,579,'7.64 × 14.80 m','GB',22.8,TEAL)
    p.lines(X,612,473,'高区矩形跨的取样示意。橙线为对角肋，细线为插值网格。曲面内部再叠加 0.168 sin(πu) sin(πv) 米的隆起，四条参数边界上的附加高度为零。','N',14.24,MUTE,23.5,limit=3)
def math4(p):
    x=177;y=530;d=6.54;lo=97.25;hi=149.22
    def r(z):return 7.43-(z-lo)*(7.43-.773)/(hi-lo)
    def pt(k,z,a=0):
        return (x+r(z)/cos(pi/8)*cos((k+.5)*pi/4)*d,y-(z-lo)*d)
    for k in range(4):p.line(*pt(k,lo),*pt(k,hi),INK,1.14)
    for z in [97.25,100.41,106.93,112.67,117.87,122.44,126.49,132.68,149.22]:
        p.line(*pt(3,z),*pt(0,z),TEAL,.9)
    for i,z in enumerate([149.22,123.235,97.25]):
        cx=426;cy=[188,309,458][i]
        h=10.77*r(z);m=h/cos(pi/8)
        poly=[(cx+m*cos((j+.5)*pi/4),cy+m*sin((j+.5)*pi/4))for j in range(8)]
        p.path(poly,INK,1.05,'#DFEAE2',True)
        p.line(*pt(0,z),cx-h-13,cy,THIN,.58,[4,3])
        p.circle(cx,cy,h,None,TEAL,.84)
        p.line(cx,cy,cx+h,cy,RUST,1.55)
        p.circle(cx,cy,1.68,RUST)
        p.text(cx,cy+h+21,'%.3f m'%r(z),'M',12.21,RUST,'c')
    dim(p,76,y-(hi-lo)*d,(hi-lo)*d,'51.97 m',True)
    p.text(X,590,'a = r tan(π/8)         R = r / cos(π/8)','NM',16.9,TEAL)
    p.lines(X,632,490,'r 是内切半径，a 是每面的半宽，R 是角点到中心的距离。右侧三幅水平截面共用另一放大比例。','N',14.04,MUTE,23.4,limit=2)
def math5(p):
    p.frame('r15',X,153,490,255,'cover',.64,.31)
    for i,(a,b,c)in enumerate([('表面底色','0.29','大块色差'),('石粒','6.00','混合到底色'),('孔隙','46.00','凹凸法线'),('风化','1.05','方向性冲刷')]):
        y=453+i*52
        p.line(X,y-26,539,y-26,THIN,.54)
        p.text(X,y,a,'NM',14.28,INK)
        p.text(258,y,b,'M',14.39,RUST,'r')
        p.arrow(288,y-5,65,TEAL);p.text(390,y,c,'N',14.07,MUTE)
    p.lines(X,663,487,'上表为石材噪声节点的缩放值。风化层的坐标还要乘 (1.1, 1.1, 0.105)，使纹路沿竖向拉长。','N',13.68,MUTE,22.74,limit=2)
def math6(p):
    p.frame('Z05',X,149,236,185,'contain',bg='#D5D4D1')
    p.frame('Z06',301,149,236,185,'contain',bg='#D5D4D1')
    for i,(k,s)in enumerate([('R05','十九世纪初的木架'),('R06','1883 年起的铁架')]):p.htag(50+251*i,361,k,s)
    p.text(X,416,'场景 01 的显隐切换','S',19.4,INK)
    p.line(X,434,537,434,THIN,.58)
    for i,v in enumerate([2815,2816,2817,2818]):
        x=143+100*i
        p.text(x+38,467,str(v),'M',13.54,MUTE,'c')
        for j in range(2):p.rect(x,488+44*j,78,27,(RUST if j==0 else TEAL) if i//2==j else '#E5E4D9')
    p.text(X,507,'冷杉','NB',13.6,RUST);p.text(X,550,'铁架','NB',13.6,TEAL)
    p.line(331,449,331,573,INK,.71,[5,4])
    p.lines(X,616,484,'第 2816 帧到第 2817 帧，冷杉和铁架各有两件物体交替。两帧的网格物体数相同，展开面数相差 3,016。只核对件数会漏掉这个变化。','N',14.27,MUTE,23.76,limit=3)
def math7(p):
    for i,(y,t,k)in enumerate([('157.22 m','南塔 · 十字花','!p23a'),('157.18 m','北塔 · 十字花','!p23b')]):
        x=X+247*i
        p.frame(k,x,156,239,204,'contain',bg=DEEP)
        p.text(x+119,396,t,'NM',15.07,INK,'c')
        p.text(x+119,429,y,'M',15.5,TEAL,'c')
        p.path([(x+119,452),(x+119,476),(294,500)],RUST,1.15)
    p.rect(172,500,244,44,None,RUST,.8)
    p.text(294,527,'capstone · 066','M',15.1,RUST,'c')
    p.text(X,591,'两个物体，共用一份网格','S',19.5,INK)
    p.lines(X,630,484,'移动南塔的物体只改它自己的位置。若进入编辑模式改动叶片，则两座塔都会变化。图中两件采用不同的观察角度。','N',14.11,MUTE,23.43,limit=3)
@draws('lesson')
def lesson(p,num):
 ix=num+1;t,title,lines,calls=method.lessons[num]
 p.header(title,'原理   '+suff(ix)+'    /    '+t,right=suff(ix)+'    /    07')
 globals()['math'+str(ix)](p)
 x=586;w=444
 p.line(563,148,563,679,THIN,.62)
 p.line(x,159,R,159,TEAL,.84)
 p.stack(x,197,w,lines,'SL',15.73,INK,26.29,13.85,510)
 p.line(x,534,R,534,THIN,.63)
 p.text(x,564,'脚本定位','NB',13.2,RUST,s=.8)
 lookup=[1495,498,1647,1225,303,5926,6238][num]
 p.text(R,565,'第 '+str(lookup)+' 行起','NM',12.26,MUTE,'r')
 tokens=calls.split();lines=['']
 for u in tokens:
    n=(lines[-1]+'   '+u).strip()
    if width(n,'M',12.3)>w:lines.append(u)
    else:lines[-1]=n
 for i,l in enumerate(lines):p.text(x,598+i*21,l,'M',12.3,INK)
 k=['axes','q09','q16','q22','q06',VIEW['R05'],'stage'][num]
 p.chip(k,x,676,w,plan[k]['label'],prefix='01' if ix==6 else None,size=13.53)
 p.foot(label='脚本使用公制单位。示意图为几何与编辑说明。',extra='原理目录   '+pageof('methods'))
 p.go('methods',675,715,179,34)

