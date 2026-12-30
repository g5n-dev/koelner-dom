"""Three articulated adult maquette figures for the motion study.

All transforms are computed in the same clock as the main hoist. Each leg
links its hip to a tread contact by a two-segment inverse kinematic solve.
"""
from fabric import *
import motion as mo

COSTUMES=[('rust','rtrim','wool','bone','hair'),('bluecoat','btrim','bone','wool','hair'),('green','gtrim','rust','wool','greyhair')]
SHOULDER=.189
SHOULDER_H=.488
LARM=(.301,.257)
def two(p,q,bend,lens):
    delta=q-p;s=np.linalg.norm(delta);u=delta/s
    a,b=lens
    if not abs(a-b)<s<=a+b:raise ValueError(('reach',s,p,q))
    x=(a*a+s*s-b*b)/(2*s)
    return p+x*u+sqrt(max(0,a*a-x*x))*unit(bend-(bend@u)*u)
def pos(xz,y):return v(xz[0],y,xz[1])
def pose(i,c):
    zt=c['t'];f=c['frame'];result={}
    if i<2:
        hip,feet,phase=mo.gait(c['phi'],i)
        yc=mo.Y_WHEEL*(2*i-1)
        pelvis=pos(hip,yc+.033*cos(phase+.27))
        lean=.154+.047*sin(2*phase)+.03*cos(zt*.33+.821*i)
        twist=.075*sin(phase+.27)
        head=-.051+.10*sin(zt*.736+i)+.019*cos(2*phase)
        headYaw=.177*sin(zt*.623+i)+.18*mo.step(21.,25.,zt)
    else:
        # Windlass attendant. Ankles stay on the platform as the hips shift.
        phase=c['wind']
        yc=mo.Y-1.07
        pelvis=v(5.957+.052*cos(phase),yc+.021*sin(phase),mo.RAIL+.855-.039*sin(phase))
        lean=.351+.184*cos(phase)+.073*sin(phase)
        twist=-.196+.03*cos(phase)
        head=-.365+.137*sin(.76*zt)+.080*sin(phase)
        headYaw=.346+.13*cos(zt*.941)-.213*mo.step(19.,21.,zt)+.16*mo.step(31.,33.,zt)
    root=move(pelvis)@turn(twist)@pitch(lean)
    result['coat']=root
    result['head']=root@move((.004,0,.573))@turn(headYaw)@pitch(head)
    for side in (-1,1):
        leg=0 if side==-1 else 1
        if i<2:
            x,z,theta,high,u=feet[leg]
            bottom=v(x,yc+side*.113,z)
            boot=move(bottom)@pitch(-theta)@turn(.041*side)
        else:
            bottom=v(5.927+side*.205,yc+.176*side,mo.RAIL+.093)
            boot=move(bottom)@turn(.098+side*.276)
        hip=pelvis+v(.0,side*.094,.0)
        knee=two(hip,bottom,v(1,side*.132,0),mo.LIMB)
        result['boot'+str(side)]=boot
        result['leg'+str(side)]=shaft(hip,knee)
        result['calf'+str(side)]=shaft(knee,bottom)
        shoulder=apply(root,v(0,side*SHOULDER,SHOULDER_H))
        if i<2:
            delta=sin(phase-2.04)*side
            # Elbow flexion and shoulder swing are out of phase with the matching foot.
            u=unit(v(-.021-.443*delta,.152*side,-1))
            joint=shoulder+LARM[0]*u
            w=unit(v(.899-.169*delta,.118*side,-.441-.542*delta))
            wrist=joint+LARM[1]*w
        elif side>0:
            pin=v(mo.D[0]+.272*cos(phase),mo.Y-.776,mo.D[1]-.272*sin(phase))
            wrist=pin+v(-.061,0,.052)
            joint=two(shoulder,wrist,v(-1,.35,-.8),LARM)
            result['grasp']=move(pin)
        else:
            # Other hand rests next to the belt while the worker leans into the crank.
            wrist=apply(root,v(.087,-.198,.181))
            joint=two(shoulder,wrist,v(-1,-.65,-.08),LARM)
        result['arm'+str(side)]=shaft(shoulder,joint)
        result['sleeve'+str(side)]=shaft(joint,wrist)
        result['palm'+str(side)]=move(wrist)@T(x=shaft(joint,wrist)[:3,0],y=shaft(joint,wrist)[:3,1],z=unit(wrist-joint))
    return result
