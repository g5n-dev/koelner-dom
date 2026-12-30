"""Check film cameras against the Blender keys and export a per-study triangle list.

Run with Blender 5.2 in background mode. No data are added to the working project.
Use a separate output directory for each edition. The intermediate vertex and
triangle arrays are disposable and the software rasterizer has no Blender dependency.
"""
import argparse
import json
import math
from pathlib import Path
import random
import struct
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix,Vector
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from frame import sample,sample_pose,edition,key,read_json
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--ids',nargs='*')
cli.add_argument('--width',type=int,default=1600)
cli.add_argument('--rays',type=int,default=96,help='Independent Blender ray queries per registered frame')
cli.add_argument('--keys-only',action='store_true')
opt=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and sys.byteorder=='little'
assert opt.width>=160 and opt.width%16==0
W=opt.width
H=W*9//16
out=opt.out.resolve()
G=out/'geo'
G.mkdir(exist_ok=True,parents=True)
SC={int(sc.name[:2]):sc for sc in bpy.data.scenes}
edition_name='master' if 16 in SC else 'standard'
REELS=read_json(P/'shots.json')
start=time.monotonic()
summary={'edition':edition_name,'frame_checks':0,'shot_checks':0,'max_error':{},'registration':{}}
def report(label):
    print('REGISTER',label,round(time.monotonic()-start,2),'s',flush=True)
def write(name,v):
    (out/name).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def values(d):
    """Read key points directly, without fitting an interpolated camera curve."""
    curs={}
    for layer in d.animation_data.action.layers:
        for strip in layer.strips:
            for channel in strip.channelbags:
                for curve in channel.fcurves:
                    if channel.slot_handle!=d.animation_data.action_slot.handle:continue
                    curs[curve.data_path,curve.array_index]=curve
    return curs
def note(label,err,tol):
    ex=summary['max_error']
    ex[label]=max(ex.get(label,0),float(err))
    if err>tol:
        raise ValueError((label,err,tol))
def check_camera(q,cam):
    count=q['end']-q['start']
    assert cam['镜号']==q['n'] and cam.data.type=='PERSP'
    assert cam.data.sensor_fit in ('AUTO','HORIZONTAL') and abs(cam.data.sensor_width-36)<.00001
    channels=values(cam)
    channels.update(values(cam.data))
    channels=[channels[k,i] for k,c in [('location',3),('rotation_quaternion',4),('lens',1),('shift_y',1),('shift_x',1)]for i in range(c)]
    for fc in channels:
        assert len(fc.keyframe_points)==count
        assert (fc.keyframe_points[0].co.x,fc.keyframe_points[-1].co.x)==(q['start']+1,q['end'])
    for f in range(q['start']+1,q['end']+1):
        a=[fc.evaluate(f)for fc in channels]
        p,t=sample_pose(q,f)
        v=(Vector(p[3:6])-Vector(p[:3])).to_track_quat('-Z','Y')
        err=max(abs(i-j)for i,j in zip(a[:3],p[:3]))
        note('location_m',err,3e-5)
        note('quaternion',min(max(abs(v[i]*s-a[3+i])for i in range(4)) for s in (-1.,1.)),3e-6)
        note('lens_mm',abs(a[7]-p[6]),1.5e-5)
        note('sensor_shift',max(abs(a[8]-p[7]),abs(a[9]-p[8])),4e-7)
        summary['frame_checks']+=1
    summary['shot_checks']+=1
def flat(col,prop,d):
    buf=np.empty(len(col)*3,dtype=d)
    col.foreach_get(prop,buf)
    return buf.reshape(-1,3)
materials=[]
meshes=[]
objects=[]
look={}
object_by_key={}
def material(m):
    name=m.name if m else ''
    if name not in materials:materials.append(name)
    return materials.index(name)
def export_mesh(obj):
    d=obj.data
    slots=tuple(material(m.material)for m in obj.material_slots)
    unique=d.name,slots
    if unique in look:return look[unique]
    assert not obj.modifiers,(obj.name,list(obj.modifiers))
    mi=look[unique]=len(meshes)
    d.calc_loop_triangles()
    tri=d.loop_triangles
    pts=flat(d.vertices,'co','<f4')
    ft=flat(tri,'vertices','<i4')
    inds=np.empty(len(ft),dtype=np.int32)
    tri.foreach_get('material_index',inds)
    ids=np.asarray(slots or (material(None),),dtype='<i4')[inds]
    assert np.isfinite(pts).all()
    with (G/f'{mi:04}.bin').open('wb')as f:
        f.write(struct.pack('<4i',mi,len(pts),len(ft),0))
        pts.tofile(f)
        np.column_stack([ft,ids]).astype('<i4',copy=False).tofile(f)
    meshes.append([d.name,len(d.vertices),len(d.polygons),len(ft),list(slots)])
    return mi
