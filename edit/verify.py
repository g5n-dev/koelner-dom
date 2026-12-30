"""Read a VSE project in Blender, test cuts, paths, sound and optional reference frames.

blender -b --disable-autoexec downloads/Koelner_Dom_Edit.blend --python-exit-code 1 \
    -P edit/verify.py -- --out build/edit-audit.json --proofs build/check
"""
from pathlib import Path
import sys,json,argparse
import bpy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'film'))
from frame import Reels,MAX,key,sample
from subtitles import translated,linebreak

assert bpy.app.background and __debug__
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--proofs',type=Path)
cli.add_argument('--all-shots',action='store_true')
cli.add_argument('--force',action='store_true')
a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
if a.out.exists()and not a.force:raise FileExistsError(a.out)
if a.out.suffix.lower()!='.json':raise ValueError(a.out)
source=Path(bpy.data.filepath).resolve()
F=Reels()
T=translated()
def check_path(raw):
    if not raw.startswith('//') or '..' in raw.split('/'):raise ValueError('Non-local strip')
    target=Path(bpy.path.abspath(raw))
    if not target.is_file():raise FileNotFoundError(raw)
    return raw
def frame(sc,number,label):
    f=a.proofs/(label+f'_{number:04d}.png')
    if f.exists() and not a.force:raise FileExistsError(f)
    sc.render.image_settings.media_type='IMAGE'
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.compression=10
    sc.render.filepath=str(f.resolve())
    sc.frame_set(number)
    bpy.ops.render.render(write_still=True,scene=sc.name)
    if not f.is_file():raise ValueError(f)
def check(sc):
    r=sc['film_id']
    bpy.context.window.scene=sc
    assert sc.frame_start==1 and sc.frame_end==MAX[r] and sc.render.fps==24
    assert sc.render.fps_base==1 and sc.render.use_sequencer
    assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(2560,1440,100)
    seq=sc.sequence_editor
    assert seq and sc.render.image_settings.file_format=='FFMPEG'
    tracks={n:sorted((s for s in seq.strips if s.channel==n),key=lambda s:s.left_handle)for n in range(1,8)}
    total=len(F.shots[r])
    assert len(seq.strips)==total*5+3
    assert all(len(tracks[j])==total for j in range(2,7))
    modes=[j for j in range(3,7)if not seq.channels[j].mute]
    assert len(modes)<=1
    assert len(tracks[1])==1
    sound=tracks[1][0]
    assert sound.sound.channels=='STEREO'
    assert sound.left_handle==1 and sound.right_handle==MAX[r]+1 and not seq.channels[1].mute
    score=check_path(sound.sound.filepath)
    marks=[(m.frame,m.name[:3])for m in sc.timeline_markers]
    assert len(marks)==total
    assert sorted(marks)==[(q['start']+1,key(r,q['n']))for q in F.shots[r]]
    files=set()
    for j,q in enumerate(F.shots[r]):
        k=key(r,j+1)
        strips=[tracks[n][j]for n in range(2,7)]
        x,i,z,e,d=strips
        for item in strips:
            assert item.name.startswith(k) and item.left_handle==q['start']+1
            assert item.right_handle==q['end']+1 and not item.mute
        assert x.type=='MOVIE'and x.content_start==1 and x.content_duration==MAX[r]
        assert x.left_handle_offset==q['start'] and x.right_handle_offset==MAX[r]-q['end']
        files.add(check_path(x.filepath))
        check_path(i.directory+i.elements[0].filename)
        assert i.type=='IMAGE'and i.elements[0].filename==k+'.png'
        assert i.alpha_mode=='STRAIGHT'and i.blend_type=='ALPHA_OVER'
        assert all(x.type=='TEXT'and x.font and x.font.packed_file for x in [z,e,d])
        assert z.text.endswith(F.captions[k]['字幕正文'])
        for txt,language in ((e,'en'),(d,'de')):
            assert txt.text.endswith(linebreak(T[k][language][-1],language))
    assert len(files)==1
    assert len(tracks[7])==2
    for n,pos,alpha in [(0,1,1.),(0,14,0.),(1,MAX[r]-20,0.),(1,MAX[r],1.)]:
        sc.frame_set(pos)
        assert abs(tracks[7][n].blend_alpha-alpha)<1e-4,(r,pos,tracks[7][n].blend_alpha)
    res={'strips':len(seq.strips),'frames':MAX[r],'markers':total,'movie_ranges':total,
        'text_strips':total*3,'title_images':total,'text_tracks':['zh','en','de'],
        'score_from':score,'picture':next(iter(files)),'caption_channel':modes[0]if modes else None}
    if a.proofs:
        a.proofs.mkdir(parents=True,exist_ok=True)
        stills=[sample(r,q)for q in F.shots[r]]
        sample_index=15 if r=='H'else 8
        for ch in (3,4,5,6,0):
            for i in range(3,7):seq.channels[i].mute=i!=ch
            for pos in (stills if a.all_shots and ch!=0 else ([stills[0],stills[sample_index],stills[-1]]if ch==3 else[stills[sample_index]])):
                frame(sc,pos,r+str(ch))
    return res
notes={}
for lang in ('zh','en','de'):
    k='README.'+lang+'.txt'
    note=bpy.data.texts[k]
    assert not note.filepath and not note.use_module
    assert note.as_string().strip()==(P/k).read_text(encoding='utf8').strip(),k
    notes[lang]=k
res={'file':source.name,'notes':notes,'reels':{sc['film_id']:check(sc)for sc in bpy.data.scenes},
     'packed_fonts':sum(1 for f in bpy.data.fonts if f.packed_file)}
print('VERIFY VSE',res)
a.out.parent.mkdir(exist_ok=True,parents=True)
a.out.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
