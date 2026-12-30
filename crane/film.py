"""Render the clean 42 second short and its exact camera cuts from the Kran exhibit.
The first frame is Blender frame 1 and PNG 0001. The hold frame at 1009 is not encoded.
"""
from pathlib import Path
import bpy,sys,os,time,struct,argparse,json
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from views import VIEWS,CUES
from motion import N

assert bpy.app.background and bpy.data.filepath
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--first',type=int,default=1)
cli.add_argument('--last',type=int,default=N-1)
cli.add_argument('--stride',type=int,default=1)
cli.add_argument('--width',type=int,default=1920)
cli.add_argument('--samples',type=int,default=24)
cli.add_argument('--workbench',action='store_true')
cli.add_argument('--gpu',action='store_true')
cli.add_argument('--force',action='store_true')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
if not (1<=a.first<=a.last<N and a.width%16==0 and a.stride>0 and a.samples>0):
    raise ValueError('Check size or interval')
if a.gpu:
    sys.path.insert(0,str(P.parent/'film'))
    from render import devices
    usegpu=devices(False)
    if not usegpu:raise ValueError('No Cycles GPU detected')
def out(s):print(s,flush=True)
a.out.mkdir(exist_ok=True,parents=True)
w=a.width;h=a.width*5//8
scenes=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(scenes)==2 and scenes[1].frame_end==N
shots=sorted((m.frame,m.camera.name.split()[0])for m in scenes[1].timeline_markers if m.camera)
assert shots==[(f,'K'+str(k))for f,k in CUES]
cams={x.name.split()[0]:x for x in scenes[0].objects if x.type=='CAMERA'}
def configure(s):
    s.timeline_markers.clear()
    r=s.render
    r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100
    r.fps=24;r.fps_base=1.;r.image_settings.file_format='PNG'
    r.image_settings.compression=12;r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
    r.use_persistent_data=True
    if a.workbench:
        r.engine='BLENDER_WORKBENCH'
        s.view_settings.view_transform='Standard';s.view_settings.look='None'
        s.view_settings.exposure=0.
        sh=s.display.shading
        sh.color_type='MATERIAL';sh.light='STUDIO';sh.studio_light='outdoor.sl'
        sh.show_object_outline=False
        sh.show_shadows=True;sh.shadow_intensity=.352
        sh.show_cavity=True;sh.cavity_type='BOTH'
        sh.cavity_ridge_factor=1.25;sh.cavity_valley_factor=1.27
        sh.curvature_ridge_factor=1.23;sh.curvature_valley_factor=1.46
        sh.background_type='WORLD'
        s.display.render_aa='8';return
    r.engine='CYCLES'
    c=s.cycles
    c.device='GPU'if a.gpu else'CPU'
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.use_adaptive_sampling=True;c.adaptive_min_samples=min(8,a.samples)
    c.adaptive_threshold=.031
    c.samples=a.samples;c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=2
    c.use_animated_seed=False;c.seed=1248
    if hasattr(c,'denoising_use_gpu'):c.denoising_use_gpu=a.gpu
    if hasattr(c,'denoising_quality'):c.denoising_quality='HIGH'
for sc in scenes:configure(sc)
def valid(path):
    if not path.is_file()or path.stat().st_size<200:return False
    with path.open('rb')as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        f.seek(16)
        if struct.unpack('>II',f.read(8))!=(w,h):return False
        f.seek(-8,2)
        return f.read(4)==b'IEND'
first=time.perf_counter()
total=0
tmp=(a.out/('part_'+str(os.getpid())+'.png')).resolve()
for frame in range(a.first,a.last+1,a.stride):
    dest=a.out/f'{frame:04}.png'
    if not a.force and valid(dest):continue
    start=time.perf_counter()
    cam=next(k for x,k in reversed(shots)if x<=frame)
    s=scenes[0 if cam in ('K0','K7')else 1]
    if bpy.context.scene!=s:bpy.context.window.scene=s
    s.frame_set(frame)
    s.camera=cams[cam]
    bpy.context.view_layer.update()
    s.render.filepath=str(tmp)
    if 'FINISHED'not in bpy.ops.render.render(scene=s.name,write_still=True)or not valid(tmp):raise RuntimeError(frame)
    tmp.replace(dest)
    total+=1
    out(f'READY {frame:04} {cam} dt {time.perf_counter()-start:.2f} mean {(time.perf_counter()-first)/total:.2f} s')
out('DONE '+str(total))