def export_object(obj):
    k=obj.name
    if k in object_by_key:return object_by_key[k]
    i=object_by_key[k]=len(objects)
    objects.append([obj.name,export_mesh(obj),obj.get('原场景','09'),obj.get('原物件',obj.name),obj.get('图层','')])
    return i
def rows(m):return [[float(f)for f in a]for a in m]
def rays(sc,graph,cam,proj,rng,enabled):
    tests=[]
    O=cam.matrix_world.translation
    rot=cam.matrix_world.to_3x3()
    for ix in range(opt.rays):
        x=rng.randrange(W);y=rng.randrange(H)
        u=2*(x+.5)/W-1
        v=1-2*(y+.5)/H
        delta=rot@Vector(((u+proj[0][2])/proj[0][0],(v+proj[1][2])/proj[1][1],-1))
        yes,pt,normal,face,obj,X=sc.ray_cast(graph,O+delta*cam.data.clip_start,delta.normalized(),distance=cam.data.clip_end*delta.length)
        if not yes:
            tests.append([x,y,0,0,0.]);continue
        if obj.name not in enabled or face<0:
            raise ValueError((obj.name,face))
        at=obj.data.polygons[face].material_index
        mat=obj.material_slots[at].material if len(obj.material_slots)>at else None
        tests.append([x,y,enabled[obj.name],material(mat),round((pt-O).length/delta.length,7)])
    return tests
def register(sc,r,q,log):
    code=key(r,q['n'])
    f=sample(r,q)
    sc.frame_set(f)
    bpy.context.view_layer.update()
    cam=sc.camera
    assert cam['镜号']==q['n']
    assert abs(sc.view_settings.exposure-q['ev'])<.00001 and sc.cycles.samples==q['ss']
    graph=bpy.context.evaluated_depsgraph_get()
    pr=cam.calc_matrix_camera(graph,x=W,y=H)
    # Keep the full 64-bit inverse for projection. Blender object coordinates are 32-bit.
    mat=np.array(cam.matrix_world,dtype=np.float64)
    P=(np.array(pr,dtype=np.float64)@np.linalg.inv(mat))[[0,1,3]]
    obj=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
    seen={o.name:i+1 for i,o in enumerate(obj)}
    assert len(seen)==len(obj) and len(obj)<2048
    ix=[]
    print(code,len(obj),cam.data.clip_start,cam.data.clip_end,file=log)
    for ob in obj:
        u=export_object(ob)
        ix.append(u)
        mi=objects[u][1]
        positions=P@np.array(ob.matrix_world,dtype=np.float64)
        print(mi,' '.join(f'{v:.16g}'for v in positions.ravel()),file=log)
    rec={'id':code,'frame':f,'camera':cam.name,'camera_to_world':rows(cam.matrix_world),'projection':rows(pr),
         'lens_mm':cam.data.lens,'source':sample_pose(q,f)[1],'enabled':ix,
         'test':rays(sc,graph,cam,pr,random.Random(r+str(f)),seen)}
    summary['registration'][code]=rec
    report(f'{code} F{f:04d} {len(obj)} objects {len(meshes)} meshes')
with (out/'matrices.txt').open('w',encoding='ascii')as pf:
    print(W,H,file=pf)
    for i,r in enumerate('HA'):
        sc=SC[i+8]
        bpy.context.window.scene=sc
        markers={m.frame:m.camera for m in sc.timeline_markers if m.camera}
        for q in REELS[i]:
            j=q['n']
            if edition(r,j)!=edition_name:continue
            if opt.ids and key(r,j)not in opt.ids:continue
            cam=markers[q['start']+1]
            check_camera(q,cam)
            if not opt.keys_only:register(sc,r,q,pf)
if opt.ids and not opt.keys_only:assert set(opt.ids)==set(summary['registration'])
assert len(materials)<256
summary.update({'materials':materials,'meshes':meshes,'objects':objects,'width':W,'height':H})
write('register.json',summary)
report(str([edition_name,summary['frame_checks'],summary['shot_checks'],summary['max_error']]))
