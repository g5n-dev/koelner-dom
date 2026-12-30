"""Reconstructed two-level oak frame with an open section of the tower."""
from fabric import *
import motion as mo
from motion import A,B,C,D,LIFT,RAIL,STONE,FINISH,TYRE,R,S
CY=mo.Y
YAW=roll(-pi/2)   # local Z points in +Y
def prism_y(obj,p,profile,m,n=24,smooth=True):
    obj.lathe(O,profile,m,n,move(p)@YAW,smooth)
def taper(obj,p,r,w,axis,material='iron',n=14):
    cent=point(p);axis=unit(axis)
    obj.rod(cent-.5*w*axis,cent+.5*w*axis,r,material,n)
    for k in (-1,1):obj.rod(cent+k*.47*w*axis,cent+k*.54*w*axis,r*1.043,'steel',n)
def bracket(obj,p,z,r,h,m='iron',n=14):
    k=1.045
    obj.lathe((p[0],p[1],z),[(-h*.50,r*.96),(-h*.44,r*k),(-h*.37,r*k),(-h*.32,r),(h*.32,r),(h*.37,r*k),(h*.44,r*k),(h*.50,r*.96)],m,n)
def base():
    o=Shape()
    for p,size in [((.07,0,-.558),(10.84,10.84,.37)),((8.461,CY,-.558),(6.14,4.08,.37))]:
        o.box(p,size,'sill',.072)
        o.box((p[0],p[1],-.397),(size[0]-.038,size[1]-.038,.038),'brass',.012)
        o.box((p[0],p[1],-.345),(size[0]-.106,size[1]-.106,.096),'sill',.024)
    for i in range(21):
        o.box((-4.9+i*.5,-5.24,-.289),(.016,.16 if i%2==0 else .079,.011),'brass')
    for j in (-1,1):
        for k in (-1,1):o.box((j*4.594,k*4.594,-.238),(.783,.753,.187),'ash',.018)
    o.freeze('剖开展台与半米刻度',1,role='示意下层空间。展台前沿刻度间距半米。吊机按木架方向摆正，主工程中相对南塔斜放。')
    o=Shape();rng=random.Random(1410)
    def ashlar(p,d):
        o.box(p,d,rng.choice(['trachyte','ash','rubble','ash','trachyte']),.021)
    # Two stone jambs and a clipped, open arch in the tower fragment.
    for j in (-1,1):
        for k in range(9):
            h=.448;z=-.285+h*(k+.5)
            u=1.636 if k<5 else 1.727
            x=9.27+j*u
            for i in range(2):
                ashlar((x,CY-.664+1.328*i,z),(.988 if k<=4 else .813,1.314,h-.009))
        for face in (-1,1):
            y=CY+face*1.345
            for k in range(4):ashlar((9.27+j*1.62,y,-.266+.55*(k+.5)),(.919,.393,.535))
            o.box((9.27+j*1.62,y,1.944),(1.06,.481,.15),'ash',.019)
            for dx in (-.312,0,.312):
                o.lathe((9.27+j*1.62+dx,y+.191*face,0),[(-.28,.119),(-.21,.135),(-.14,.134),(.03,.078),(1.66,.075),(1.71,.12),(1.81,.129),(1.86,.121)],'trachyte',10)
    for i in range(17):
        a=pi*(i+.015)/17;b=pi*(i+.985)/17
        profile=[(9.27+r*cos(t),1.984+r*sin(t))for t,r in [(a,1.141),(a,1.461),(b,1.461),(b,1.141)]]
        o.plate([(x,CY+1.468,z)for x,z in profile],[(x,CY-1.468,z)for x,z in profile],'trachyte'if i%3 else'ash')
    for face in (-1,1):
        y=CY+face*1.352
        for r,m in [(1.143,'rubble'),(1.185,'trachyte'),(1.425,'ash'),(1.481,'trachyte')]:
            o.tube([(9.27+r*cos(i*pi/32),y+face*.116,1.984+r*sin(i*pi/32))for i in range(33)],.041,m,10)
        for i in range(5):
            x=7.62+i*.824
            o.box((x,y,3.576),(.788,.465,.312),'ash',.028)
            o.box((x,y,3.842),(.824,.511,.138),'trachyte',.015)
    for side in (-1,1):
        # Spandrel fill in two courses above the arch.
        for j0 in range(5):
            x0=j0*.26+.01;x1=x0+.249
            z=3.676
            prof=[(x0,1.984+sqrt(1.444**2-x0*x0)),(x1,1.984+sqrt(1.444**2-x1*x1)),(x1,z),(x0,z)]
            if side<0:prof.reverse()
            o.plate([(9.27+side*x,CY+1.32,z)for x,z in prof],[(9.27+side*x,CY-1.32,z)for x,z in prof],'ash')
    for z,w,h in [(3.768,3.27,.202),(3.961,3.42,.174),(4.137,3.49,.186)]:
        for j in range(4):ashlar((7.637+1.079*j,CY,z),(1.067,w,h))
    for side in (-1,1):
        for q in (0,1,2,3):
            o.box((7.686+q*1.053,CY+side*1.66,4.382),(1.039,.231,.292),'trachyte',.026)
    o.freeze('塔墙 · 洞口与叠涩',1,role='将塔顶一角抽象成剖开的石墙，展示落料关系。洞口、铺板及石缝为展示设定。')
    o=Shape()
    for i in range(4):
        y=CY+(i-1.5)*.81
        o.heft((3.228,y,4.385),(11.467,y,4.385),.278,.262,'beam',.018,ref=Z)
        o.heft((3.978,y,.48),(6.977,y,4.252),.205,.205,'oak',.013)
    for j in range(25):
        x=3.688+j*.317
        o.box((x,CY,RAIL-.096),(.31,3.338,.192),'sap'if j%3 else'honey',.012)
        for y in (-1.207,1.207):o.stud((x,CY+y,RAIL),Z,.028,m='iron')
    for i in (-1,1):
        x=FINISH+i*.391
        o.box((x,CY,(STONE+RAIL)/2),(.19,1.302,STONE-RAIL),'honey',.012)
        o.box((x,CY-.649,(STONE+RAIL)/2),(.162,.007,.087),'end',.003)
    for i in range(5):
        x=3.742+i*1.801;y=CY+1.569
        o.box((x,y,5.026),(.12,.126,1.46),'oak',.008)
        taper(o,(x,y,4.463),.092,.138,Z)
    for zc in (5.182,5.628):
        o.heft((3.443,CY+1.554,zc),(11.168,CY+1.554,zc),.113,.115,'oak',.009,ref=Z)
    o.freeze('外伸铺板与两块落石垫木',1)
