from pathlib import Path
import bpy,numpy as np, json,collections,struct,math,mathutils
import sys,argparse
cli=argparse.ArgumentParser(description="Export the 3D reader meshes from the standard edition")
cli.add_argument("--out",type=Path,required=True)
G=cli.parse_args(sys.argv[sys.argv.index("--")+1:]).out.resolve()
G.mkdir(parents=True,exist_ok=True)
if next(G.glob("*.geo"),None):raise FileExistsError(G)
s={int(sc.name[:2]):sc for sc in bpy.data.scenes}
db={'meshes':[],'materials':[],'images':[],'scenes':{},'cameras':{}}
images=[im for im in bpy.data.images if im.packed_file]
for i,image in enumerate(images):
    fp=G/('texture%d.png'%i)
    fp.write_bytes(image.packed_file.data)
    db['images'].append([image.name,fp.name,list(image.size)])
usedm=[]
for m in bpy.data.materials:
    inp=m.node_tree
    if not inp:continue
    bs=next((n for n in inp.nodes if n.type=='BSDF_PRINCIPLED'),None)
    tex=next((n for n in inp.nodes if n.type=='TEX_IMAGE'),None)
    color=m.diffuse_color[:3] if not bs or bs.inputs[0].is_linked else bs.inputs[0].default_value[:3]
    srgb=np.clip(np.array(color)**(1./2.4)*1.055-.055,0.,1.)
    db['materials'].append(dict(name=m.name,rgb=(srgb*255).round().astype(int).tolist(),tex=images.index(tex.image) if tex else -1,metal=round(m.metallic,2),rough=round(m.roughness,2)))
    usedm.append(m)
assert len(usedm)<256
byname={}
def flat(obs,key,arity,typ='i'):
    buf=np.empty(len(obs)*arity,dtype=typ)
    obs.foreach_get(key,buf)
    return buf.reshape(len(obs),arity)
def data(d):
    if d.name in byname:return byname[d.name]
    idx=len(db['meshes'])
    byname[d.name]=idx
    d.calc_loop_triangles()
    vs=flat(d.vertices,'co',3,'f')
    tris=flat(d.loop_triangles,'vertices',3)
    triMat=flat(d.loop_triangles,'material_index',1).ravel()
    ms=np.array([usedm.index(ma) for ma in d.materials],dtype=np.uint32)[triMat]
    info=dict(name=d.name,id=idx,nv=len(vs),nt=len(tris),bb=[vs.min(0).tolist(),vs.max(0).tolist()],materials=np.unique(ms).tolist(),hasuv=bool(d.uv_layers))
    with (G/('%04d.geo'%idx)).open('wb')as f:
        f.write(struct.pack('IIII',idx,len(vs),len(tris),int(bool(d.uv_layers))))
        vs.tofile(f)
        np.column_stack([tris,ms.astype(np.int32)]).tofile(f)
        if d.uv_layers:
            coords=flat(d.uv_layers.active.uv,'vector',2,'f')
            lo=flat(d.loops,'vertex_index',1).ravel()
            uv=np.zeros((len(vs),2),np.float32)
            uv[lo]=coords
            uv.tofile(f)
    db['meshes'].append(info)
    return idx
for j in (1,0,3,4,6,9,12,13):
    obj=[]
    for o in s[j].objects:
        if o.type!='MESH':continue
        me=data(o.data)
        assert not o.parent
        M=np.array(o.matrix_basis)[:3]
        obj.append(dict(name=o.name,i=me,group=o.get('图层','02/图纸'),m=M.ravel().round(8).tolist()))
        if j in (12,13):
            obj[-1].update(plate=o.get('图版',o.get('剖切机位','')),source=o.get('原物件',''))
    db['scenes'][str(j)]=obj
    print('GEOM',j,len(obj),len(db['meshes']),sum(t['nt']for t in db['meshes']),sum(db['meshes'][e['i']]['nt']for e in obj),flush=True)
for j in (0,1,3,4,6,7,10,11,12,13):
    sc=s[j]
    bpy.context.window.scene=sc
    for o in sc.objects:
        if o.type!='CAMERA':continue
        key=o.name.split(' ')[0]
        if j==7 and not key.startswith('J'):continue
        if j==1 and not key.startswith('K'):continue
        frames=[1] if j!=11 else [1,239]
        for f in frames:
            sc.frame_set(f)
            c=o.data
            db['cameras'][key+('_1' if j==11 and f==1 else '')]=dict(name=o.name,co=list(o.location),mx=np.array(o.matrix_world).tolist(),shift=[c.shift_x,c.shift_y],lens=c.lens,ortho=c.ortho_scale if c.type=='ORTHO' else 0)
assert len(db['meshes'])>=605
(G/'base.json').write_text(json.dumps(db,ensure_ascii=False))
print('Saved',len(db['cameras']),'cameras and',len(usedm),'materials')
