"""Deterministic kinematic exhibit of the medieval south-tower crane.

Lengths are in model metres. This animation is a reconstruction of one plausible
mechanism. The number, dimensions and motion of the wheels, rope path, human
motion, guy windlass, work platform and all operating times are illustrative.
The equations only drive an animation. No capacity or construction calculation.
"""
from math import pi,tau,sin,cos,sqrt,atan2,acos,hypot
from functools import lru_cache

RATE=24
N=42*RATE+1
LIFT=(-1.52,2.820)             # x and z of drive axis
RAD=.263                       # rope centre at the drum
PITCH=.049
Y0=-.975
Y=-.924                        # plane of top sheaves (x-z)
R=.336
A=(LIFT[0]+RAD+R,14.412)
B=(13.646,18.932)
S=.167
C=(6.458,8.850)
D=(C[0]-.017,5.786)
WIND=.15
RAIL=4.710
STONE=RAIL+.112
HEIGHT=.528
DROP=1.145                     # hook eye to block centre
FINISH=10.212
EYE=STONE+HEIGHT/2+DROP
Y_WHEEL=1.966
TYRE=1.984
TREAD=tau/26
FLEET=hypot(A[1]-LIFT[1],Y-Y0)
INCLINE=atan2(B[1]-A[1],B[0]-A[0])
CROWN=hypot(B[0]-A[0],B[1]-A[1])
LIMB=(.438,.428)
PHASES=[
    (1,'先读吊机','两层木架托着一根竖轴。吊臂与竖轴一起转，本次演示固定方位，专看起吊和牵入。'),
    (37,'踏轮开始转动','两个行走者踩着轮内的踏板，推动共用的横轴和卷筒。轮和卷筒的转角相同。'),
    (193,'沿绳索向上','沿主绳找到护罩内的第一只导轮，再沿三根支木向臂端看。橙色绳标正在移向卷筒。'),
    (361,'石料越过塔沿','主绳从臂端垂下。臂尖的位置固定，石料先从外侧升过石墙和木垫的高度。'),
    (505,'把石料拉向工位','先收紧较细的牵引绳，再慢慢向塔内拉。主绳偏离铅直线，卷筒也随之微调。'),
    (805,'吊点停下后','看下方的石块。吊点停住时，石块还有很小的余摆。模型按一个有阻尼的短摆计算。'),
    (841,'交给垫木','卷筒缓缓回转。助手守着第二根绳，石块在两块垫木上停稳，吊钳尚未脱开。'),
    (973,'再看整个工地','在营建史第 20 镜找回南塔。这里仅演示最后一段吊运，踏轮和卷绳细节属于推演。')
]
def sat(x):return min(1.,max(0.,x))
def step(a,b,t):
    u=sat((t-a)/(b-a))
    return u*u*u*(10+u*(-15+6*u))
def accel(a,b,t):
    u=sat((t-a)/(b-a))
    return (60*u*(1-u)*(1-2*u))/(b-a)**2
def smoothrun(a,b,r,t):
    """Linear middle with C2 acceleration and deceleration transitions."""
    if t<=a:return 0.
    if t>=b:return 1.
    if t>b-r:return 1-smoothrun(a,b,r,a+b-t)
    if t>=a+r:return (t-a-.5*r)/(b-a-r)
    u=(t-a)/r
    return r*u**3*(1-.5*u)/(b-a-r)
def run_acc(a,b,r,t):
    u=sat((t-a)/r)
    v=sat((b-t)/r)
    return 6*(u*(1-u)-v*(1-v))/(r*(b-a-r))
def load(t):
    up=smoothrun(1.5,24.,3.1,t)
    side=step(21.,33.5,t)
    land=step(35.,40.5,t)
    q=B[0]+R+(FINISH-B[0]-R)*side
    z=EYE-2.839+3.203*up-.364*land
    return q,z
def load_acc(t):
    return ((FINISH-B[0]-R)*accel(21.,33.5,t),
            3.203*run_acc(1.5,24.,3.1,t)-.364*accel(35.,40.5,t))
@lru_cache(maxsize=1)
def swings():
    # Integrate the stone relative to its moving eye. 8 RK4 substeps per frame.
    def ode(t,p,w):
        x,z=load_acc(t)
        damp=1.36+3.8*step(33.5,36.,t)
        return w,-((9.80665+z)*sin(p)+x*cos(p))/DROP-damp*w
    ang=speed=0.
    dt=1/(8*RATE)
    trace=[ang]
    for j in range((N-1)*8):
        t=j*dt
        a,b=ode(t,ang,speed)
        c,d=ode(t+dt*.5,ang+.5*dt*a,speed+.5*dt*b)
        e,f=ode(t+dt*.5,ang+.5*dt*c,speed+.5*dt*d)
        g,h=ode(t+dt,ang+dt*e,speed+dt*f)
        ang+=dt*(a+2*c+2*e+g)/6
        speed+=dt*(b+2*d+2*f+h)/6
        if (j+1)%8==0:trace.append(ang)
    return trace
def point(p,r,ang):return (p[0]+r*cos(ang),p[1]+r*sin(ang))
def length(p,q):return hypot(p[0]-q[0],p[1]-q[1])
def place(p,y=Y):return (p[0],y,p[1])
def main_path(q):
    # The changing angle on the final sheave matters even at a fixed boom angle.
    h=length(B,q)
    slope=atan2(q[0]-B[0],B[1]-q[1])-atan2(R,sqrt(h*h-R*R))
    tangent=point(B,R,slope)
    line=length(q,tangent)
    return slope,tangent,line+CROWN+R*(pi-slope)