@lru_cache(maxsize=mo.N*3)
def posed(i,number):
    return pose(i,mo.at(number))

def qc():
    for index in range(3):
        maximum={}
        for n in range(1,mo.N+1):
            p=posed(index,n)
            for side in ['-1','1']:
                for k,j,length in [('arm','sleeve',LARM[0]),('leg','calf',mo.LIMB[0]),('calf','boot',mo.LIMB[1]),('sleeve','palm',LARM[1])]:
                    err=np.linalg.norm(p[k+side][:3,3]+p[k+side][:3,2]*length-p[j+side][:3,3])
                    maximum[k]=max(err,maximum.get(k,0.))
                    assert err<1e-8
        print(index,maximum)
if __name__=='__main__':qc()

def shaped(obj,prof,m,n=18,pleats=0.,folds=10,tr=I):
    """Elliptical profile rows measured from the joint axis. Creases continue through rows."""
    rows=[]
    for j,(z,x,a,b)in enumerate(prof):
        line=[]
        for i,(u,w)in enumerate(circle(n)):
            j0=cos(tau*i*folds/n-.17*j)
            r=1+pleats*j0
            line.append((x+a*u*r,b*w*r,z))
        rows.append(line)
    obj.loft(rows,m,tr)
def hem(obj,z,a,b,r,material,off=0.,fall=0.):
    curve=[(off+a*x,b*y,z+fall*x)for x,y in circle(44)]
    obj.tube(curve,r,material,7,True,ref=Z)
def pole(obj,points,material,rad=0.003):
    obj.tube(points,rad,material,6)
