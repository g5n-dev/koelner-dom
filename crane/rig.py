"""Beams, transmission and reeving for the south tower demonstration."""
from housing import *

def jib():
    p=Shape();u0=mo.INCLINE
    a=point(mo.place(A));b=point(mo.place(B))
    d=unit(b-a);e=unit(cross(d,Y))
    def loc(x,t=0.,s=0.):
        return a+d*((x-a[0])/d[0])+e*t+Y*s
    # Two lateral stringers guard the pulleys. A lower, central member carries the braces.
    for i in (-1,1):
        p.heft(loc(-1.611,-.053,i*.297),loc(B[0]+.32,-.053,i*.297),.328,.263,'oak',.019)
        p.heft(loc(.17,-2.964,i*.47),loc(7.221,-.152,i*.297),.325,.31,'beam',.018)
        p.heft(loc(-3.285,-1.949,i*.412),loc(.057,-.143,i*.46),.248,.227,'sap',.015)
        p.heft(loc(-3.294,-2.042,i*.416),loc(.126,-2.869,i*.48),.249,.254,'beam',.017)
        p.heft(loc(-2.712,-2.273,i*.422),loc(-2.715,-1.791,i*.417),.141,.124,'oak',.01,False)
        for x in [-.638,.621,2.991,5.344,7.225,9.966,11.78,12.693,13.468]:
            p.box((0,0,0),(.176,.324,.403),'iron',.014,move(loc(x,-.049,i*.297))@pitch(-u0))
            for side in (-1,1):p.stud(loc(x,-.046,i*.297+side*.164),side*Y,.047,m='steel')
    p.heft(loc(.501,-.332),loc(12.453,-.332),.272,.212,'sap',.017)
    for side in (-1,1):
        p.heft(loc(-3.335,-2.15,side*.358),loc(.382,-2.923,side*.358),.242,.239,'oak',.019)
    for j in range(1,5):
        x=1.39*j
        top=loc(x,-.36)
        p.heft(top,loc(x,-2.96+(2.806*x/7.221)),.176,.181,'beam',.011)
    for zc in [11.879,14.329]:
        for x in (-.39,.41):
            p.box((x,-.409,zc),(.194,1.918,.273),'oak',.015)
            taper(p,(x,-.099,zc),.187,.119,Y)
            p.stud((x,-1.372,zc),-Y,.058)
        bracket(p,(0,0),zc,.61,.174,'iron')
    for j,(x,z) in enumerate([A,B]):
        p.rod((x,CY-.506,z),(x,CY+.506,z),.081,'steel',18)
        for side in (-1,1):
            prism_y(p,(x,CY+.435*side,z),[(-.055,.131),(.02,.133),(.039,.12)],'iron',10)
            p.stud((x,CY+.502*side,z),Y*side,.061,m='brass')
    p.freeze('吊臂 · 三根主木与斜撑',5,role='前端悬出两根侧材，中间为下部支木。旧吊臂曾多次改换，本展件不采用 1842 年珠饰与木鹰。')
