"""科隆大教堂。离线渲染 360° 等距柱状全景。运行时使用出图场景的副本数据，绝不保存原文件。"""
from pathlib import Path
import os,sys,json,math,argparse,time
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('ids',nargs='*')
parser.add_argument('--width',type=int,default=8192)
parser.add_argument('--samples',type=int,default=64)
parser.add_argument('--cpu',action='store_true')
parser.add_argument('--force',action='store_true')
parser.add_argument('--probe',action='store_true')
parser.add_argument('--directory',default='full')
opt=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
spec=json.loads((P/'cams.json').read_text())
tstart=time.perf_counter()
def run():
    scene=next(sc for sc in bpy.data.scenes if sc.name.startswith('01'))
    bpy.context.window.scene=scene
    Cy=scene.cycles;Rd=scene.render
    Rd.engine='CYCLES'
    Cy.device='CPU'
    if not opt.cpu:
        pref=bpy.context.preferences.addons['cycles'].preferences
        for tp in ['METAL','OPTIX','CUDA','HIP','ONEAPI']:
            try:
                pref.compute_device_type=tp;pref.refresh_devices()
                for d in pref.devices:d.use=(d.type==tp)
                if any(d.use for d in pref.devices):
                    Cy.device='GPU';break
            except Exception:continue
    cam=bpy.data.cameras.new('360')
    cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR'
    cam.clip_start=.016;cam.clip_end=3350
    view=bpy.data.objects.new('VR',cam)
    scene.collection.objects.link(view);scene.camera=view
    # 中央视向正东，上方为天顶。北在左。方位角以地理北为零。
    view.rotation_euler=(math.pi/2,0,-math.pi/2)
    W=opt.width;HH=W//2
    assert W%2==0
    Rd.resolution_x=W;Rd.resolution_y=HH;Rd.resolution_percentage=100
    Rd.image_settings.file_format='PNG';Rd.image_settings.color_mode='RGB'
    Rd.image_settings.color_depth='8';Rd.image_settings.compression=12
    Rd.use_persistent_data=True
    Rd.film_transparent=False
    Cy.use_denoising=True;Cy.denoiser='OPENIMAGEDENOISE'
    if hasattr(Cy,'denoising_use_gpu'):Cy.denoising_use_gpu=(Cy.device=='GPU')
    if hasattr(Cy,'denoising_quality'):Cy.denoising_quality='HIGH'
    Cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
    Cy.max_bounces=3 if opt.probe else 7
    Cy.diffuse_bounces=1 if opt.probe else 3
    Cy.glossy_bounces=1 if opt.probe else 3
    Cy.transparent_max_bounces=10
    Cy.sample_clamp_indirect=4.8
    Cy.use_adaptive_sampling=not opt.probe
    Cy.adaptive_threshold=.033 if not opt.probe else .065
    Cy.adaptive_min_samples=min(12,opt.samples)
    Cy.samples=opt.samples
    if hasattr(Cy,'use_auto_tile'):Cy.use_auto_tile=False
    print('RUN',Cy.device,W,HH,Cy.samples,'SAMPLES',flush=True)
    root=(P/opt.directory).resolve();root.mkdir(exist_ok=True,parents=True)
    prev_extra=[]
    todo=opt.ids or list(spec)
    for i,key in enumerate(todo):
        if (root/'PAUSE').exists():break
        c=spec[key]
        target=root/(key+'.png')
        if not opt.force and target.exists():
            with target.open('rb')as f:
                f.seek(16);saved=int.from_bytes(f.read(4),'big');f.seek(-8,2);done=f.read(4)==b'IEND'
                if saved==W and done:continue
        t=time.perf_counter()
        scene.frame_set(c['frame'])
        scene.camera=view
        view.location=c['loc'];scene.view_settings.exposure=c['ev']
        for o in prev_extra:bpy.data.objects.remove(o,do_unlink=True)
        prev_extra=[]
        for l in c.get('extra',[]):
            dat=bpy.data.lights.new('照明','AREA')
            dat.color=l.get('color',[1.0,.897,.712])
            dat.energy=l['power'];dat.shape='DISK';dat.size=l['size']
            ob=bpy.data.objects.new('补光',dat)
            ob.location=l['co']
            ob.rotation_euler=(Vector(l['aim'])-Vector(l['co'])).to_track_quat('-Z','Y').to_euler()
            scene.collection.objects.link(ob)
            prev_extra.append(ob)
        bpy.context.view_layer.update()
        tmp=root/('_frame_%d.png'%os.getpid())
        Rd.filepath=str(tmp)
        print('BEGIN',i+1,len(todo),key,c['frame'],flush=True)
        if 'FINISHED'not in bpy.ops.render.render(write_still=True):raise RuntimeError(key)
        tmp.replace(target)
        print('DONE',i+1,len(todo),key,'SECONDS',round(time.perf_counter()-t,1),'ELAPSED',round(time.perf_counter()-tstart,1),flush=True)
run()