def head(index):
    coat,trim,hat,collar,hair=COSTUMES[index]
    f=Shape()
    # The local forward axis is +X. The profile is measured up from the collar.
    skull=[(.016,.061,.038,.033),(.022,.042,.071,.049),(.045,.027,.087,.068),
           (.062,.021,.088,.073),(.086,.011,.097,.079),(.102,.008,.094,.080),
           (.117,.006,.090,.079),(.13,.005,.092,.078),(.147,.002,.101,.079),
           (.173,-.001,.102,.083),(.198,-.004,.096,.08),(.229,-.009,.08,.061),(.253,-.014,.041,.032)]
    shaped(f,skull,'skin',32)
    shaped(f,[(.075,.11,.008,.012),(.081,.116,.014,.016),(.087,.12,.015,.013),
              (.103,.111,.012,.01),(.12,.102,.009,.009),(.139,.096,.005,.009)],'skin',12)
    for side in (-1,1):
        f.ball((.113,.012*side,.084),(.01,.009,.009),'flush',10,6)
        f.ball((.119,.011*side,.079),(.006,.005,.003),'hair',8,5)
        ey=v(.0898,side*.031,.1167)
        F=move(ey)@turn(side*.411)
        f.ball(O,(.0056,.0167,.0064),'eye',16,7,F)
        f.ball((.0051,0,.0006),(.0016,.0055,.00534),'hair',12,6,F)
        f.ball((.0061,-.0015,.0006),(.0013,.0032,.0039),'ink',10,5,F)
        f.ball((.007,-.0026,.0027),.00105,'bone',8,5,F)
        for yv in (1,-1):
            f.tube([(0,-.0153,0),(.004,-.009,.0046*yv),(.005,.001,.0056*yv),(.003,.0095,.00461*yv),(-.001,.016,.0004)],.00125,'hair'if yv==1 else 'flush',6,tr=F)
        f.tube([(.006,-.015*side,.01),(.007,-.007*side,.0142),(.006,.002*side,.0178),(.004,.013*side,.0167),(.002,.022*side,.011)],[.0022,.0035,.0036,.0024,.0009],hair,8,tr=F)
        f.ball((.033,side*.071,.091),(.036,.01,.023),'skin',14,7)
        f.ball((-.012,side*.082,.097),(.018,.011,.027),'skin',14,8)
        f.ball((-.01,side*.091,.097),(.009,.004,.017),'flush',12,7)
        f.tube([(-.006,side*.093,.077),(-.019,side*.094,.089),(-.025,side*.093,.108),(-.02,side*.093,.119),(-.01,side*.093,.122),(.001,side*.093,.114)],.0038,'skin',7)
        # Small swept lock at each temple.
        p=[(.021,.079*side,.168),(.018,.083*side,.141),(.012,.081*side,.116),(.019,.079*side,.093)]
        f.tube(p,[.014,.015,.011,.004],hair,9)
    f.tube([(.102,-.021,.053),(.112,-.008,.056),(.113,0,.055),(.112,.009,.057),(.103,.021,.054)],[.0016,.0047,.004,.0047,.0016],'lips',9)
    f.tube([(.103,-.019,.052),(.114,-.005,.051),(.114,.007,.051),(.103,.02,.053)],.0016,'hair',6)
    f.ball((.109,.0,.048),(.0054,.0166,.0047),'flush',14,6)
    # Back of head, side locks and beard.
    f.ball((-.047,0,.144),(.074,.081,.09),hair,20,11)
    for j in range(17):
        a=-1.41+2.82*j/16
        d=sin(2.34*j)*.003
        p=[(-.064*cos(a),.063*sin(a),.196),(-.117*cos(a),.085*sin(a),.149),
           (-.117*cos(a)+d,.082*sin(a),.099),(-.094*cos(a),.071*sin(a)+d,.048+d),
           (-.096*cos(a),.076*sin(a),.026+d)]
        f.tube(p,[.015,.016,.018,.016,.003],hair,9)
    if index!=1:
        for j in range(23):
            a=j*pi/22-pi/2
            r=abs(sin(a));d=cos(j*2.3)*.004
            low=-.004+.037*r+(.016 if not index else -.007)
            p=[(.1*cos(a)+.004,.074*sin(a),.045+.051*r),
               (.112*cos(a),.073*sin(a),.034+.039*r),(.104*cos(a),.06*sin(a),.019+.031*r),
               (.102*cos(a),.045*sin(a),low+d)]
            f.tube(p,[.0076,.009,.011,.002],hair,8)
        for j in (-1,1):
            p=[(.116,.003*j,.067),(.117,.011*j,.066),(.113,.022*j,.06),(.104,.028*j,.054),(.096,.033*j,.039)]
            f.tube(p,[.003,.006,.006,.004,.001],hair,9)
    if index==0:
        shaped(f,[(.151,-.01,.116,.096),(.176,-.018,.122,.102),(.216,-.024,.123,.10),
                  (.251,-.051,.104,.082),(.274,-.084,.062,.055),(.262,-.124,.029,.032)],'bone',30,.032,9)
        hem(f,.155,.117,.092,.007,'bone',-.009,.016)
        for j in (-1,1):
            p=[(-.026,j*.082,.177),(-.031,j*.092,.113),(.013,j*.083,.062),(.047,.044*j,.013),(.061,0,.006)]
            f.tube(p,[.019,.017,.009,.006,.005],'bone',10)
        f.tube([(.061,0,.006),(.069,-.021,-.014),(.082,-.029,-.036)],.0037,'bone',6)
    if index==1:
        shaped(f,[(.16,-.013,.113,.091),(.174,-.02,.122,.107),(.193,-.021,.117,.101),
                  (.225,-.027,.121,.1),(.261,-.051,.109,.076),(.292,-.093,.081,.049),
                  (.299,-.142,.046,.033),(.265,-.175,.016,.016)],'rust',28,.041,9)
        hem(f,.174,.125,.105,.018,'rtrim',-.019)
        hem(f,.195,.119,.104,.0042,'wool',-.019)
    if index==2:
        shaped(f,[(.164,-.014,.11,.095),(.18,-.019,.122,.097),(.236,-.028,.12,.10),
                  (.264,-.05,.111,.087),(.263,-.079,.078,.064),(.24,-.099,.04,.033)],'wool',36,.032,12)
        hem(f,.166,.118,.099,.015,'wool',-.011,.012)
        hem(f,.184,.119,.101,.0037,'hide',-.011,.012)
    return f

