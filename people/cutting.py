"""Study of seated stone dressing. Coordinates in metres. Each stroke lands
at the same fixed height and advances along the arris. Only the pick, socket,
torso and foot locations are specified. Elbow and knee arcs are solved.
"""
import sys
from pathlib import Path
from math import sin,cos,pi,exp
from functools import lru_cache
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'crane'))
from fabric import unit,v,apply,T,X,Y,Z,move,pitch,turn,shaft
import workers as w
import motion as mo
# Timing in 24 fps frames. The intervals include pauses to read the surface.
CUTS=[42,76,109,147,183,239,277,311,345,422,461,506,542,576,644,686,721,760,827,862,897,935,983]
TIP=v(.263,0,-.207)
BLOCK=.548
STOOL=.506
HANDLE=.019
SIT=.602
def ramp(a,b,t):
    p=max(0.,min(1.,(t-a)/(b-a)))
    return p*p*(3.-2*p)
def stroke(f):
    idx=min(sum(f>q for q in CUTS),len(CUTS)-1)
    hit=CUTS[idx]
    prev=CUTS[idx-1]if idx else 1
    period=hit-prev
    u=f-prev
    amp=.865+.064*sin(idx*2.489)
    if period>50:amp+=.076
    # Short recoil, slow lift and a faster return. No interpolation below the plane.
    t=ramp(max(3.,period-34.),period-10.,u)
    a=t*amp*(1.-min(1.,max(0.,(u-period+10.)/10.))**2.15)
    if f>prev:a+=.087*sin(min(1.,u/9.)*pi)*exp(-u/12.)
    hold=(1-t)*(.107+.009*sin(.21*f))
    a+=hold*(ramp(0.,8.,u) if idx else 1.)
    if f>CUTS[-1]:a=.18*ramp(0,9,f-CUTS[-1])
    j=max(0.,idx-1)+ramp(2.,period-11.,u)*(idx>0)
    pos=v(.770+.006*sin(j*.75),-.067+j*.0062,BLOCK)
    angle=-.105+a*1.11
    yaw=.063*sin(.63*j)+.051*sin(.12*f)
    orient=turn(yaw)@pitch(-angle)
    # Balance point. The translation moves towards the chest as the pick is lifted.
    fixed=pos-apply(orient,TIP)
    h=a/1.05
    centre=fixed+v(-.039*h+.011*sin(pi*h),.025*h,.709*h+.086*sin(pi*h))
    axe=move(centre)@orient
    return idx,a,axe,pos

@lru_cache(maxsize=mo.N)
def pose(f):
    idx,a,axe,pos=stroke(f)
    breath=sin(f*.069)
    base=v(-.006,.008*sin(f*.047),SIT)
    body=.426-.265*a+.009*breath
    twist=-.194+.044*a+.02*sin(.071*f)
    root=move(base+v(.003,0,.043))@turn(twist)@pitch(body)
    head_target=apply(root,(.018,.0,.575))
    # Gaze stays on the arris when the hands and tool rise.
    delta=pos-head_target
    look=np.arctan2(-delta[2],delta[0])-.247+.028*sin(f*.079)
    face=move(head_target)@turn(.67*np.arctan2(delta[1],delta[0])+.02*cos(f*.115))@pitch(look)
    result={'coat':root,'head':face,'pick':axe}
    u,across,up=axe[:3,:3].T
    for s in [-1,1]:
        hand='palm'+str(s)
        mid=apply(axe,v(.076*s,.0,0.))
        y=-s*u
        rot= -.36 if s<0 else -.58
        x=-s*cos(rot)*across+sin(rot)*up
        z=np.cross(x,y)
        result[hand]=T(mid,x,y,z)
        wrist=apply(result[hand],(-.061,0,.052))
        shoulder=apply(root,(0,s*w.SHOULDER,w.SHOULDER_H))
        elbow=w.two(shoulder,wrist,v(2.7 if s<0 else 4.,s*4.6,-1.),w.LARM)
        result['arm'+str(s)]=shaft(shoulder,elbow)
        result['sleeve'+str(s)]=shaft(elbow,wrist)
        hip=base+v(0.,s*.094,0.)
        ankle=v(.436-.053*s,.203*s,.093)
        knee=w.two(hip,ankle,v(.52,.168*s,1.),mo.LIMB)
        result['boot'+str(s)]=move(ankle)@turn(.253*s)
        result['leg'+str(s)]=shaft(hip,knee)
        result['calf'+str(s)]=shaft(knee,ankle)
    return result
if __name__=='__main__':
    allposes=[pose(f)for f in range(1,mo.N+1)]
    tips=np.array([apply(p['pick'],TIP)for p in allposes])
    assert tips[:,2].min()>=BLOCK-1e-7
    assert list(np.flatnonzero(abs(tips[:,2]-BLOCK)<1e-8)+1)==CUTS
    print('strike frames',(np.where(np.abs(tips[:,2]-BLOCK)<1e-8)[0]+1).tolist()[:64])
    print('tip range',tips.min(0),tips.max(0))
    for key in ('leg1','calf1','palm-1','palm1','arm1','head'):
        coords=np.array([p[key][:3,3]for p in allposes])
        print(key,coords.min(0).round(3),coords.max(0).round(3))