def tower():
    stations=[(.03,4.61,.48),(5.05,3.49,.362),(10.92,2.211,.354)]
    for k in range(4):
        g=Shape();M=turn(k*pi/2)
        for h,r,w in stations:
            g.box((0,-r,h),(2*r+w,w,w),'beam',.026,M)
            for side in (-1,1):
                g.stud((side*(r-.043),-r-w*.5,h),-Y,w*.165,M)
            g.box((0,-r-w*.497,h),(.534,.037,w*.872),'iron',.005,M)
            for x in (-.191,.191):g.stud((x,-r-w*.554,h),-Y,.039,M)
        p0=(-4.60,-4.60,.175);p1=(-2.217,-2.217,11.162)
        g.heft(p0,p1,.375,.389,'oak',.024,tr=M)
        for h,r,w in stations:g.box((-r,-r,h+w*.464),(.536,.538,.118),'iron',.008,M)
        for level in (0,1):
            a,r,_=stations[level];b,s,_=stations[level+1]
            if k==1 and level==0:
                for side in (-1,1):g.heft((side*r,-r,a+.04),(side*(s-.12),-s,b),.203,.226,'sap',tr=M)
            else:
                for j in (-1,1):
                    g.heft((j*(r-.24),-r-.084*j,a+.114),(-j*(s-.089),-s-.084*j,b-.08),.18,.19,'beam' if j==1 else'oak',tr=M)
            for side in (-1,1):
                g.heft((side*(s-.01),-s-.10,b-1.118),(side*(s-1.276),-s,b-.115),.163,.158,'sap',pins=False,tr=M)
        g.freeze(['正面 · 交叉支撑','工作台侧 · 斜撑','背面 · 交叉支撑','后撑 · 交叉支撑'][k],2,role='两层木构架向上收细。面向工作台的一侧留空，横轴与踏轮位于下层。')
    g=Shape()
    for c in (-1,1):
        g.heft((.55*c,-4.689,.286),(.55*c,4.689,.286),.369,.37,'oak',.018,ref=Z)
        g.heft((-2.372,c*.613,10.82),(2.372,c*.613,10.82),.384,.395,'oak',.018)
        # Leave a clear opening for the descending hoist line at x=-1.257.
        g.heft((c*.688,-2.376,10.923),(c*.688,2.376,10.923),.328,.336,'beam',.018,ref=Z)
        g.heft((c*.554,-3.36,5.117),(c*.554,3.36,5.117),.257,.245,'beam',.013,ref=Z)
        g.heft((-3.535,2.875*c,5.093),(3.535,2.875*c,5.093),.208,.246,'beam',.011)
    g.heft((-4.68,0,.648),(4.68,0,.648),.56,.527,'sap',.022)
    for y in (-2.784,2.784):
        x=LIFT[0]
        g.heft((x,y,.12),(x,y,2.75),.29,.312,'oak')
        for i in (-1,1):
            g.heft((x+1.348*i,y,.25),(x,y,2.39),.185,.168,'beam',.013)
            g.box((x+i*.327,y,2.79),(.134,.3,.496),'iron',.014)
        g.box((x,y,2.524),(.92,.357,.178),'sap',.009)
        g.box((x,y,3.043),(.809,.351,.111),'oak',.01)
        prism_y(g,(x,y,LIFT[1]),[(-.223,.181),(-.197,.207),(.197,.207),(.223,.181)],'iron')
        for i in (-1,1):
            g.rod((x+i*.288,y,2.403),(x+i*.288,y,3.125),.034,'steel')
            g.stud((x+i*.288,y,3.121),Z,.047)
    g.freeze('承梁、木轴承与横轴支墩',2,role='承梁托住竖轴的铁座。踏轮横轴偏置于竖轴一侧，两端支承位置为推演。')
    g=Shape()
    g.box((0,0,.943),(.713,.663,.066),'iron',.024)
    for j in (-1,1):
        for k in (-1,1):g.stud((j*.271,k*.24,.974),Z,.042)
    g.lathe(O,[(.965,.275),(1.04,.267),(1.13,.181),(1.16,.189),(1.19,.18),(1.19,.111),(1.066,.086)],'steel')
    g.freeze('铰座 · 承盘',4,role='轴端圆头支在凹形承座里。图示转向结构，未模拟磨损与轴承反力。')
    p=Shape()
    p.lathe(O,[(1.239,.17),(1.38,.179),(5.28,.247),(10.89,.41),(16.47,.502)],'oak',24)
    p.lathe(O,[(1.052,.012),(1.084,.069),(1.137,.094),(1.209,.075),(1.275,.206),(1.36,.216)],'iron',18)
    for a in (0,.5*pi,pi,1.5*pi):
        M=turn(a)
        p.beam((.174,0,1.295),(.215,0,2.996),.04,.106,'iron',.005,tr=M)
        for h in [1.458,1.78,2.235,2.85]:
            p.stud((.204+(h-1.35)*.021,0,h),X,.021,M)
    for h,r in ((1.31,.232),(1.651,.221),(2.755,.247),(5.12,.283),(10.71,.455),(11.16,.455),(12.27,.498),(14.29,.53),(15.86,.564)):
        bracket(p,(0,0),h,r,.176,'steel' if h==1.31 else'iron',24)
    p.freeze('Kaiserstiel · 竖向橡木转轴与铁箍',4,role='总教区记述这根轴长逾 15 米，末端的铁件留存至今。模型从木轴底至顶约 15.23 米。')
