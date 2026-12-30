"""Render labelled frames and cameras from the finished Blender file. No saved changes."""
import argparse,sys,os
from pathlib import Path
import bpy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from motion import N
from views import VIEWS
from script import PLATE_FRAMES
assert bpy.app.background and bpy.data.filepath
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--width',type=int,default=1280)
cli.add_argument('--samples',type=int,default=0,help='Sample count. Zero uses Workbench')
cli.add_argument('--force',action='store_true')
cli.add_argument('--full',action='store_true',help='Keep the cladding and front braces at all cameras')
cli.add_argument('views',nargs='*',help='K0:1 K6:972 etc.')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.mkdir(exist_ok=True,parents=True)
scenes=sorted(bpy.data.scenes,key=lambda s:s.name)
for s in scenes:
    s.timeline_markers.clear()
    r=s.render
    r.resolution_x=a.width
    r.resolution_y=round(a.width*.625)
    r.resolution_percentage=100
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
    if a.samples:
        r.engine='CYCLES';s.cycles.samples=a.samples
        s.cycles.use_denoising=True;s.cycles.device='CPU'
        s.cycles.max_bounces=4
        s.cycles.adaptive_threshold=.025
        r.use_persistent_data=True
    else:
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
        s.display.render_aa='16'
frames=PLATE_FRAMES
assert len(frames)==len(VIEWS)
for pair in a.views or [k+':'+str(f)for (k,*_),f in zip(VIEWS,frames)]:
    k,ix=pair.split(':');f=int(ix)
    if not 1<=f<=N:raise ValueError(ix)
    camera=next(c for c in scenes[0].objects if c.type=='CAMERA' and c.name.split()[0]==k)
    q=scenes[0 if a.full or k in ('K0','K7')else 1]
    bpy.context.window.scene=q
    q.frame_set(f);q.camera=camera
    dest=a.out/(k+'_'+str(f).zfill(4)+'.png')
    if dest.exists()and not a.force:raise FileExistsError(dest)
    q.render.filepath=str(dest.resolve())
    bpy.context.view_layer.update()
    print('FRAME',k,ix,q.name,flush=True)
    bpy.ops.render.render(scene=q.name,write_still=True)
    if not dest.is_file():raise FileNotFoundError(dest)

