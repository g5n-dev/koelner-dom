"""Render master edition markers in scenes 14 to 16 from the Blender CLI."""
import sys,bpy,time,argparse
from pathlib import Path
A=argparse.ArgumentParser()
A.add_argument('frames',nargs='*',default=['14:*','15:*','16:*']);A.add_argument('--size',type=int,default=1980)
A.add_argument('--samples',type=int,default=32);A.add_argument('--folder',required=True,type=Path);A.add_argument('--overwrite',action='store_true')
A.add_argument('--gpu',action='store_true');A.add_argument('--fast',action='store_true')
args=A.parse_args(sys.argv[sys.argv.index('--')+1:])
P=Path(__file__).resolve().parent
root=args.folder.resolve();root.mkdir(exist_ok=True,parents=True)
C={int(s.name[:2]):s for s in bpy.data.scenes}
if args.gpu:
    pref=bpy.context.preferences.addons['cycles'].preferences
    for backend in ('METAL','OPTIX','CUDA','HIP','ONEAPI'):
        try:
            pref.compute_device_type=backend
            pref.refresh_devices()
        except (RuntimeError,TypeError):
            continue
        if any(d.type==backend for d in pref.devices):
            for dev in pref.devices:dev.use=dev.type==backend
            break
    else:raise ValueError('No supported GPU. Omit --gpu to use the CPU.')

for a in args.frames:
    j,L=a.split(':',1);sc=C[int(j)]
    bpy.context.window.scene=sc
    if L=='*':fs=sorted([m.frame for m in sc.timeline_markers])
    elif '+' in L:fs=list(range(*map(int,L.split('+'))))
    else:fs=list(map(int,L.split(',')))
    R=sc.render;cy=sc.cycles
    cy.samples=args.samples;cy.adaptive_min_samples=min(args.samples,8)
    cy.device='GPU' if args.gpu else 'CPU'
    if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu=args.gpu
    cy.use_denoising=True;cy.max_bounces=4 if int(j)!=16 else 6;cy.diffuse_bounces=2 if int(j)!=16 else 4
    cy.glossy_bounces=2
    asp={14:1596/2400,15:1.2,16:1760/2480}.get(int(j),R.resolution_x/R.resolution_y)
    R.resolution_x=2*round(args.size*asp*.5);R.resolution_y=args.size
    R.resolution_percentage=100;R.use_persistent_data=True;R.image_settings.file_format='PNG';R.image_settings.color_mode='RGB';R.image_settings.compression=13
    if args.fast:sc.render.engine='BLENDER_WORKBENCH';sh=sc.display.shading;sh.color_type='MATERIAL';sh.light='STUDIO'
    for f in fs:
        dest=root/f'{j}_{f:04}.png'
        if dest.exists() and not args.overwrite:continue
        sc.frame_set(f)
        expected=max((m for m in sc.timeline_markers if m.frame<=f),key=lambda q:q.frame)
        assert expected.camera==sc.camera,(sc.name,f,sc.camera.name,expected.camera.name)
        R.filepath=str(dest)
        start=time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER',j,f,sc.camera.name,round(time.time()-start,2),'s',flush=True)