def cladding():
    rng=random.Random(1510);tan8=sqrt(2)-1
    for k in range(4):
        g=Shape();M=turn(k*pi/2)
        def roof(h0,h1,r0,r1,n,w):
            for j in range(n):
                a=j/n;b=(j+1.14)/n if j<n-1 else 1.
                z0=h0+(h1-h0)*a;z1=h0+(h1-h0)*b
                y0=-r0+(r0-r1)*a;y1=-r0+(r0-r1)*b
                count=round(-2*y0/w)
                for q in range(count):
                    u=q/count;f=(q+.982)/count
                    shift=.006*rng.uniform(-1,1)
                    pts=[(-y*(2*t-1),y+shift,z)for t,y,z in ((u,y0,z0),(f,y0,z0),(f,y1,z1),(u,y1,z1))]
                    g.plate(pts,[(x,y-.038,z+.016)for x,y,z in pts],rng.choice(['slate','slate','slate','light','blue']),M)
        roof(5.169,10.998,3.873,2.563,19,.315)
        roof(11.024,12.056,2.682,1.425,5,.282)
        for z,r in ((5.143,3.838),(11.06,2.63)):
            g.heft((-r,-r,z),(r,-r,z),.154,.146,'lead',.012,pins=False,tr=M)
        g.beam((-3.90,-3.90,5.129),(-2.61,-2.61,11.06),.131,.131,'lead',.016,tr=M)
        g.beam((-2.716,-2.716,11.077),(-1.414,-1.414,12.077),.135,.113,'lead',.016,tr=M)
        g.freeze('板岩覆面 · '+('前','右','后','左')[k],3)
    g=Shape()
    for k in range(8):
        M=turn(k*pi/4)
        for j in range(14):
            h=12.106+j*.2941
            r=1.23-.082*(h-12.11)
            r2=r-.025
            if (k in [1,2]and h<15.32)or(k in [7,6]and h<15.3):continue
            w=tan8*r;w2=tan8*r2
            pts=[(-w,-r,h),(w,-r,h),(w2,-r2,h+.328),(-w2,-r2,h+.328)]
            g.plate(pts,[(x,y-.035,z)for x,y,z in pts],'blue'if (j+k)%3 else'slate',M)
        p=[(-.401,-.936,16.231),(.401,-.936,16.231),(.044,-.121,16.946),(-.044,-.121,16.946)]
        g.plate(p,[(x,y-.019,z+.039)for x,y,z in p],'slate',M)
        g.rod(p[0],p[3],.024,'lead',8,tr=M)
        if k not in [2,7]:g.beam((-.503,-1.242,12.06),(-.385,-.939,16.253),.074,.061,'lead',.009,tr=M)
    g.lathe((0,0,16.542),[(0,.073),(.445,.073),(.56,.089),(.836,.017)],'brass',12)
    g.ball((0,0,17.029),.142,'gold')
    g.freeze('转轴上方 · 八角护罩',3)