def wheel():
    x,z=LIFT
    m=Shape()
    prism_y(m,O,[(-2.954,.148),(-2.839,.156),(-2.62,.158),(-2.5,.186),(2.5,.186),(2.62,.158),(2.839,.156),(2.954,.148)],'beam',16,False)
    for side in (-1,1):
        bracket_pos=side*2.827
        prism_y(m,(0,bracket_pos,0),[(-.057,.167),(.052,.167)],'steel',16)
        m.rod((0,side*2.843,-.23),(0,side*2.843,.23),.033,'iron',8)
    drum=mo.RAD
    prism_y(m,O,[(-1.225,.269),(-1.17,.297),(-1.149,drum-.021),(-.383,drum-.021),(-.36,.302),(-.285,.295)],'oak',32)
    for y in [-1.176,-.366]:
        prism_y(m,O,[(y-.03,.323),(y,.337),(y+.032,.32)],'iron')
    for y in (-.05,.842):
        taper(m,(0,y,0),.21,.075,Y)
    start=mo.Y0
    prism_y(m,O,[(-1.32,.297),(-1.306,.322),(-1.075,.318),(-1.04,.293)],'iron',24)
    m.freeze('踏轮横轴与主卷筒',6,lambda c:move((x,0,z))@pitch(c['phi']))
    for index in range(2):
        w=Shape()
        yc=mo.Y_WHEEL*(2*index-1)
        for side in (-1,1):
            y=.477*side
            # Sawed rim segments, with separate lap plates on the two cheeks.
            for j in range(13):
                a=j*tau/13+.002;b=(j+1)*tau/13-.002
                arc=np.linspace(a,b,7)
                edge=[(r*cos(k),r*sin(k))for r,arr in [(TYRE-.123,arc[::-1]),(TYRE+.111,arc)]for k in arr]
                # Outer arc CCW about the -Y axis.
                corners=[(a,y,b)for a,b in edge]
                w.plate([(a,y+.053,b)for a,y,b in corners],[(a,y-.053,b)for a,y,b in corners],['beam','sap','oak'][j%3])
                M=pitch(-a)
                w.box((TYRE,y+.067*side,0),(.204,.028,.211),'iron',.009,M)
                for r in [TYRE-.066,TYRE+.069]:
                    w.stud((r,y+.088*side,0),side*Y,.027,M)
            for r in [TYRE-.096,TYRE+.082]:
                w.rim(O,r,.014,'honey'if r>TYRE else'pin',104,6,move((0,y-.044*side,0))@YAW)
        # Spokes at the back (inner face). Walkers enter from the open outer side.
        rear=.473 if index==0 else-.473
        for j in range(13):
            a=2*pi*j/13
            M=pitch(-a)
            w.heft((.174,rear,0),(2.017,rear,0),.159,.167,'sap',.009,False,tr=M)
            for r in [.323,1.864]:
                w.box((r,rear,0),(.098,.189,.189),'iron',.006,M)
                w.stud((r,rear-.099,0),-Y,.034,M)
            q=pitch(-a-tau/26)
            w.beam((1.045,rear,0),(1.697*cos(tau/13),rear,1.697*sin(tau/13)),.09,.087,'oak',.007,tr=M)
        prism_y(w,O,[(-.54,.216),(-.502,.278),(-.454,.287),(-.32,.246),(.31,.246),(.45,.289),(.518,.29),(.556,.214)],'oak',16,False)
        for y in (-.376,.375):
            taper(w,(0,y,0),.274,.086,Y)
        for j in range(52):
            M=pitch(-j*tau/52)
            w.box((TYRE+.051,0,0),(.101,1.003,.231),'honey'if j%3 else'sap',.009,M)
            for y in (-.399,.399):
                w.stud((TYRE+.101,y,0),X,.023,M,m='pin')
            if j%2==0:
                w.box((TYRE-.013,0,0),(.038,.892,.044),'oak',.008,M)
            if j%13==0:
                w.box((TYRE+.105,0,0),(.006,.627,.041),'marker',.002,M)
        w.freeze(('近侧'if not index else'远侧')+'踏轮 · 横铺板与踏条',6,
                 lambda c,y=yc,i=index:move((x,y,z))@pitch(c['phi']+(.75*mo.TREAD if i else 0)-.394-.60*mo.TREAD+pi/2))
    # The helix is built as a stack of short, rigid, tapered tubes in the drum frame.
    # New rope enters from the tangent. Downstream helix moves with the drum surface.
    coil=Shape()
    arc=np.linspace(.0,tau*4.49,237)
    pts=[(mo.RAD*cos(t),-mo.PITCH*t/tau,-mo.RAD*sin(t))for t in arc]
    coil.tube(pts,.0217,'rope',10)
    coil.freeze('卷筒 · 螺旋卷绳',7,lambda c:move((x,c['cord_y'],z)),role='展示绳索沿卷筒移动。左圈进入卷筒挡边后遮蔽，未复原全长绳仓。')