def coat(index):
    cloth,trim,cap,collar,hair=COSTUMES[index]
    o=Shape()
    prof=[(-.087,.016,.182,.213),(-.072,.019,.181,.213),(-.048,.022,.172,.209),
          (-.014,.016,.162,.201),(.032,.003,.148,.187),(.115,.003,.107,.157),(.17,.005,.121,.158),
          (.213,.013,.125,.158),(.263,.012,.121,.167),(.381,.014,.13,.194),(.444,.006,.128,.211),
          (.484,.0,.119,.209),(.502,-.015,.099,.178),(.539,-.003,.078,.083)]
    shaped(o,prof,cloth,48,.045,14)
    hem(o,-.085,.184,.216,.006,trim,.016)
    hem(o,-.07,.183,.214,.0024,'wool',.019)
    for j in range(10):
        a=j*tau/10+.21
        path=[(x+a0*cos(a),b0*sin(a),z)for z,x,a0,b0 in prof[:6]]
        o.tube(path,[.012,.014,.013,.012,.007,.0018],cloth,9)
    shaped(o,[(.442,.0,.065,.074),(.543,.0,.063,.067),(.613,.0,.055,.056)],'skin',16)
    # Rolled hood resting on the collar with a trailing point down the back.
    tran=move((-.008,0,.52))@pitch(.158)
    shaped(o,[(-.069,.0,.141,.221),(-.047,-.006,.137,.219),(-.025,-.019,.148,.213),
               (-.009,-.017,.149,.168),(.025,-.024,.132,.145),(.056,-.018,.11,.114),(.068,-.017,.088,.09)],
           collar if index else 'rtrim',38,.031,12,tran)
    add='rtrim'if not index else collar
    hem(o,.478,.141,.206,.009,add,-.004,-.016)
    hem(o,.541,.118,.136,.019,add,-.017,-.023)
    o.tube([(-.111,0,.54),(-.153,0,.48),(-.132,.022,.381),(-.134,.038,.263),(-.113,.026,.208)],
           [.056,.063,.038,.021,.011],add,14)
    shaped(o,[(.092,.0,.122,.169),(.099,.0,.128,.174),(.147,.0,.128,.173),(.15,.0,.118,.168)],'hide',40)
    for z in (.103,.141):hem(o,z,.13,.175,.0024,'honey')
    o.box((.129,0,.121),(.012,.064,.057),'brass',.004)
    o.box((.137,0,.121),(.009,.042,.036),'hide',.003)
    o.rod((.144,-.037,.121),(.144,.021,.121),.0038,'brass',9)
    for j in range(9):
        z=.208+j*.024
        o.ball((.143,.003,z),.0061,'brass',8,5)
    o.tube([(.136,-.013,.157),(.137,-.012,.248),(.147,-.013,.362),(.141,-.012,.445)],.004,trim,6)
    for side in (-1,1):
        c=move((-.078,side*.151,.053))@turn(.21*side)
        o.box((0,0,.051),(.029,.022,.088),'hide',.004,c)
        if side>0 and index<2:
            o.ball((0,.024,-.04),(.069,.041,.071),'hide',14,9,c)
            o.box((0,.018,.022),(.087,.036,.021),'shoe',.006,c)
            o.stud(apply(c,(0,.059,-.021)),side*Y,.008,m='brass')
    return o

def boot(index,side):
    o=Shape()
    sole=[(-.093,.053,.139,.057),(-.086,.051,.144,.059),(-.076,.052,.149,.059)]
    shaped(o,sole,'shoe',28)
    shaped(o,[(-.077,.052,.147,.058),(-.047,.052,.145,.060),(-.026,.041,.122,.059),
              (-.009,.011,.081,.055),(.024,-.003,.067,.048),(.066,-.016,.069,.053),
              (.072,-.008,.053,.051)],'hide',24,.016,6)
    hem(o,-.064,.148,.059,.0026,'sap',.051)
    for d in [0.,-.023]:
        o.tube([(-.039,-.056*side,.063+d),(.052,-.043*side,.046+d),(.041,.019*side,.018+d)],.003,'shoe',6)
    return o
def leg(index,lower):
    o=Shape()
    cloth=['btrim','rtrim','btrim'][index]
    if lower:
        shaped(o,[(-.027,.006,.068,.064),(.019,-.002,.067,.056),(.078,.009,.073,.058),
                  (.141,.018,.075,.062),(.213,.017,.069,.06),(.321,-.001,.051,.048),
                  (.382,-.006,.048,.044),(.433,0,.044,.043)],cloth,18,.017,6)
        for z in (.197,.228):hem(o,z,.071,.064,.006,'hide',.016,.008)
        shaped(o,[(.26,.009,.074,.064),(.298,.006,.071,.064),(.344,.0,.058,.055),
                  (.374,.003,.065,.056),(.422,0,.062,.054)],'hide',22,.018,8)
        hem(o,.268,.076,.065,.008,'shoe',.011,-.012)
        hem(o,.281,.077,.069,.003,'sap',.008,-.012)
        o.ball((0,0,.422),(.056,.054,.055),'hide',14,8)
    else:
        # A split, gathered lower tunic follows each hip as the worker climbs.
        outer,trim,*_=COSTUMES[index]
        shaped(o,[(-.038,0,.062,.061),(.033,0,.085,.068),(.093,0,.091,.077),
                  (.155,.002,.099,.085),(.174,.001,.095,.086)],outer,32,.048,10)
        hem(o,.171,.099,.086,.005,trim,.001)
        hem(o,.155,.10,.085,.0025,'wool',.002)
        shaped(o,[(.121,0,.083,.073),(.18,-.001,.089,.079),(.244,-.003,.088,.079),
                  (.35,.0,.075,.063),(.406,-.005,.064,.06),(.435,-.004,.067,.057)],cloth,19,.019,7)
        o.ball((-.005,0,.428),(.072,.061,.072),cloth,16,9)
    return o
