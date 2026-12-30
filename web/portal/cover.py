"""Render the two lighting states of the frontispiece. Run inside Blender."""
from pathlib import Path
import argparse,sys,bpy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'film'))
import render as rod
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',required=True,type=Path)
cli.add_argument('--width',default=3840,type=int)
cli.add_argument('--samples',default=96,type=int)
cli.add_argument('--cpu',action='store_true')
cli.add_argument('--force',action='store_true')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
if a.width%16:cli.error('Choose a multiple of 16')
a.out.mkdir(exist_ok=True,parents=True)
scs={s.name[:2]:s for s in bpy.data.scenes}
F=rod.Reels()
v=[-103,-115,12,33,1,43,17.74,.088,-.194]
gpu=rod.devices(a.cpu)
for i,k in [(54,'night'),(1,'day')]:
    name=(a.out/(k+'.png')).resolve()
    if name.exists()and not a.force:raise FileExistsError(name)
    q=F.shots['H'][i-1]
    sc=scs[q['sc']]
    bpy.context.window.scene=sc
    setup=rod.setup(sc,a.width,a.width*9//16,gpu)
    cam=rod.configure(sc,setup,q,a.samples)
    sc.cycles.adaptive_threshold=.016
    if i==54:sc.view_settings.exposure-=.19
    rod.move(sc,cam,v,1)
    rod.draw(sc,name)
    print('Cover',name.name,flush=True)
