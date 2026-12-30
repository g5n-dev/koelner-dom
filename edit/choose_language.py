"""Switch title tracks without regenerating or overwriting the VSE project.

    blender -b --disable-autoexec downloads/Koelner_Dom_Edit.blend \
      --python-exit-code 1 -P edit/choose_language.py -- de --out Deutsch.blend

Relative output names are placed beside the source project to preserve media paths.
Keeps custom edits. To silence the soundtrack in the new copy, add --mute.
"""
import argparse
from pathlib import Path
import sys
import bpy

tracks={'original':3,'zh':4,'en':5,'de':6,'clean':0}
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('language',choices=tracks)
cli.add_argument('--out',type=Path,required=True,help='New file name next to the loaded .blend')
cli.add_argument('--reel',choices=['H','A'],help='Only change History or Assembly (default both)')
cli.add_argument('--mute',action='store_true',help='Also mute the score in the chosen scenes')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
if not bpy.app.background or not bpy.data.filepath:raise RuntimeError('Open the Edit project with Blender in background mode')
original=Path(bpy.data.filepath).resolve()
target=(original.parent/a.out).resolve()
if target.parent!=original.parent or target.suffix.lower()!='.blend':
    raise ValueError('Choose a .blend name alongside the existing edit')
if target.exists() or target.is_symlink():raise FileExistsError(target)
changed=[]
for sc in bpy.data.scenes:
    reel=sc.get('film_id')
    if reel not in ('H','A') or a.reel and reel!=a.reel:continue
    seq=sc.sequence_editor
    if not seq:raise ValueError(sc.name+' has no Video Sequencer')
    for i,kind in [(3,'IMAGE'),(4,'TEXT'),(5,'TEXT'),(6,'TEXT')]:
        kinds={v.type for v in seq.strips if v.channel==i}
        if kinds!={kind}:raise ValueError(sc.name+' no longer uses the original track layout')
        seq.channels[i].mute=(tracks[a.language]!=i)
    if a.mute:seq.channels[1].mute=True
    changed.append(sc.name)
if not changed:raise ValueError('No matching film. Use Koelner_Dom_Edit.blend')
bpy.context.preferences.filepaths.save_version=0
op=bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,copy=True,relative_remap=False)
if 'FINISHED' not in op or not target.is_file():raise RuntimeError('Save failed')
print(target.name,a.language,changed)