def hollow(obj,y,width,r0,r1,m,n=40):
    # Circular opening keeps the fixed axle and turning pulley separate.
    loops=[]
    for off,r in [(-width/2,r1),(width/2,r1),(width/2,r0),(-width/2,r0)]:
        loops.append(obj.pts([(r*x,r*b,off+y)for x,b in circle(n)],YAW))
    for j,lo in enumerate(loops):obj.bridge(lo,loops[(j+1)%4],m,j*.25,(j+1)*.25,j in (0,2))
def sheave(name,center,r,pos,group=7):
    w=Shape()
    for i in range(8):
        M=pitch(i*pi*.25)
        w.box((r*.60,0,0),(.61*r,r*.312,r*.157),'honey'if i%2 else'oak',.007,M)
    for j in (-1,1):
        y=j*r*.137
        hollow(w,y+j*r*.0455,r*.091,.686*r,.952*r,'sap')
        for i in range(8):
            a=i*pi*.25
            w.stud((.745*r*cos(a),.231*r*j,.745*r*sin(a)),Y*j,r*.060,m='steel')
        w.rim(O,r*.97,r*.055,'iron',40,9,move((0,j*r*.186,0))@YAW)
    w.rim(O,r-.049*(r/R),.026*(r/R),'groove',40,9,YAW)
    hollow(w,0,.612*r,r*.259,.352*r,'iron',32)
    for side in (-1,1):hollow(w,side*.245*r,r*.051,r*.27,r*.393,'brass',32)
    w.freeze(name,group,lambda c:move(mo.place(center))@pitch(pos(c)))
def line(name,driver,rad=.0215,mat='rope',group=7,length=1.,twist=False):
    part=Shape()
    part.rod(O,Z,rad*(.795 if twist else 1),mat,10)
    if twist:
        nturns=length/(rad*10.65)
        n=max(12,round(10*nturns))
        for j in range(3):
            path=[(rad*.514*cos(f*tau*nturns+j*tau/3),rad*.514*sin(f*tau*nturns+j*tau/3),f)for f in np.linspace(0.,1.,n+1)]
            pt=np.array(path)*[1,1,length]
            strand=Shape()
            strand.tube(pt,.516*rad,mat if j else ('hemp'if mat=='rope'else'sap'),6)
            part.merge(strand,T(z=(0,0,1/length)))
    def orient(c):
        a,b=driver(c)
        return shaft(a,b,ref=Y,stretch=True)
    part.freeze(name,group,orient)
def mainline():
    a=mo.INCLINE+pi/2
    sheave('轴旁 · 上导轮',A,R,lambda c:-c['free']/R)
    sheave('臂端 · 定滑轮',B,R,lambda c:-c['free']/R)
    # Constant wrap from the upper-left tangent to the jib. A variable final arc follows.
    g=Shape()
    for cen,t0,t1 in ((A,pi,a),(B,a,0)):
        g.tube([mo.place(mo.point(cen,R,k))for k in np.linspace(t0,t1,33)],.0216,'rope',9)
    g.freeze('主索 · 绳槽包角',7)
    g=Shape();p=mo.place(mo.point(A,R,a));q=mo.place(mo.point(B,R,a))
    u=unit(point(q)-p);normal=cross(u,Y)
    g.rod(p,q,.016,'rope',10)
    for k in range(3):
        route=[]
        for f in np.linspace(0,1,665):
            ang=f*tau*65+k*tau/3
            route.append(point(p)+f*(point(q)-p)+.011*(cos(ang)*Y+sin(ang)*normal))
        g.tube(route,.01085,'rope'if k else'hemp',6)
    g.freeze('主索 · 吊臂上沿',7)
    line('主索 · 横轴至导轮',lambda c:((LIFT[0]+mo.RAD,c['cord_y'],LIFT[1]),mo.place(mo.point(A,R,pi))),length=11.592,twist=True)
    line('主索 · 臂端至吊环',lambda c:(mo.place(c['tangent']),mo.place(c['q'])),length=14.318,twist=True)
    for j in range(4):
        def arc(c,n=j):
            u=min(-.00013,c['slope'])
            return tuple(mo.place(mo.point(B,R,u*k*.25))for k in (n,n+1))
        line('主索 · 随载荷改变的包角 %d'%(j+1),arc)
    for j in range(3):
        for side in range(3):
            g=Shape();h=.162
            for zc,m,r in [(0,'marker',.0288),(.066,'bone',.0298),(-.066,'bone',.0298)]:
                g.rod((0,0,zc-(.079 if not zc else.009)),(0,0,zc+(.079 if not zc else .009)),r,m,14)
            def marks(c,j=j,side=side):
                if side==0:
                    bottom=v(LIFT[0]+mo.RAD,c['cord_y'],LIFT[1]);top=point(mo.place(mo.point(A,R,pi)))
                    u=unit(top-bottom)
                    return shaft(bottom+(3.91+2.881*j-c['travel'])*u,top)
                if side==1:
                    return shaft(point(p)+(4.267+j*4.754-c['free'])*unit(point(q)-p),q)
                bottom=point(mo.place(c['q']));top=point(mo.place(c['tangent']))
                return shaft(bottom+(1.791+j*4.331)*unit(top-bottom),top)
            g.freeze('主索 · 麻绳记号 %d.%d'%(side+1,j+1),7,marks)
