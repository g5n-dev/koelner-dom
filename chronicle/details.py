"""Inset studies for the chronicle. Camera locations in project metres."""
from pathlib import Path
import math,os,sys,argparse
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P),str(P.parent/'film')]
from catalog import rows
from render import devices

VIEWS=[
 (313,(78.6,-31.7,5.83),(71.54,-23.4,.54),36.,False),
 (873,(117.5,44.8,27.05),(91.54,-.5,10.6),33.3,False),
 (1050,(105.22,-43.2,29.6),(74.89,-11.4,10.87),51.,False),
 (1525,(41.5,1.25,2.44),(57.2,-.85,13.47),23.,True),
]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--width',type=int,default=1440)
p.add_argument('--samples',type=int,default=72)
p.add_argument('--cpu',action='store_true')
p.add_argument('--years',type=int,nargs='+')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and bpy.data.filepath
a.out.mkdir(exist_ok=True,parents=True)
sc=next(o for o in bpy.data.scenes if o.name.startswith('01'))
bpy.context.window.scene=sc
def focus(name,data,pos,at):
    ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob)
    ob.location=pos;ob.rotation_euler=(Vector(at)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
for o in sc.objects:
    if o.type=='LIGHT':o.animation_data_clear();o.hide_render=True
r=sc.render;c=sc.cycles
r.engine='CYCLES';r.resolution_x=a.width;r.resolution_y=round(a.width*.56);r.resolution_percentage=100
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8'
r.use_persistent_data=True;r.film_transparent=False
sc.world=bpy.data.worlds.new('Chronicle');sc.world.color=(.364,.46,.59)
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.29
c.device='GPU'if devices(a.cpu)else'CPU'
c.use_denoising=True;c.samples=a.samples;c.adaptive_threshold=.02;c.adaptive_min_samples=min(a.samples,12)
c.diffuse_bounces=3;c.max_bounces=7;c.transmission_bounces=5;c.use_adaptive_sampling=True
for name,eye,at,energy,size,rgb in [
 ('Sun',(-114,-69,94),(0,0,0),5.41,0,(1.,.827,.652)),
 ('Fill',(148,67,82),(71,0,0),181704.,113.,(.79,.87,1.)),
 ('East',(63,3,9),(58,0,14),5141.,9.,(.97,.803,.63)),
 ('West',(46,-7,7),(51,0,13),3022.,11.,(.817,.92,1.)),
 ('South',(51,-16,5),(49,0,7),3615.,7.,(1.,.77,.457))]:
    light=bpy.data.lights.new(name,'AREA'if size else'SUN')
    if size:light.shape='DISK';light.size=size
    else:light.angle=.04
    light.energy=energy;light.color=rgb
    focus(name,light,eye,at)
cam=focus('Detail',bpy.data.cameras.new('Chronicle'),(0,-1,0),(1,0,0))
sc.camera=cam;cam.data.clip_end=1500.;cam.data.sensor_width=36.
when={r['y']:r['f']for r in rows()}
for year,eye,at,focal,inside in VIEWS:
    if a.years and year not in a.years:continue
    sc.frame_set(when[year])
    cam.location=eye;cam.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=focal
    sc.view_settings.exposure=.06 if not inside else .57
    for o in sc.objects:
        if o.type=='LIGHT' and o.data.name.split('.')[0]in ['East','West','South']:o.hide_render=not inside
    r.filepath=str((a.out/f'close{year}.png').resolve())
    bpy.ops.render.render(scene=sc.name,write_still=True)

