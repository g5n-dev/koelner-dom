"""Render a film frame, a range, or the registered still for each shot using Cycles.

Supply the appropriate .blend in Blender background mode. By default this renders
only the registered stills assigned to the loaded edition. Use --sequence for every
frame. Frame numbers on the CLI are 1-based, as in the Blender timeline.
Output filenames run from 000000.png, as in the FFmpeg command.

blender -b Koelner_Dom_Master.blend --python-exit-code 1 -P film/render.py -- \
    H --out build/history --ids H16
blender -b Koelner_Dom.blend --python-exit-code 1 -P film/render.py -- \
    A --out build/assembly --sequence --first 97 --last 192
"""
import os,sys,math,shutil,argparse,time,struct
from pathlib import Path
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from frame import MAX,Reels,edition,key,sample,sample_pose,project

def devices(cpu):
    if cpu:return False
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for k in ('METAL','OPTIX','CUDA','HIP','ONEAPI'):
        try:
            prefs.compute_device_type=k
            prefs.refresh_devices()
        except (TypeError,RuntimeError):
            continue
        for dev in prefs.devices:dev.use=dev.type==k
        if any(dev.use for dev in prefs.devices):
            print('Cycles',k,flush=True)
            return True
    print('Using CPU',flush=True)
    return False

def setup(sc,w,h,gpu):
    r=sc.render
    r.engine='CYCLES'
    r.resolution_x=w
    r.resolution_y=h
    r.resolution_percentage=100
    r.fps=24
    r.use_persistent_data=True
    r.film_transparent=False
    r.image_settings.file_format='PNG'
    r.image_settings.compression=12
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    c=sc.cycles
    c.device='GPU' if gpu else 'CPU'
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    if hasattr(c,'denoising_use_gpu'):c.denoising_use_gpu=gpu
    if hasattr(c,'denoising_quality'):c.denoising_quality='HIGH'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=5
    c.diffuse_bounces=2
    c.glossy_bounces=2
    c.use_animated_seed=False
    c.seed=24
    c.use_adaptive_sampling=True
    c.adaptive_threshold=.029
    c.adaptive_min_samples=9
    cam=bpy.data.objects.new('Film camera',bpy.data.cameras.new('Film camera'))
    sc.collection.objects.link(cam)
    cam.data.clip_start=.019
    cam.data.clip_end=3000.
    sc.camera=cam
    sun=next((o for o in sc.objects if o.type=='LIGHT'and o.data.type=='SUN'),None)
    return cam,sun

def configure(sc,settings,q,samples):
    cam,sun=settings
    if sun and q['sc']!='05':
        sun.rotation_euler=Vector(q['sun']).to_track_quat('-Z','Y').to_euler()
        sun.data.energy=q['power']
        sun.data.angle=q['angle']
        sun.data.color=q['col']
    sc.cycles.samples=samples or q['ss']
    sc.cycles.adaptive_min_samples=min(9,sc.cycles.samples)
    sc.view_settings.exposure=q['ev']
    return cam

def move(sc,cam,v,f):
    if sc.frame_current!=f:sc.frame_set(f)
    if sc.camera!=cam:sc.camera=cam
    cam.location=v[:3]
    cam.rotation_euler=(Vector(v[3:6])-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=v[6]
    cam.data.shift_y=v[7]
    cam.data.shift_x=v[8]
    bpy.context.view_layer.update()

def ready(file,w,h):
    if not file.is_file() or file.stat().st_size<100:return False
    with file.open('rb') as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        f.seek(16)
        size=struct.unpack('>II',f.read(8))
        f.seek(-8,2)
        return size==(w,h) and f.read(4)==b'IEND'

def draw(sc,out):
    w,h=sc.render.resolution_x,sc.render.resolution_y
    tmp=out.with_name('_buffer_'+str(os.getpid())+'.png')
    sc.render.filepath=str(tmp)
    bpy.ops.render.render(write_still=True)
    if not ready(tmp,w,h):raise IOError(out)
    tmp.replace(out)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('reel',choices=['H','A'])
    cli.add_argument('--ids',nargs='+',help='Limit to these shots, e.g. H09 H10')
    cli.add_argument('--sequence',action='store_true')
    cli.add_argument('--first',type=int,default=1)
    cli.add_argument('--last',type=int)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--width',type=int,default=2560)
    cli.add_argument('--samples',type=int,default=0)
    cli.add_argument('--cpu',action='store_true')
    cli.add_argument('--overwrite',action='store_true')
    a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background:cli.error('Please run in background mode.')
    r=a.reel
    w=a.width
    if w<160 or w%16:cli.error('Choose a width divisible by 16')
    h=w*9//16
    root=a.out.resolve()
    root.mkdir(exist_ok=True,parents=True)
    if a.last is None:a.last=MAX[r]
    if not 1<=a.first<=a.last<=MAX[r]:cli.error('Frames outside this film')
    scs={s.name[:2]:s for s in bpy.data.scenes}
    ed='master'if '16'in scs else 'standard'
    F=Reels()
    available={key(r,q['n'])for q in F.shots[r] if edition(r,q['n'])==ed}
    invalid=set(a.ids or [])-available
    if invalid:cli.error('Unknown shot or wrong .blend edition: '+', '.join(sorted(invalid)))
    gpu=devices(a.cpu)
    opened={}
    total=0
    for q in F.shots[r]:
        k=key(r,q['n'])
        if k not in available or (a.ids and k not in a.ids):continue
        sc=scs[q['sc']]
        frames=range(q['start']+1,q['end']+1)if a.sequence else [sample(r,q)]
        for f in frames:
            if not a.first<=f<=a.last:continue
            dest=root/(f'{f-1:06d}.png')
            if ready(dest,w,h)and not a.overwrite:continue
            if total%60==0 and shutil.disk_usage(root).free<2*1024**3:
                raise OSError('Fewer than 2 GiB free on output volume')
            start=time.perf_counter()
            if bpy.context.window.scene!=sc:bpy.context.window.scene=sc
            if sc.name not in opened:opened[sc.name]=setup(sc,w,h,gpu)
            cam=configure(sc,opened[sc.name],q,a.samples)
            v,src=sample_pose(q,f)
            move(sc,cam,v,src)
            draw(sc,dest)
            total+=1
            print(k,'film',f,'source',q['sc'],src,dest.name,round(time.perf_counter()-start,2),'s',flush=True)
    print(ed,total,'renders complete')
if __name__=='__main__':main()