def stone():
    o=Shape()
    o.box((0,0,-mo.DROP),(1.22,.754,mo.HEIGHT),'buff',.018)
    rng=random.Random(1322)
    for i in range(97):
        x=-.574+i*.0118;z=-mo.DROP
        start=z-.246+rng.random()*.062
        f=rng.random()*.044
        o.tube([(x,-.3771,start),(x+.023,-.3771,start+.21),(x+.034,-.3771,z+.221-f)],[.0006,.00186,.0004],'chisel',4)
    for j in (-1,1):
        prism_y(o,(0,j*.377,-mo.DROP-.018),[(-.006,.068),(.006,.068)],'grey',14)
    for i in (-1,1):
        o.tube([(.6099,i*.317,-mo.DROP-.214),(.611,i*.317,-mo.DROP+.217)],.0043,'chisel',5)
        o.tube([(-.582,.305*i,-.8788),(.582,.305*i,-.8788)],.0035,'chisel',6)
    def mark0(seq):
        o.tube([(x,-.3792,z-mo.DROP)for x,z in seq],.006,'pin',7)
    mark0([(.315,.085),(.445,.085),(.363,.198),(.363,-.092),(.426,-.092)])
    mark0([(.319,-.032),(.41,.014)])
    def hang(c):return move(mo.place(c['q']))@pitch(-c['sway'])
    o.freeze('落料石 · 夹孔、凿痕与自绘记号',8,hang,role='独立示意的矩形石料。两面设夹孔，底面在末帧接触两根垫木。')
    p=Shape()
    p.rim((0,0,0),.092,.021,'steel',32,9,YAW)
    p.rod((0,0,.025),(0,0,.232),.026,'hemp',12)
    for i in range(7):p.rim((0,0,.093+i*.017),.033,.0089,'rope',16,6)
    for side in (-1,1):
        points=[(0,side*.055,-.03),(0,side*.12,-.19),(0,side*.262,-.428)]
        p.tube(points,.018,'hemp',8)
        # The rope passes through the clamp eye and returns beside the standing end.
        x=.027*side
        p.tube([(0,side*.244,-.407),(x,side*.256,-.428),(x+.052,side*.257,-.412),
                (x+.061,side*.221,-.346),(x+.04,side*.184,-.296),(0,side*.145,-.229)],.0152,'hemp',9)
        for j in range(4):
            start=v(.01,side*(.129+j*.012),-.201-j*.02)
            p.rod(start,start+v(0,side*.01,-.014),.029,'rope',14)
        # Two crossed steel arms meet at the pivot. End pins enter opposite mortises.
        path=[(x,side*.254,-.376),(x,side*.244,-.475),(x,0,-.677),(x,-side*.387,-.789),
              (x,-side*.439,-.874),(x,-side*.453,-1.094),(x,-side*.439,-1.153),(x,-side*.373,-1.165)]
        for a,b in zip(path,path[1:]):
            p.beam(a,b,.043,.056,'iron',.006,ref=X)
        for z in path[2:-1]:p.ball(z,(.024,.032,.032),'iron',10,6)
        p.rim(O,.064,.016,'steel',24,7,move((x,side*.252,-.409))@pitch(pi/2))
        p.rod((x,.37*side,-1.162),(x,.456*side,-1.162),.029,'steel',12)
    p.rod((-.092,0,-.677),(.089,0,-.677),.051,'steel',16)
    p.stud((.085,0,-.677),X,.048,m='brass')
    p.freeze('石钳 · 交叉钳臂与销轴',8,hang,role='吊钳随石料摆动。夹装方式取自同类工具，未按科隆实物复刻。')

