"""Bake the Kran Blender file for an offline WebGL 2 renderer, including all poses.

Run after verifying the public crane model with crane/verify.py. The little-endian
layout is described by data.json. No animation curves are approximated. The first
3 rows of each 4-by-4 matrix are stored as float32, for all 104 objects at every
frame including the final inspection frame. Only corner normals and UV precision
are reduced in the full model. A second, decimated index range is used on slow
devices during navigation. The .bin file is an ordinary gzip stream.
"""
import argparse,gzip,sys,os,json,hashlib
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'crane'))
from fabric import PALETTE,COLS
from views import VIEWS,CUES
import motion as mo

def read(coll,attr,n,dtype='f'):
    data=np.empty(n*len(coll),dtype=dtype)
    coll.foreach_get(attr,data)
    return data.reshape(-1,n)if n>1 else data

def bake(target):
    assert sys.byteorder=='little'
    scene,cut=sorted(bpy.data.scenes,key=lambda s:s.name)
    bpy.context.window.scene=scene
    scene.frame_set(1)
    obs=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o['构件记录'])
    assert len(obs)==104 and scene.frame_end==mo.N
    omitted={o.name for o in obs if o.name not in cut.view_layers[0].objects}
    names=list(PALETTE)
    lut=list(PALETTE.values())
    cams=[]
    for k,label,at,eye,width in VIEWS:
        cam=next(o for o in scene.objects if o.type=='CAMERA'and o.name.split()[0]==k)
        assert abs(cam.data.ortho_scale-width)<.00001 and cam.data.type=='ORTHO'
        assert (cam.location-Vector(eye)).length<.00001
        cams.append([k,label,at,eye,width])
    info=dict(format='Domkran1',fps=mo.RATE,frames=mo.N,parts=[],groups=COLS,palette=lut,
              views=cams,cues=CUES,vertexStride=24)
    dt=np.dtype([('position','<f4',3),('normal','<i2',3),('material','u1'),('part','u1'),('uv','<f2',2)])
    assert dt.itemsize==24 and len(names)<256
    vbuf=[];ibuf=[];n=0;t=0
    def mesh_buffers(me,j):
        me.calc_loop_triangles()
        material_ids=np.array([names.index(m['颜料'])for m in me.materials],dtype='uint8')
        pos=read(me.vertices,'co',3)
        normals=read(me.corner_normals,'vector',3)
        uv=read(me.uv_layers.active.data,'uv',2)
        idx=read(me.loops,'vertex_index',1,'i')
        face_mat=read(me.polygons,'material_index',1,'i')
        count=read(me.polygons,'loop_total',1,'i')
        assert np.isfinite(pos).all() and np.isfinite(uv).all() and np.isfinite(normals).all()
        arr=np.empty(len(idx),dtype=dt)
        arr['position']=pos[idx]
        arr['normal']=np.rint(np.clip(normals,-1.,1.)*32767).astype('<i2')
        arr['material']=np.repeat(material_ids[face_mat],count)
        arr['part']=j
        arr['uv']=uv
        assert np.isfinite(arr['uv']).all()
        # Deduplicate identical corners while keeping the mesh's draw order local.
        raw=arr.view('V24')
        _,unique,faces=np.unique(raw,return_index=True,return_inverse=True)
        order=unique.argsort()
        remap=np.empty(len(order),dtype='uint32')
        remap[order]=np.arange(len(order),dtype='uint32')
        table=remap[faces.ravel()]
        vb=arr[unique[order]]
        assert vb[table].tobytes()==arr.tobytes()
        tri=read(me.loop_triangles,'loops',3,'i')
        ii=table[tri]
        assert len(tri)==sum(len(f.vertices)-2 for f in me.polygons)
        return pos,vb,ii
    for j,o in enumerate(obs,1):
        me=o.data
        pos,vb,ii=mesh_buffers(me,j)
        bounds=[pos.min(axis=0).tolist(),pos.max(axis=0).tolist()]
        info['parts'].append(dict(id=j,key=o['构件记录'],name=o.name.split('  ',1)[1],label=o['说明'],group=o['展区'],
            omit=o.name in omitted,animated=bool(o.animation_data),start=t,count=ii.size,points=len(me.vertices),
            polygons=len(me.polygons),bounds=bounds))
        vbuf.append(vb);ibuf.append(ii+n);n+=len(vb);t+=ii.size
    info.update(fullVertices=n,fullIndices=t)
    # Temporary local modifiers are never saved back into the source file.
    modified=[]
    for j,o in enumerate(obs,1):
        part=info['parts'][j-1]
        if part['count']<690 or j in (11,12,13,14,15,24,25,26,40):continue
        mod=o.modifiers.new('Navigation mesh','DECIMATE')
        mod.ratio=max(180/part['count'],.052 if j>=63 else .030 if j in [24,25,26] else .117)
        mod.use_collapse_triangulate=True
        modified.append((o,mod))
    dg=bpy.context.evaluated_depsgraph_get()
    dg.update()
    for j,o in enumerate(obs,1):
        part=info['parts'][j-1]
        if j in (11,12,13,14,40):
            me=o.data
            me.calc_loop_triangles()
            # Show slate faces without their narrow edges. Skip individual chisel marks.
            fm=[m['颜料']for m in me.materials]
            ids=read(me.loop_triangles,'polygon_index',1,'i')
            tags=np.array(fm)[read(me.polygons,'material_index',1,'i')[ids]]
            mask=(tags!='chisel')if j==40 else((ids%6==1)|(tags=='lead'))
            ii=ibuf[j-1][mask]
            part.update(nav=t,navSize=ii.size)
            ibuf.append(ii);t+=ii.size
            continue
        if j in (24,25,26):
            # First 36 triangles are the core cylinder. Keep it unbroken in motion.
            part.update(nav=part['start'],navSize=108)
            continue
        if not o.modifiers:
            part.update(nav=part['start'],navSize=part['count'])
            continue
        me=o.evaluated_get(dg).data
        _,vb,ii=mesh_buffers(me,j)
        part.update(nav=t,navSize=ii.size)
        vbuf.append(vb);ibuf.append(ii+n);n+=len(vb);t+=ii.size
    for o,mod in modified:o.modifiers.remove(mod)
    bpy.context.view_layer.update()
    print('Full',info['fullIndices']//3,'navigation',sum(p['navSize']for p in info['parts'])//3,flush=True)
    vertices=np.concatenate(vbuf);indices=np.concatenate(ibuf)
    assert 0<=indices.min()<=indices.max()<n
    assert all(p['key']==f'K{p["id"]:03}'for p in info['parts'])
    assert sorted(p['group']for p in info['parts']if p['omit'])[0]==2
    assert set(p['group']for p in info['parts']if p['omit'])=={2,3}
    print('Web corners',n,'triangles',t//3,'peel',len(omitted),flush=True)
    matrices=np.empty((mo.N,len(obs),3,4),dtype='<f4')
    measures=[]
    for f in range(mo.N):
        scene.frame_set(f+1)
        for j,o in enumerate(obs):
            x=o.matrix_world
            matrices[f,j]=[x[0],x[1],x[2]]
        st=mo.at(f+1)
        measures.append([round(x,7) for x in (st['q'][1]-mo.at(1)['q'][1],mo.at(1)['q'][0]-st['q'][0],
            abs(st['slope']*180/mo.pi),st['phi']/mo.tau,st['pull_in'],st['sway']*180/mo.pi,
            st['stone'][1]-mo.STONE-mo.HEIGHT/2,st['travel'])])
    assert np.isfinite(matrices).all()
    info.update(vertices=n,indices=t,readings=measures)
    # Make adjacent keys of each channel neighbors for DEFLATE, bit-exact.
    planes=matrices.reshape(mo.N,-1).view(np.uint8).T.copy().tobytes()
    v=vertices.tobytes();i=indices.astype('<u4').tobytes()
    raw=v+i+planes
    compressed=bytearray(gzip.compress(raw,compresslevel=9,mtime=0))
    compressed[9]=255
    assert gzip.decompress(compressed)==raw
    hexdigest=lambda b:hashlib.sha256(b).hexdigest()
    info.update(bytes=len(raw),sha256=hexdigest(compressed),matrix_sha256=hexdigest(matrices.tobytes()))
    target.mkdir(exist_ok=True,parents=True)
    (target/'scene.bin').write_bytes(compressed)
    (target/'data.json').write_text(json.dumps(info,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print('WebGL',len(compressed),'bytes',info['sha256'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--force',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or not bpy.data.filepath or not __debug__:raise RuntimeError('Open the model in Blender background mode')
    if not opt.force and any((opt.out/k).exists()for k in ['scene.bin','data.json']):raise FileExistsError(opt.out)
    bake(opt.out)
