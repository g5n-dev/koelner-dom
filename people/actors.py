"""Assembly and live performance of the anonymous crane crew."""
from workshop import *
import visage,costume,grooming,manus,rigging
from visage import FACE
def lidcurve(i,ob,close):
    ob.shape_key_add(name='Basis')
    key=ob.shape_key_add(name='眨眼 · Blink')
    key.data.foreach_set('co',(close*.001).astype('f').ravel())
    # Fewer prolonged closures during the transfer of the block.
    for f in ([76,159,275,369,427,554,670,764,924],[38,134,204,343,407,526,652,787,912,958],
              [83,176,287,419,520,588,729,858,958],
              [51,171,245,360,442,543,671,777,892,975])[i]:
        for h,v in [(-3,0.),(-1,.72),(0,1.),(1,.93),(3,.31),(6,0.)]:
            key.value=v;key.keyframe_insert(data_path='value',frame=f+h,group='Blink')
def glance(i,eyes):
    rng=np.random.default_rng(614+i)
    keys=[]
    prev=1
    while prev<1010:
        keys.append((prev,rng.uniform(-.078,.093),rng.uniform(-.127,.119)))
        prev+=rng.integers(23,76)
    for e in eyes:
        a,b,c=e.rotation_euler
        for frame,p,y in keys:
            if frame!=1:e.keyframe_insert(data_path='rotation_euler',frame=int(frame-3),group='Gaze')
            e.rotation_euler=(a,b+p,c+y)
            e.keyframe_insert(data_path='rotation_euler',frame=int(frame),group='Gaze')
def head(i,col,ctl,level=2):
    obj,p,v,centre=visage.sculpt(i,col,ctl,level)
    eyes=visage.eye_pair(i,col,centre,obj)
    lashes=grooming.brow(i,col,obj,p,v)
    grooming.whiskers(i,col,obj,p,v)
    grooming.mane(i,col,obj,p,v)
    if i!=3:costume.hat(i,col,obj)
    else:grooming.thinning(i,col,obj,p,v)
    lidcurve(i,obj,visage.blink(p,v))
    for lash,target in lashes:lidcurve(i,lash,target)
    if i==3:mason_eyes(eyes,centre)
    else:glance(i,eyes)
def dress(i,col,ctrl,level=2,grips=None,cover=True):
    if grips is None:grips={'palm1':27.} if i==2 else {}
    rig=rigging.Tailor(i,col,ctrl,grips)
    if cover:head(i,col,ctrl['head'],level)
    costume.garment(i,col,ctrl['coat'],rig)
    for side in [-1,1]:
        costume.sleeve(i,side,col,rig)
        costume.chausses(i,side,col,rig)
        palm='palm'+str(side)
        if palm in grips:
            o=manus.hand(i,col,None,side,'grip',grips[palm],level=2)
            w=np.empty(len(o.data.vertices),dtype='f')
            o.data.attributes['Wrist'].data.foreach_get('value',w)
            rig.fabric(o,palm,{palm:1-w,'sleeve'+str(side):w})
        else:
            manus.hand(i,col,ctrl[palm],side,level=2,angle=[1.23,1.,1.1,1.3][i])
    return rig
def install(i,sc,level=2):
    ctrl=rigging.take(i,sc)
    col=bpy.data.collections.new(FACE[i])
    ctrl['head'].users_collection[0].children.link(col)
    return dress(i,col,ctrl,level)


def mason_eyes(eyes,centre):
    from cutting import pose,stroke
    for e in eyes:
        for f in range(1,1010,4):
            # The gaze triangulates on the workpiece, never on a world-space
            # target in a different scene. Accommodate a slight inspecting saccade.
            head=pose(f)['head']
            mark=stroke(f)[3]
            delta=head[:3,:3].T@(mark-head[:3,3])-V(e.location)
            e.rotation_euler=(0.,math.atan2(-delta[2],math.hypot(*delta[:2]))+.008*math.sin(f*.31),
                                math.atan2(delta[1],delta[0])+.018*math.sin(f*.066))
            e.keyframe_insert(data_path='rotation_euler',frame=f,group='Workpiece')