def sleeve(index,lower):
    cloth,trim,cap,collar,hair=COSTUMES[index]
    o=Shape()
    if not lower:
        o.ball((0,0,.013),(.078,.079,.078),cloth,15,9)
        shaped(o,[(-.013,0,.068,.071),(.037,0,.082,.074),(.128,.006,.08,.074),(.216,.001,.069,.064),
                (.236,0,.075,.067),(.271,0,.067,.063),(.301,0,.061,.055)],cloth,24,.048,8)
        hem(o,.236,.073,.067,.007,trim)
        o.ball((0,0,.294),(.062,.057,.064),cloth,16,8)
    else:
        shaped(o,[(-.015,0,.047,.052),(.055,0,.063,.053),(.112,0,.056,.049),
                  (.178,0,.047,.042),(.203,0,.043,.039),(.222,0,.042,.041)],cloth,22,.039,7)
        shaped(o,[(.204,0,.049,.043),(.222,0,.048,.043),(.235,0,.042,.039)],trim,19)
        hem(o,.23,.044,.041,.0031,'wool')
        o.rod((0,0,.21),(0,0,.27),.036,'skin',12,.029)
    return o
def palm(side):
    o=Shape()
    o.ball((0,0,.052),(.045,.026,.063),'skin',14,10)
    for k in range(4):
        x=(k-1.5)*.019
        h=.109+.017*cos((k-1.48)*.89)
        pts=[(x,0,.073),(x,.002*side,h),(x*.94,-.018*side,h+.018),(x*.85,-.04*side,h+.013)]
        o.tube(pts,[.011,.0106,.010,.008],'skin',9)
        o.ball(pts[-1],.008,'skin',8,5)
    o.tube([(-.025,0,.035),(-.046,-.016*side,.057),(-.042,-.047*side,.076),(-.026,-.049*side,.094)],
           [.016,.017,.014,.011],'skin',9)
    return o
def grip():
    o=Shape()
    o.ball((-.051,0,.032),(.031,.049,.034),'skin',16,10)
    for k in range(4):
        y=(k-1.5)*.022
        pts=[(-.04,y,.045),(-.013,y,.041),(.017,y,.039),(.041,y,.014),(.04,y,-.011),(.019,y,-.034)]
        o.tube(pts,[.013,.013,.011,.011,.01,.009],'skin',10)
        o.ball(pts[-1],.009,'skin',9,6)
    o.tube([(-.05,.031,.034),(-.046,.049,-.004),(-.033,.043,-.033),(.001,.041,-.041)],
           [.016,.016,.015,.011],'skin',10)
    return o
def people():
    for i,name in enumerate(['近侧踏轮工','远侧踏轮工','牵引工']):
        def save(obj,k,title):
            obj.freeze(name+' · '+title,10,lambda c,j=i,b=k:posed(j,c['frame'])[b])
        save(coat(i),'coat','束带短衣')
        save(head(i),'head','头部与软帽')
        for j in (-1,1):
            side='左'if j==1 else'右'
            save(boot(i,j),'boot'+str(j),side+'靴')
            save(leg(i,False),'leg'+str(j),side+'腿')
            save(leg(i,True),'calf'+str(j),side+'胫')
            save(sleeve(i,False),'arm'+str(j),side+'上臂')
            save(sleeve(i,True),'sleeve'+str(j),side+'前臂')
            if i==2 and j==1:save(grip(),'grasp','握柄之手')
            else:save(palm(j),'palm'+str(j),side+'手')