def secondary(q,t):
    # The returning side is vertical at the left edge of sheave C.
    sag=.22*(1-step(17.,21.,t))
    dx=q[0]-C[0];dz=q[1]-C[1]
    # Bezier control offset is vertical. Match the starting tangent of the sagged line.
    v=hypot(dx,dz-4*sag)
    a=atan2(dz-4*sag,dx)+acos(S/v)
    p=point(C,S,a)
    pts=[]
    for j in range(13):
        u=j/12
        pts.append((p[0]*(1-u)+q[0]*u,p[1]*(1-u)+q[1]*u-4*sag*u*(1-u)))
    dist=sum(length(v,w)for v,w in zip(pts,pts[1:]))+S*(pi-a)+C[1]-D[1]
    return a,pts,dist
BASE=main_path(load(0))[2]
GUIDE=secondary(load(0),0)[2]
@lru_cache(maxsize=N)
def at(frame):
    if not 1<=frame<=N:raise ValueError(frame)
    t=(frame-1)/RATE
    q=load(t)
    slope,tangent,run=main_path(q)
    ang,pts,guy=secondary(q,t)
    free=BASE-run
    rho=hypot(RAD,PITCH/tau)
    phi=free/rho
    for _ in range(5):
        y=Y0+PITCH*phi/tau
        fleet=hypot(A[1]-LIFT[1],Y-y)
        phi=(free+FLEET-fleet)/rho
    x,z=q
    sway=swings()[frame-1]
    stone=(x+sin(sway)*DROP,z-cos(sway)*DROP)
    return dict(frame=frame,t=t,q=q,stone=stone,sway=sway,slope=slope,guy_angle=ang,
                tangent=tangent,pull=pts,main=run,free=free,phi=phi,travel=phi*rho,
                cord_y=y,lead=fleet,pull_in=GUIDE-guy,wind=(guy-GUIDE)/WIND)
def foot_angle(phi,i,leg):
    # With one foot on a tread, its angular velocity relative to the wheel is zero.
    # The other foot overtakes by exactly two ribs, with a smooth lift.
    offset=(0 if i==0 else 3)*TREAD/4
    f=(phi+offset+leg*TREAD)%(2*TREAD)
    u=sat((f/TREAD-1.20)/.80)
    delta=.60*TREAD-f+2*TREAD*step(0,1,u)
    return .394+delta,.155*sin(pi*u)**2,u
def gait(phi,index):
    feet=[]
    for side in (0,1):
        angle,rise,u=foot_angle(phi,index,side)
        r=TYRE-.1255-rise
        x=LIFT[0]+r*sin(angle);z=LIFT[1]-r*cos(angle)
        feet.append((x,z,angle,rise,u))
    phase=pi*(phi/TREAD+.75*index)
    x=LIFT[0]+.698+.023*sin(phase*2+.43)
    z=min(t[1]+sqrt((sum(LIMB)-.023)**2-(x-t[0])**2)for t in feet)-.025-.017*cos(phase*2)
    return (x,z),feet,phase
def check():
    stats={'frames':N,'fps':RATE}
    allframes=[at(i)for i in range(1,N+1)]
    def peak(name,fn):
        vals=[fn(c)for c in allframes]
        stats[name]=(round(min(vals),9),round(max(vals),9))
    peak('hoist_m',lambda c:c['q'][1]-load(0)[1])
    peak('eye_x_m',lambda c:c['q'][0])
    peak('block_elevation_relative_to_pad_m',lambda c:c['stone'][1]-HEIGHT/2-STONE)
    peak('reserved_groove_y_m',lambda c:c['cord_y'])
    peak('drive_turns',lambda c:c['phi']/tau)
    peak('sway_deg',lambda c:c['sway']*180/pi)
    peak('main_line_deg',lambda c:c['slope']*180/pi)
    peak('travel_m',lambda c:c['travel'])
    peak('line_closure_m',lambda c:c['travel']+c['lead']+c['main']-BASE-FLEET)
    peak('guide_travel_m',lambda c:c['pull_in'])
    peak('guide_free_above_deck_m',lambda c:min(p[1]-RAIL for p in c['pull'] if p[0]<11.6))
    speeds=[(q['phi']-p['phi'])*RATE*TYRE for p,q in zip(allframes,allframes[1:])]
    stats['tread_speed_mps']=[min(speeds),max(speeds)]
    legs=[]
    minabove=100.
    for c in allframes:
        x,z=c['stone'];p=c['sway']
        for i in (1,-1):
            corner=x+i*.61*cos(p)+sin(p)*HEIGHT/2,z+i*.61*sin(p)-HEIGHT*cos(p)/2
            if corner[0]<11.6:minabove=min(minabove,corner[1]-STONE)
        for i in range(2):
            hip,feet,phase=gait(c['phi'],i)
            legs.extend(length(hip,f) for f in feet)
        t=c['tangent']
        assert abs(length(t,B)-R)<1e-10
        assert abs(sum((e-b)*(e-q)for e,b,q in zip(t,B,c['q'])))<1e-9
    stats['minimum_block_gap_near_wall_m']=minabove
    stats['ankle_hip_range_m']=[min(legs),max(legs)]
    assert max(legs)<sum(LIMB)
    assert minabove>-.00005
    assert max(map(abs,stats['line_closure_m']))<1e-6
    assert stats['guide_free_above_deck_m'][0]>0
    assert abs(at(N)['stone'][1]-STONE-HEIGHT/2)<1e-5
    return stats
if __name__=='__main__':
    import json
    print(json.dumps(check(),indent=2))

