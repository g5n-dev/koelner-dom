"""Extract just the two CC0 meshes used by Atelier. No rig, scripts or textures.
Run inside a fresh Blender process, with --disable-autoexec, using the official
human_base_meshes_bundle.blend as input. The precision of coordinates in the
output is one micrometre. A compact, deterministic file format also preserves
Dan Ulrich's UVs and face sets for studying the base topology.
"""
from pathlib import Path
import bpy,numpy as np,sys,json,gzip
root=Path(sys.argv[sys.argv.index('--')+1])
root.mkdir(exist_ok=True,parents=True)
assert 'All provided assets are public domain under the CC0 license' in bpy.data.texts['README'].as_string()
for key,name in [('visage','GEO-head_animation_realistic'),('manus','Hand  - Realistic')]:
    ob=bpy.data.objects[name]
    author=ob.asset_data if key=='manus' else bpy.data.collections['Head (Animation) - Realistic'].asset_data
    assert author.license=='CC0' and author.author=='Dan Ulrich'
    if key=='visage':
        eye=bpy.data.objects[name+'.sclera.L']
        cen=np.array(ob.matrix_world.inverted()@eye.location)*900
        centre=[float(-cen[1]-81.2),float(cen[0]),float(cen[2]-162.3)]
        print('Eye centre',centre)
    else:centre=[]
    me=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    xyz=np.array([v.co for v in me.vertices])*1000
    if key=='visage':
        xyz=np.column_stack((-xyz[:,1],xyz[:,0],xyz[:,2]))*.90-[81.2,0,162.3]
    sets=me.attributes['.sculpt_face_set']
    obj={'author':author.author,'license':author.license,'asset':name,
         'source':'Blender Studio, Human Base Meshes v1.4.1',
         'points':np.rint(xyz*1000).astype(int).tolist(),
         'polygons':[list(p.vertices) for p in me.polygons],
         'group':[s.value for s in sets.data],
         'uv':np.rint(np.array([l.uv for l in me.uv_layers[0].data])*1000000).astype(int).tolist(),
         'centre':np.rint(np.asarray(centre)*1000).astype(int).tolist()}
    name=root/(key+'.json.gz')
    with name.open('wb') as f:
        with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as z:
            z.write((json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    print('Extracted',name,len(me.vertices),len(me.polygons),xyz.min(0),xyz.max(0))

