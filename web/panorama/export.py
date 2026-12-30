"""Export geometry and actual frame visibility from scene 01 of the master.
Run inside Blender. Read the generated views.txt with cube.cpp in the output directory.
Object names and material names are the identity keys shared with the HTML viewer.
"""
from pathlib import Path
import sys,math,argparse,struct,json,time
import bpy
import numpy as np

P=Path(__file__).resolve().parent
def read(key):
    return json.loads((P/(key+'.json')).read_text(encoding='utf8'))
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--ids',nargs='*',help='Default: every station and period')
opts=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
if not __debug__ or not bpy.app.background or sys.byteorder!='little':
    raise RuntimeError('Use a little-endian system, headless Blender and enabled assertions')
cams=read('cams')
parts=read('parts')
meta=read('content')
materials={s[0]:i for i,s in enumerate(meta['mats'])}
assert len(materials)==len(meta['mats'])<256 and len(parts)<2048
keys=opts.ids or list(cams)
assert set(keys)<=set(cams)
scenes={int(s.name[:2]):s for s in bpy.data.scenes}
if not 16 in scenes:raise RuntimeError('Open Koelner_Dom_Master.blend')
scene=scenes[1]
bpy.context.window.scene=scene
objects=[scene.objects[r[0]] for r in parts[1:]]
assert len(objects)==sum(1 for o in scene.objects if o.type=='MESH')==len(set(objects))
folder=opts.out.resolve()
geo=folder/'geo'
geo.mkdir(parents=True,exist_ok=True)
(folder/'hit').mkdir(exist_ok=True)
meshes={}
def flat(seq,prop,n,dtype):
    buf=np.empty(len(seq)*n,dtype=dtype)
    seq.foreach_get(prop,buf)
    return buf.reshape(-1,n)
def write_mesh(d):
    if d.name in meshes:return meshes[d.name]
    k=len(meshes)
    d.calc_loop_triangles()
    vertices=flat(d.vertices,'co',3,np.float32)
    tris=flat(d.loop_triangles,'vertices',3,np.int32)
    slots=flat(d.loop_triangles,'material_index',1,np.int32).ravel()
    indices=np.array([materials[m.name]for m in d.materials],np.int32)[slots]
    assert np.max(tris)<len(vertices)
    with (geo/f'{k:04d}.geo').open('wb') as f:
        f.write(struct.pack('<iiii',k,len(vertices),len(tris),0))
        vertices.tofile(f)
        np.column_stack((tris,indices)).astype(np.int32,copy=False).tofile(f)
    meshes[d.name]=k
    return k
t=time.monotonic()
with (folder/'views.txt').open('w',encoding='utf8',newline='\n')as f:
    print(len(objects),file=f)
    for j,ob in enumerate(objects,1):
        row=parts[j]
        assert ob.parent is None and ob.data.name==row[4] and row[5]==len(ob.data.polygons),ob.name
        idx=write_mesh(ob.data)
        m=np.array(ob.matrix_basis)[:3].ravel().round(8)
        # Current rasterizer uses exact triangles. The bounds are a broad-phase hint only.
        print(j,idx,*m.tolist(),*row[6],file=f)
    print('Exported',len(objects),'objects and',len(meshes),'meshes',flush=True)
    schedule={}
    for key in keys:
        pose=cams[key]
        fr=pose['frame']
        assert fr==meta['photos'][key]['frame']
        if fr not in schedule:
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            schedule[fr]=[j for j,ob in enumerate(objects) if not ob.hide_render]
        active=schedule[fr]
        assert active
        print('hit/'+key+'.bin',*pose['loc'],len(active),*active,file=f)
        print('Pose',key,'frame',fr,len(active),'objects',flush=True)
print('Ready',len(keys),'views in',round(time.monotonic()-t,1),'seconds',flush=True)