def guy():
    # Guy line redirected above the platform so that it clears the stonework.
    o=Shape()
    for side in (-1,1):
        y=CY+.388*side
        x=C[0]
        o.heft((x,y,4.405),(x,y,C[1]+.272),.196,.204,'sap',.014)
        o.heft((x-1.58,y,4.709),(x,y,C[1]-.431),.176,.192,'beam',.012)
        o.box((x-.597,y,4.739), (1.613,.25,.068),'oak',.009)
        o.box((x,y,D[1]),(.313,.241,.296),'iron',.015)
        o.box((x,y,C[1]),(.302,.235,.331),'iron',.012)
        for zc in (C[1]-.259,D[1]+.23,D[1]-.245):
            o.box((x,y,zc),(.232,.249,.073),'iron',.006)
            o.stud((x+.119,y,zc),X,.025)
        for zc in (C[1],D[1]):
            o.stud((x,y+.129*side,zc),Y*side,.054,m='steel')
    o.rod((x,CY-.53,C[1]),(x,CY+.53,C[1]),.041,'steel',14)
    o.beam((x,CY-.61,C[1]+.243),(x,CY+.61,C[1]+.243),.116,.143,'beam',.01,ref=X)
    o.freeze('牵引索 · 三角支座',9)
    sheave('牵引索 · 导向轮',C,S,lambda c:-c['pull_in']/S,9)
    o=Shape()
    prism_y(o,O,[(-.663,.064),(-.453,.066),(-.293,.066),(-.263,.187),(-.222,.135),(.222,.135),(.263,.187),(.292,.072),(.589,.063)],'beam',24)
    for j in (-1,1):taper(o,(0,.248*j,0),.196,.054,Y)
    for j in range(-6,7):
        o.rim(O,.145,.014,'new' if j%4 else'hemp',36,7,move((0,j*.032,0))@YAW)
    # Crank pin sits in front of the windlass and rotates with the axle.
    o.box((.126,-.632,0),(.372,.049,.062),'steel',.008)
    o.rod((.272,-.633,0),(.272,-.914,0),.019,'iron',12)
    o.rod((.272,-.673,0),(.272,-.889,0),.027,'honey',14)
    o.rod((.272,-.899,0),(.272,-.929,0),.035,'brass',10)
    o.freeze('牵引索 · 手柄与小卷筒',9,lambda c:move(mo.place(D))@pitch(c['wind']))
    o=Shape()
    o.rod((C[0]-S,CY,D[1]),(C[0]-S,CY,C[1]),.015,'new',10)
    o.tube([mo.place(mo.point(C,S,k))for k in np.linspace(pi,1.36,25)],.015,'new',9)
    o.freeze('牵引索 · 竖向段',9)
    for j in range(5):
        def arc(c,n=j):
            a=1.36;b=c['guy_angle']
            return tuple(mo.place(mo.point(C,S,a+(b-a)*k/5))for k in (n,n+1))
        line('牵引索 · 上部包角 %02d'%(j+1),arc,.015,'new',9)
    for j in range(12):
        line('牵引索 · 斜段 %02d'%(j+1),lambda c,j=j:tuple(mo.place(c['pull'][k])for k in (j,j+1)),.015,'new',9)
def construct():
    GROUPS.clear()
    for fun in (base,tower,cladding,jib,wheel,mainline,stone,guy):fun()
    return GROUPS

