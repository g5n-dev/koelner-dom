"""Validate the released crane study against the animation model, inside Blender.

This checks stored geometry, camera selection and kinematic contacts.
The sampled interference check is not a load or structural analysis.
"""
import argparse,sys,math,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import motion as mo
from rig import construct
from workers import people
from views import CUES,VIEWS

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--stride',type=int,default=24,help='Steps between additional triangle overlap checks')
    ap.add_argument('--force',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or not __debug__:raise RuntimeError('Run in Blender background mode')
    if opt.out.suffix!='.json'or opt.out.exists()and not opt.force:raise FileExistsError(opt.out)
    assert 1<=opt.stride<mo.N
    assert not list(bpy.utils.blend_paths(absolute=False,packed=False))
    assert all(not t.filepath and not t.use_module for t in bpy.data.texts)
    scene,cut=sorted(bpy.data.scenes,key=lambda sc:sc.name)
    assert len(bpy.data.cameras)==len(VIEWS)
    for sc in (scene,cut):
        assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(1,mo.N,24,1)
    assert sorted((m.frame,m.camera.name.split()[0])for m in cut.timeline_markers)==[(f,'K'+str(k))for f,k in CUES]
    bpy.context.window.scene=cut
    for f,k in CUES:
        cut.frame_set(f)
        assert cut.camera.name.split()[0]=='K'+str(k),f
    bpy.context.window.scene=scene
    batch=construct()
    people()
    meshes={o['构件记录']:o for o in scene.objects if o.type=='MESH'}
    assert len(meshes)==len(batch)==104
    obs={int(k[1:]):o for k,o in meshes.items()}
    stats=mo.check()
    for k,name,group,g,transform,description in batch:
        o=meshes[k]
        assert o['展区']==group and o['说明']==description
        assert o in cut.objects.values()
        assert o.data.validate(verbose=False) is False
        assert (len(o.data.vertices),len(o.data.polygons))==(len(g.p),len(g.f))
        xyz=np.empty(3*len(g.p),dtype='f')
        o.data.vertices.foreach_get('co',xyz)
        assert np.array_equal(xyz.reshape(-1,3),np.array(g.p,dtype='f'))
    geo={key:(tuple(p.co.copy()for p in o.data.vertices),tuple(list(p.vertices)for p in o.data.polygons))
        for key,o in obs.items()}
    def tree(k):
        v,f=geo[k];m=obs[k].matrix_world
        return BVHTree.FromPolygons([m@co for co in v],f)
    # Exclude intentional mating surfaces at bearing, mounting plate and decking.
    fixed={j:tree(j)for j in range(1,17)}
    def intersections(f):
        moving={};hits=[]
        def pair(i,j):
            if i not in moving:moving[i]=tree(i)
            if j not in fixed and j not in moving:moving[j]=tree(j)
            pairs=moving[i].overlap(fixed[j]if j in fixed else moving[j])
            if pairs:hits.append((f,i,j,len(pairs)))
        for i in (18,19,23,24,25,26,40,41,*range(27,40),*range(45,63)):
            for j in range(1,17):pair(i,j)
        for i in (24,25,26,31,34,37):
            for j in (18,19):pair(i,j)
        for i in (65,71,79,85):
            pair(i,18 if i<=71 else 19)
        for i in (69,70,75,76,83,84,89,90):
            owner=63+14*(i>=77)
            for j in (owner+3,owner+4,owner+9,owner+10):
                pair(i,j)
        return hits
    peak=0.;n=0;angular=0.;sole=0.;contact=0;grip=0.;hits=[]
    checks=[]
    for f in range(1,mo.N+1):
        scene.frame_set(f)
        state=mo.at(f)
        for k,name,group,g,transform,description in batch:
            ob=meshes[k]
            expected=transform(state)if callable(transform)else transform
            actual=np.asarray(ob.matrix_world,dtype=float)
            err=float(np.max(np.abs(expected-actual)))
            if err>3e-5:raise ValueError((f,k,name,err))
            peak=max(peak,err);n+=1
        for index,base in [(0,65),(1,79)]:
            wheel=obs[18+index].matrix_world.inverted()
            for j,k in enumerate((base,base+6)):
                a,rise,u=mo.foot_angle(state['phi'],index,j)
                if rise>1e-9:continue
                contact+=1
                p=wheel@(obs[k].matrix_world@Vector((0,0,-.093)))
                radius=math.hypot(p.x,p.z)
                sole=max(sole,abs(mo.TYRE-.032-radius))
                angular=max(angular,abs(math.remainder(math.atan2(p.z,p.x),mo.TREAD)))
        handle=obs[44].matrix_world@Vector((.272,-.776,0))
        palm=obs[104].matrix_world.translation
        grip=max(grip,(handle-palm).length)
        if (f-1)%opt.stride==0 or f==mo.N:
            checks.append(f);hits+=intersections(f)
        if f%96==0:print('Verified through frame',f,'contacts',contact,'overlaps',len(hits),flush=True)
    assert grip<1e-5 and angular<3e-6 and sole<.00055
    if hits:print('Overlap sample',hits[:36])
    assert not hits,'Check for unwanted overlaps'
    stats.update(objects=len(batch),animated=sum(bool(o.animation_data)for o in meshes.values()),
                vertices=sum(len(o.data.vertices)for o in meshes.values()),
                polygons=sum(len(o.data.polygons)for o in meshes.values()),
                shots=len(CUES),cameras=len(VIEWS),scene_matrices=n,maximum_matrix_coefficient_error=peak,
                tread_contacts=contact,maximum_contact_angle_error_rad=angular,
                maximum_contact_distance_m=sole,crank_grip_error_m=grip,overlap_samples=checks,
                sampled_unexpected_overlaps=len(hits))
    opt.out.parent.mkdir(parents=True,exist_ok=True)
    opt.out.write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Verified',len(meshes),'objects and',n,'transforms')
if __name__=='__main__':main()

