"""Render an edit-matched Workbench camera study from the native Blender timeline.

Usage:
    blender -b Koelner_Dom.blend -P study.py -- --out studies --ids H20 A18
    blender -b Koelner_Dom_Master.blend -P study.py -- --out studies --ids H16
Omit --ids to process every study assigned to the supplied edition. This script
does not change the saved file. The clean Cycles frames are rendered separately.
"""
from pathlib import Path
import bpy, json, time, sys, argparse, math
from mathutils import Vector
P = Path(__file__).resolve().parent
assert bpy.app.background
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out', type=Path, required=True)
cli.add_argument('--ids', nargs='*', default=[])
cli.add_argument('--force', action='store_true')
cli.add_argument('--width', type=int, default=1600)
cli.add_argument('--allow-other-edition', action='store_true')
opt = cli.parse_args(sys.argv[sys.argv.index('--')+1:])
out = opt.out.resolve()
out.mkdir(parents=True, exist_ok=True)
SC = {int(sc.name[:2]):sc for sc in bpy.data.scenes}
edition = 'master' if 16 in SC else 'standard'
if opt.width%16 or opt.width<160: cli.error('Use 16:9 frame sizes with an integer height.')
shots = json.loads((P/'shots.json').read_text(encoding='utf-8'))
def initialise(sc):
    bpy.context.window.scene=sc
    sc.render.engine='BLENDER_WORKBENCH'
    r=sc.render
    r.resolution_x=opt.width
    r.resolution_y=opt.width*9//16
    r.resolution_percentage=100
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=20
    r.film_transparent=False
    r.use_sequencer=False
    sh=sc.display.shading
    sh.light='STUDIO'
    sh.studio_light='outdoor.sl'
    sh.color_type='SINGLE'
    sh.single_color=(.678,.673,.608)
    sh.show_object_outline=False
    sh.show_shadows=True
    sh.shadow_intensity=.335
    sh.show_specular_highlight=True
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.34
    sh.curvature_valley_factor=1.47
    sh.cavity_ridge_factor=1.21
    sh.cavity_valley_factor=1.30
    sh.show_backface_culling=False
    sh.background_type='WORLD'
    sc.world=sc.world.copy()
    sc.world.color=(.227,.299,.350)
    sc.display.render_aa='16'
    sc.display.matcap_ssao_samples=24
    sc.display.matcap_ssao_distance=.392
    sc.display.matcap_ssao_attenuation=1.1
    sc.display.light_direction=(.53,.182,.835)
    # Cycles exposure is animated. Use a constant setting for every clay view.
    sc.animation_data_clear()
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.view_settings.exposure=-.18
    sc.view_settings.gamma=1
def present(sc):
    for v in sc.objects:
        if v.type=='MESH' and not v.hide_render:
            yield v
def render(sc, n, shot, frame, fid):
    dst=out/(fid+'.png')
    meta=out/(fid+'.json')
    if dst.exists() and meta.exists() and not opt.force: return
    ts=time.monotonic()
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    cam=sc.camera
    assert cam.get('镜号')==shot['n'],(frame,fid,cam.name)
    # Retain diffuse colours for the raised ink strokes in the parchment studies.
    sc.display.shading.color_type='MATERIAL' if shot['sc']=='06' or fid in ('A02','A03') else 'SINGLE'
    survey=fid in ('A02','A03')
    sc.display.shading.show_shadows=shot['sc']!='06' and not survey
    sc.display.shading.light='FLAT' if survey else 'STUDIO'
    sc.display.shading.show_cavity=not survey
    if survey:
        # Separate the layout scales and the first plinth from the extensive pavement.
        for m in bpy.data.materials:
            for term,rgb in [('广场 · 大板',(.722,.706,.644)),('广场 · studio',(.195,.241,.274)),('rulethin',(.107,.103,.094)),('rulegold',(1.,.538,.15)),('ruleblue',(.012,.036,.058)),('内堂石灰岩地坪',(.364,.18,.085))]:
                if term in m.name:m.diffuse_color=(*rgb,1.)
    meshes=list(present(sc))
    scene=bpy.context.evaluated_depsgraph_get()
    proj=cam.calc_matrix_camera(scene,x=sc.render.resolution_x,y=sc.render.resolution_y)
    manifest={
        'id':fid,'edition':edition,'camera':cam.name,'key':shot['key'],
        'scene':n,'frame':frame,'width':sc.render.resolution_x,'height':sc.render.resolution_y,
        'location_m':list(cam.location),'lens_mm':cam.data.lens,
        'sensor_width_mm':cam.data.sensor_width,
        'shift_xy':[cam.data.shift_x,cam.data.shift_y],
        'camera_to_world':[list(row) for row in cam.matrix_world],
        'projection':[list(row) for row in proj],
        'enabled_mesh_objects':len(meshes),
        'enabled_mesh_faces':sum(len(o.data.polygons) for o in meshes)
    }
    if survey:
        # The ink and paving are millimetres apart and about 200 m away. Tighten
        # the depth range only for this Workbench preview, after recording the
        # source transform. The field of view and all pixel positions are unchanged.
        cam.data.clip_start=32.
        manifest['workbench_near_m']=cam.data.clip_start
        bpy.context.view_layer.update()
    sc.render.filepath=str(out/(fid+'.part.png'))
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):raise RuntimeError(fid)
    tmp=Path(sc.render.filepath)
    with tmp.open('rb')as f:
        f.seek(-8,2)
        assert f.read(4)==b'IEND'
    tmp.replace(dst)
    meta.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('WORKBENCH',fid,edition,frame,manifest['enabled_mesh_objects'],round(time.monotonic()-ts,2),'s',flush=True)
made=[]
for i,film in enumerate(shots):
    n=i+8
    sc=SC[n]
    ready=False
    for q in film:
        j=q['n']
        fid='HA'[i]+str(j).zfill(2)
        if opt.ids and fid not in opt.ids: continue
        expected='master' if i==0 and (14<=j<=16 or 33<=j<=46) else 'standard'
        if expected!=edition and not opt.allow_other_edition: continue
        if not ready:
            initialise(sc)
            ready=True
        # For assembly, freeze after this group is in place. Else use the centre.
        t=.84 if i==1 and 3<=j<=27 else .5
        frame=183 if fid=='A02' else q['start']+1+round(t*(q['end']-q['start']-1))
        render(sc,n,q,frame,fid)
        made.append(fid)
if set(opt.ids)-set(made):
    raise ValueError('Confirm the study IDs and edition: '+', '.join(sorted(set(opt.ids)-set(made))))
print('DONE',edition,len(made))

