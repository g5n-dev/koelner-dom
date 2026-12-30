"""Create self-contained base colour tiles from the project's original Blender materials.

Run on a release project in Blender's background mode. No source scene is saved.
Preserve the five packed window images. For pigment, stone and wood, photograph a
flat sample of the actual node graph without lighting, bump or display contrast.
"""
from pathlib import Path
import argparse,sys,json,math,hashlib
import bpy

def sample(m,cran):
    ns=m.node_tree.nodes
    noise=next((n for n in ns if n.type=='TEX_NOISE'),None)
    img=next((n.image for n in ns if n.type=='TEX_IMAGE'),None)
    brick=next((n for n in ns if n.type=='TEX_BRICK'),None)
    if cran:
        kind=m['类别']
        if kind==1:return ('timber',4.,1.4,1024)
        if kind in (2,3,4,5):return ('object',.88,.88,512)
        return None
    if m.name.startswith('彩塑'):
        if img:return ('uv',1.,1.,1024)
        if noise:return ('object',.59,.59,384)
        return None
    if img: return ('glass',1.,1.,img)
    if brick:
        w=brick.inputs['Brick Width'].default_value
        h=brick.inputs['Row Height'].default_value
        if brick.offset==0:return ('floor',w*8,h*12,1536)
        return ('vertical',w*8,h*(18 if h<.45 else 16),2048)
    if noise and not m.name.startswith(('分期','阶段')):
        return ('floor' if m.name.startswith('20 ')else 'box',4.5,4.5,1024)
    return None

def plane(s,camera,mat,how,width,height):
    side=how not in ('floor','timber','uv')
    corners=[(0,0),(width,0),(width,height),(0,height)]
    me=bpy.data.meshes.new('Sample')
    me.from_pydata([(x,0,y)if side else(x,y,0)for x,y in corners],[],[(0,1,2,3)])
    me.update()
    uv=me.uv_layers.new()
    for row,p in zip(uv.data,corners):
        row.uv=p if how=='timber'else(p[0]/width,p[1]/height)
    ob=bpy.data.objects.new('Colour swatch',me)
    s.collection.objects.link(ob)
    me.materials.append(mat)
    camera.data.sensor_fit='HORIZONTAL'
    camera.data.ortho_scale=width
    camera.rotation_euler=(math.pi/2 if side else 0,0,0)
    camera.location=(width/2,-32,height/2)if side else(width/2,height/2,32)
    return ob,me

def unlit(src):
    mat=src.copy()
    g=mat.node_tree
    bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    col=bs.inputs['Base Color']
    em=g.nodes.new('ShaderNodeEmission')
    if col.is_linked:g.links.new(col.links[0].from_socket,em.inputs[0])
    else:em.inputs[0].default_value=col.default_value
    g.links.new(em.outputs[0],next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    return mat

def setup(threads):
    sc=bpy.data.scenes.new('GLB swatches')
    sc.camera=bpy.data.objects.new('Ortho',bpy.data.cameras.new('Orthographic'))
    sc.camera.data.type='ORTHO'
    sc.collection.objects.link(sc.camera)
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.view_settings.exposure=0
    r=sc.render
    r.engine='CYCLES'
    r.threads_mode='FIXED'
    r.threads=threads
    r.resolution_percentage=100
    r.dither_intensity=.37
    r.image_settings.file_format='JPEG'
    r.image_settings.color_mode='RGB'
    r.image_settings.quality=96
    r.use_stamp=False
    # These additional switches control file metadata even without burn-in.
    for prop in dir(r):
        if prop.startswith('use_stamp_') and isinstance(getattr(r,prop),bool):
            setattr(r,prop,False)
    r.use_file_extension=True
    r.film_transparent=False
    c=sc.cycles
    c.device='CPU'
    c.max_bounces=0
    c.samples=2
    c.use_adaptive_sampling=False
    c.use_denoising=False
    c.seed=1322
    bpy.context.window.scene=sc
    return sc

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--threads',type=int,default=4)
    ap.add_argument('--scale',type=float,default=1.)
    ap.add_argument('--force',action='store_true')
    opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert bpy.app.background and 0<opt.scale<=2
    out=opt.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
    crane=len(scenes)==2
    assert crane or len(scenes) in (14,17)
    used={mat for sc in scenes[:1 if crane else 2] for o in sc.objects if o.type=='MESH' and not o.name.endswith('摄影地面')for mat in o.data.materials}
    materials=sorted(used,key=lambda m:m.name)
    scene=setup(opt.threads)
    meta={}
    for src in materials:
        if not src.node_tree: continue
        params=sample(src,crane)
        if not params: continue
        how,w,h,p=params
        key=hashlib.sha256((src.name+str(opt.scale)).encode()).hexdigest()[:16]
        fp=out/(key+('.png' if how=='glass'else '.jpg'))
        if not fp.is_file() or opt.force:
            if how=='glass':
                data=p.packed_file.data
                assert data[:4]==b'\x89PNG'
                fp.write_bytes(data)
            else:
                mat=unlit(src)
                ob,me=plane(scene,scene.camera,mat,how,w,h)
                r=scene.render
                r.resolution_x=max(64,round(p*opt.scale))
                r.resolution_y=max(64,round(p*opt.scale*h/w))
                r.filepath=str(out/(key+'-render.jpg'))
                assert 'FINISHED' in bpy.ops.render.render(write_still=True,scene=scene.name)
                Path(r.filepath).replace(fp)
                bpy.data.objects.remove(ob,do_unlink=True)
                bpy.data.meshes.remove(me)
                bpy.data.materials.remove(mat)
        if fp.stat().st_size<200:raise ValueError(fp)
        meta[src.name]=dict(file=fp.name,kind=how,width=w,height=h)
        print('TILE',len(meta),src.name,how,fp.stat().st_size,flush=True)
    (out/'tiles.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
    print('Created',len(meta),'tiles for',len(materials),'materials',flush=True)
if __name__=='__main__':main()
