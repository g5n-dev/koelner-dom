"""One lens for every historical state. Run on Koelner_Dom_Master.blend.
The 48 principal views retain the architectural materials and share a
single projection for alignment at any zoom level.
"""
import bpy,json,sys,math,csv,argparse,os,time
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'film'))
from render import devices
sc=next(s for s in bpy.data.scenes if s.name.startswith('01'))
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--width',type=int,default=2304)
p.add_argument('--samples',type=int,default=72)
p.add_argument('--cpu',action='store_true')
p.add_argument('--years',nargs='*',type=int)
p.add_argument('--stone',action='store_true',help='Keep site and plaza colours from the full architectural scene.')
p.add_argument('--force',action='store_true')
p.add_argument('--view',type=float,nargs=2,default=(30.,24.))
p.add_argument('--scale',type=float,default=254)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and bpy.data.filepath
a.out.mkdir(exist_ok=True,parents=True)
with (ROOT/'index'/'营建史年表.csv').open(encoding='utf-8-sig')as f:
    dates={int(r[2]):int(r[4])for r in list(csv.reader(f))[1:]}
assert len(dates)==48 and [m.frame for m in sorted(sc.timeline_markers,key=lambda m:m.frame)]==list(dates.values())
bpy.context.window.scene=sc
def aim(name,data,at,target):
    o=bpy.data.objects.new(name,data)
    sc.collection.objects.link(o)
    o.location=at;o.rotation_euler=(Vector(target)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return o
def light(name,xyz,energy,color,size=0.):
    data=bpy.data.lights.new(name,'AREA'if size else'SUN')
    if size:data.shape='DISK';data.size=size
    else:data.angle=.067
    data.energy=energy;data.color=color
    return aim(name,data,xyz,(71,0,44))
r=sc.render;c=sc.cycles
r.engine='CYCLES';r.resolution_x=a.width;r.resolution_y=round(.84375*a.width)
r.resolution_percentage=100;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA'
r.image_settings.color_depth='8';r.film_transparent=True;r.image_settings.compression=24
r.use_persistent_data=True
c.device='GPU'if devices(a.cpu)else'CPU'
c.samples=a.samples;c.use_adaptive_sampling=True;c.adaptive_min_samples=min(10,a.samples)
c.adaptive_threshold=.021;c.use_denoising=True;c.denoising_input_passes='RGB_ALBEDO_NORMAL'
c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=4
c.seed=873;c.use_animated_seed=False
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.26;sc.view_settings.gamma=1.
# A fixed environment. Suppress only the photographic cyclorama.
hidden=[o for o in sc.objects if o.type=='LIGHT' or '摄影地面'in o.name]
for o in hidden:o.animation_data_clear();o.hide_render=True
sc.world=bpy.data.worlds.new('Werkstatt')
sc.world.color=(.343,.427,.587)
key=light('Evening',(-102,-80,218),4.97,(1.,.812,.588))
edge=light('Rim',(120,84,178),514527,(1.,.831,.618),130.)
fill=light('South aisle',(167,-131,107),164180,(.77,.87,1.),125.)
az,el=map(math.radians,a.view)
direction=Vector((-math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
target=Vector((71.,0.,47.25))
camera=bpy.data.cameras.new('Chronicle')
camera.type='ORTHO';camera.ortho_scale=a.scale;camera.clip_end=2500
cam=aim('Fixed station',camera,target+direction*560,target)
sc.camera=cam
bpy.context.view_layer.update()
catalogue={'camera':list(map(list,cam.matrix_world)),'ortho_scale':camera.ortho_scale,
           'render':[r.resolution_x,r.resolution_y],'years':dates,'samples':a.samples}
(a.out/'station.json').write_text(json.dumps(catalogue,indent=1)+'\n')
def ground():
    # The brass line marks the edge of the display, not a historical curb.
    def enamel(name,color,metal,rough):
        a=bpy.data.materials.new(name)
        bs=a.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*color,1.)
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
        return a
    slate=enamel('Cabinet · slate',(.028,.045,.064),.21,.54)
    brass=enamel('Cabinet · brass',(.74,.501,.239),.71,.325)
    for o in sc.objects:
        if o.type!='MESH':continue
        if not any(k in o.name for k in ['夯土与碎石','通向旧堂','近代石铺场地','通行带','广场与车站一侧']):continue
        for slot in o.material_slots:
            if slot.material and ('室外' in slot.material.name or '广场' in slot.material.name):
                slot.link='OBJECT';slot.material=slate
    for k in range(2):
        for u in (-1,1):
            m=bpy.data.meshes.new('Fillet')
            pos=[(71+u*99.282 if k else 71,0 if k else 65.347*u,-.822),
                 (71+u*97.42 if k else 71,0 if k else 63.45*u,.01)]
            for j in range(2):
                dims=[(.35,130.6,.237)if k else(198.52,.34,.237),(.142,126.88,.019)if k else(194.84,.14,.019)]
                x,y,z=pos[j];w,d,h=dims[j]
                v=[(x+w*xx/2,y+d*yy/2,z+h*zz/2)for zz in (-1,1)for xx,yy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
                mesh=m.copy()
                mesh.from_pydata(v,[],f);mesh.materials.append(brass)
                sc.collection.objects.link(bpy.data.objects.new('Cabinet · edge',mesh))
if not a.stone:ground()
start=time.monotonic()
for i,year in enumerate(a.years or dates):
    dest=a.out/(str(year)+'.png')
    if dest.is_file() and not a.force:continue
    t=time.monotonic()
    sc.frame_set(dates[year]);bpy.context.view_layer.update()
    assert sc.camera==cam and all(o.hide_render for o in hidden)
    tmp=(a.out/('temp_%d.png'%os.getpid())).resolve()
    sc.render.filepath=str(tmp)
    if 'FINISHED' not in bpy.ops.render.render(scene=sc.name,write_still=True):raise RuntimeError(dest.name)
    tmp.replace(dest)
    print('YEAR',year,'dt',round(time.monotonic()-t,1),'total',round(time.monotonic()-start,1),flush=True)

