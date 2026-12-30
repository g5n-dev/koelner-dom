"""Blender-side independent comparison of a stratified sample of visibility texels."""
import bpy,math,json,sys,random,time,zlib
from pathlib import Path
import numpy as np
from mathutils import Vector
P=Path(__file__).resolve().parent
def read(name):return json.loads((P/(name+'.json')).read_text(encoding='utf8'))
objs=read('parts')[1:]
mat=read('content')['mats']
cam=read('cams')
rng=random.Random(15722)
import argparse
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--in-dir',type=Path,required=True,help='Contains hit/*.bin from cube.cpp')
cli.add_argument('--rays',type=int,default=57,help='Random probes per face')
cli.add_argument('--ids',nargs='*')
options=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
tag=options.in_dir.resolve()
args=options.ids or list(cam)
count=options.rays
scene=next(s for s in bpy.data.scenes if s.name.startswith('01'));bpy.context.window.scene=scene
stats=[]
def test(k):
    raw=zlib.decompress((tag/'hit'/(k+'.bin')).read_bytes())
    n=int(round(math.sqrt(len(raw)/24)))
    planes=np.frombuffer(raw,np.uint8).reshape(4,6,n,n)
    b=np.cumsum(planes,axis=-1,dtype=np.uint8).astype(np.uint16)
    del raw,planes
    ids=b[0]+((b[1]&7)<<8);mid=b[2]
    code=(b[1]>>3)*256+b[3]
    depth=np.exp2(code/512.-7)
    scene.frame_set(cam[k]['frame']);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    origin=Vector(cam[k]['loc'])
    ok=0;okn=0;okm=0;err=0;total=0
    for j in range(count):
        for f in range(6):
            a=rng.randrange(n);d=rng.randrange(n);ind=(f,d,a)
            obj=int(ids[ind])-1
            nm=objs[obj][0] if obj>=0 else None
            if nm and '摄影地面'in nm:continue
            u=2*(a+.5)/n-1;v=2*(d+.5)/n-1
            direction=Vector([(1,-u,-v),(-1,u,-v),(u,1,-v),(-u,-1,-v),(v,-u,1),(-v,-u,-1)][f])
            dist=depth[ind]*direction.length
            direction.normalize()
            hit,loc,nor,fi,ob,m=scene.ray_cast(dg,origin,direction,distance=3350.)
            total+=1
            if not hit:
                if nm is None:ok+=1;okn+=1;okm+=1
                else:print('No Hit',k,ind,nm,flush=True)
                continue
            material=ob.material_slots[ob.data.polygons[fi].material_index].material.name
            mname=mat[mid[ind]][0]
            error=abs((loc-origin).length-dist)/dist
            if error<.001:ok+=1
            if ob.name==nm:okn+=1
            if material==mname:okm+=1
            if error>.001 or nm!=ob.name or mname!=material:print('diff',k,ind,nm,ob.name,mname,material,round(error,6),flush=True)
            err=max(float(error),err)
    print('tested',k,'depth/object/material',total,ok,okn,okm,'max',err,flush=True)
    stats.append(dict(k=k,total=total,depth=ok,object=okn,material=okm,max=err))
t=time.perf_counter()
for k in args:test(k)
print('seconds',time.perf_counter()-t,flush=True)
(tag/'ray.json').write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
if any(x['depth']<x['total']*.995 for x in stats):raise RuntimeError('Review the differences')

