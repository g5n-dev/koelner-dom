"""Make the stand-alone crane exhibit. Run in a new Blender 5.2 background session.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P crane/build.py -- --out build/Koelner_Dom_Kran.blend --stats build/crane.json
"""
import argparse,json,sys,time,os,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix,Quaternion
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import motion as mo
from fabric import *
from views import VIEWS,CUES
from rig import construct

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--stats',type=Path)
cli.add_argument('--force',action='store_true')
cli.add_argument('--pose',type=int,help='Only build the given still, for lighting tests')
cli.add_argument('--empty',action='store_true',help='Show only the mechanism and the wall')
args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
if not bpy.app.background or bpy.data.filepath or not __debug__:raise RuntimeError('Use background factory startup')
target=args.out.resolve()
if target.suffix!='.blend' or target.exists() and not args.force:raise FileExistsError(target)
if args.stats and (args.stats.suffix!='.json'or args.stats.exists() and not args.force):raise FileExistsError(args.stats)
if args.pose is not None and not 1<=args.pose<=mo.N:raise ValueError(args.pose)
t0=time.monotonic()
def report(*v):print('%6.2f'%(time.monotonic()-t0),*v,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='00   南塔木吊机  ·  Kölner Domkran'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
def child(label,parent):
    col=bpy.data.collections.new(label)
    parent.children.link(col)
    return col
groups=[child(k+'   '+title,scene.collection)for k,title,desc in COLS]
front=child('02a   近侧斜撑',groups[1])
optics=child('11   日光与机位',scene.collection)
def attach(coll,name,data):
    ob=bpy.data.objects.new(name,data);coll.objects.link(ob)
    return ob
def colour(hexstring):
    def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    return [linear(x/255)for x in bytes.fromhex(hexstring)]+[1.]
def surface(tag):
    title,hexcode,rough,metal,family=PALETTE[tag]
    mat=bpy.data.materials.new(title)
    mat['颜料']=tag
    mat['类别']=family
    base=colour(hexcode)
    mat.diffuse_color=base
    mat.metallic=metal
    mat.roughness=rough
    mat.use_nodes=True
    graph=mat.node_tree
    nodes=graph.nodes
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    bs.location=(400,80)
    next(n for n in nodes if n.type=='OUTPUT_MATERIAL').location=(733,80)
    bs.inputs['Base Color'].default_value=base
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    def link(a,out,b,slot):graph.links.new(a.outputs[out],b.inputs[slot])
    def add(t,x,y):
        a=nodes.new('ShaderNode'+t);a.location=(x,y);return a
    if family:
        coord=add('TexCoord',-977,196)
        mul=add('VectorMath',-771,185)
        mul.operation='MULTIPLY'
        mul.inputs[1].default_value=(2.36,43.,1.)if family==1 else(1.,1.,1.)
        link(coord,'UV' if family==1 else 'Object',mul,0)
        tex=add('TexNoise',-531,198)
        link(mul,'Vector',tex,'Vector')
        tex.inputs['Scale'].default_value=[1,1.7,13.,5.6,63.,98.,22.][family]
        tex.inputs['Detail'].default_value=4
        tex.inputs['Roughness'].default_value=.61
        ramp=add('ValToRGB',-275,195)
        link(tex,'Fac',ramp,'Fac')
        ratio=[.0,.49,.33,.32,.34,.16,.09][family]
        for i,p0 in enumerate([.237,.780]):
            elem=ramp.color_ramp.elements[i]
            elem.position=p0
            elem.color=[min(1.,a*(1+(-1 if i==0 else .74)*ratio))for a in base[:3]]+[1.]
        link(ramp,'Color',bs,'Base Color')
        bump=add('Bump',82,-231)
        bump.inputs['Strength'].default_value=.27 if family in [1,3]else .13
        bump.inputs['Distance'].default_value=.014 if family in [1,3]else .002
        link(tex,'Fac',bump,'Height');link(bump,'Normal',bs,'Normal')
    return mat
MAT={k:surface(k)for k in PALETTE}
def install(key,name,j,mesh,pose,role):
    data=bpy.data.meshes.new(key+' · '+name)
    data.from_pydata(mesh.p,[],mesh.f)
    subgroup=front if name.startswith('正面 ·') else groups[j-1]
    ob=attach(subgroup,key+'  '+name,data)
    ob['构件记录']=key
    ob['展区']=j
    ob['说明']=role
    palette=list(dict.fromkeys(mesh.m))
    for k in palette:data.materials.append(MAT[k])
    data.polygons.foreach_set('material_index',np.array([palette.index(k)for k in mesh.m],dtype=np.int32))
    data.polygons.foreach_set('use_smooth',np.array(mesh.smooth,dtype=bool))
    u=data.uv_layers.new(name='木纹走向')
    u.data.foreach_set('uv',np.asarray(mesh.uv,dtype=np.float32).ravel())
    data.update()
    if data.validate(verbose=False):raise ValueError('Invalid geometry '+name)
    ob.rotation_mode='QUATERNION'
    if not callable(pose):ob.matrix_world=Matrix(pose);return ob
    times=[args.pose] if args.pose else range(1,mo.N+1)
    values=[];last=None
    for f in times:
        m=Matrix(pose(mo.at(f)))
        pos,q,sc=m.decompose()
        if last is not None and last.dot(q)<0:q.negate()
        last=q
        values.append([*pos,*q,*sc])
    vals=np.array(values,dtype='f')
    if not np.all(np.isfinite(vals)):raise ValueError(name)
    for prop,a,b in [('location',0,3),('rotation_quaternion',3,7),('scale',7,10)]:
        setattr(ob,prop,vals[0,a:b])
        if len(values)>1:
            for h in range(a,b):
                if np.ptp(vals[:,h])>1e-7:ob.keyframe_insert(data_path=prop,index=h-a,frame=1,group='运动 · 24 fps')
    an=ob.animation_data
    if an and an.action:
        indices={'location':0,'rotation_quaternion':3,'scale':7}
        for layer in an.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        data=vals[:,indices[fc.data_path]+fc.array_index]
                        # Drop only the interiors of exact constant intervals.
                        mask=np.r_[True,(data[1:-1]!=data[:-2]) | (data[1:-1]!=data[2:]),True]
                        frames=np.nonzero(mask)[0].astype('f')+1
                        pts=fc.keyframe_points
                        pts.add(len(frames)-1)
                        pts.foreach_set('co',np.column_stack((frames,data[mask])).astype('f').ravel())
                        for q0 in pts:q0.interpolation='LINEAR'
                        fc.update()
    return ob

def camera(index,title,aim,eye,width):
    name=index+'   '+title
    d=bpy.data.cameras.new(name);d.type='ORTHO';d.ortho_scale=width
    d.clip_start=.027;d.clip_end=430.;d.passepartout_alpha=1
    a=attach(optics,name,d)
    a.location=eye
    a.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    return a
def lamp(name,at,energy,rgb,width,aim):
    d=bpy.data.lights.new(name,type='AREA');d.shape='DISK';d.size=width;d.energy=energy;d.color=rgb
    a=attach(optics,name,d)
    a.location=at;a.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
def stage(sc):
    sc.world=bpy.data.worlds.new('展柜 · 柔光')
    sc.world.color=(.029,.045,.069)
    sc.world.use_nodes=True
    g=sc.world.node_tree
    g.nodes.clear()
    def make(k,x,y):a=g.nodes.new('ShaderNode'+k);a.location=(x,y);return a
    ray=make('LightPath',-467,269)
    src=make('Background',-453,-90)
    src.inputs['Color'].default_value=(.648,.746,.88,1);src.inputs['Strength'].default_value=.70
    color=make('Background',-453,-272)
    color.inputs['Color'].default_value=(.015,.034,.052,1);color.inputs['Strength'].default_value=1.
    mix=make('MixShader',-121,0)
    out=make('OutputWorld',174,0)
    for a,i,b,j in [(ray,0,mix,0),(src,0,mix,1),(color,0,mix,2),(mix,0,out,0)]:g.links.new(a.outputs[i],b.inputs[j])
    lamp('天窗',(-6,-14,22),5485,(1,.82,.644),10,(3,0,7))
    lamp('逆光',(8,9,19),7248,(.833,.924,1),8.4,(1,0,8))
    lamp('石面反光',(15,-6,11),1890,(1,.765,.527),7,(6,0,4))
    soft=bpy.data.lights.new('窗外 · 日光',type='SUN')
    soft.angle=.169;soft.energy=2.12;soft.color=(1,.905,.774)
    sun=attach(optics,'窗外 · 日光',soft)
    sun.rotation_euler=Vector((.74,.63,-1)).to_track_quat('-Z','Y').to_euler()
    sc.frame_start=1;sc.frame_end=mo.N
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='METERS'
    sc.render.resolution_x=2560;sc.render.resolution_y=1600;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.fps=mo.RATE;sc.render.fps_base=1
    sc.render.filepath='//render/hoist_'
    sc.render.engine='CYCLES'
    sc.cycles.samples=96;sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.2
    sc['位置']='南塔顶 · 局部坐标，1 个 Blender 单位 = 1 米。独立展件。'
    sc['取材']='以中世纪工地为背景解释吊运原理。双踏轮、卷索、肢体动作与用时均为推演。'
    sc['工序']='第 1 至 1009 帧，24 fps。两端相隔 42 秒，最后一帧供检查。'
    sc['主工程']='参见营建史 H20，取材场景 01，第 1345 帧。'
def notes():
    txt=bpy.data.texts.new('00   阅读说明.txt')
    txt.write((P/'exhibit.zh.txt').read_text(encoding='utf-8'))
    txt.cursor_set(0,character=0)
    for name in ['fabric','motion','housing','rig','views','workers','build']:
        f=P/(name+'.py')
        if not f.is_file():continue
        t=bpy.data.texts.new('源码 · '+f.name)
        t.write(f.read_text(encoding='utf-8'));t.cursor_set(0,character=0)
    return txt
def layout(cam,tx):
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER'and space.params:
                    prm=space.params;prm.directory=b'/'*1023;prm.directory=b'//'
                    if hasattr(prm,'filename'):
                        try:prm.filename='_'*240;prm.filename=''
                        except (TypeError,AttributeError):pass
            s=area.spaces.active
            if area.type=='TEXT_EDITOR':
                s.text=tx;s.show_word_wrap=True;s.show_line_numbers=False
            if area.type!='VIEW_3D':continue
            s.clip_start=.012;s.clip_end=800;s.use_local_camera=False;s.camera=cam
            s.region_3d.view_location=(4,-.2,8.7)
            s.region_3d.view_distance=28.
            s.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            s.shading.type='SOLID';s.shading.light='STUDIO';s.shading.color_type='MATERIAL'
            s.shading.studio_light='outdoor.sl';s.shading.show_cavity=True
            s.shading.cavity_type='BOTH';s.shading.background_type='WORLD'
            if screen.name.startswith('Layout'):
                s.region_3d.view_perspective='CAMERA';s.region_3d.view_camera_zoom=-8.25
                s.overlay.show_overlays=False
def build():
    meta=mo.check()
    batch=construct()
    if not args.empty:
        from workers import people
        people()
    report('Generating',len(batch),'objects')
    for n,row in enumerate(batch):
        install(*row)
        if n%25==0:report(n,row[1])
    stage(scene)
    cams=[camera(*v)for v in VIEWS]
    scene.camera=cams[0]
    for f,t,d in mo.PHASES:scene.timeline_markers.new(t,frame=f)
    tx=notes();layout(cams[0],tx)
    scene.frame_set(1)
    # A single shared geometry set, plus a cutaway layer with the camera changes.
    bpy.context.window.scene=scene
    bpy.ops.scene.new(type='LINK_COPY')
    close=bpy.context.scene;close.name='01   吊运分解  ·  Nahansichten'
    close.render.filepath='//render/detail_'
    close.timeline_markers.clear()
    for f,index in CUES:
        label=VIEWS[index][1]
        m=close.timeline_markers.new(label,frame=f)
        m.camera=cams[index]
    close.camera=cams[0]
    lc=close.view_layers[0].layer_collection
    lc.children[groups[2].name].exclude=True
    lc.children[groups[1].name].children[front.name].exclude=True
    close.frame_set(1)
    bpy.context.window.scene=scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    meta.update(objects=len(batch),animated=sum(bool(o.animation_data)for o in scene.objects if o.type=='MESH'),
                vertices=sum(len(g[3].p)for g in batch),polygons=sum(len(g[3].f)for g in batch),cameras=len(cams),
                timestamps=mo.PHASES,cuts=CUES)
    report('Mesh data',meta['vertices'],meta['polygons'])
    target.parent.mkdir(parents=True,exist_ok=True)
    if args.stats:
        args.stats.parent.mkdir(exist_ok=True,parents=True)
        args.stats.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    assert not list(bpy.utils.blend_paths(absolute=False,packed=False))
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    report('Saved',target.name)
if __name__=='__main__':build()

