"""Create a movable Blender Video Sequencer project from clean pictures and finished films.

Run in a fresh background session with the factory Video Editing template.
    blender -b --factory-startup --app-template Video_Editing --disable-autoexec \
      --python-exit-code 1 -P edit/create.py -- --out downloads/Koelner_Dom_Edit.blend

Only the sound of each matching finished film is referenced. There are no separate audio assets.
The image strips are the publication typography. Three editable text tracks are muted by default.
"""
from pathlib import Path
import argparse,os,sys,shutil,tempfile
import bpy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'film'))
from frame import Reels,MAX,FPS,key,sample
from subtitles import translated,linebreak
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--reels',default='HA',choices=['H','A','HA'])
cli.add_argument('--language',default='original',choices=['original','clean','zh','en','de'])
args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
assert __debug__
if not bpy.app.background or bpy.data.filepath or len(bpy.data.scenes)!=1:
    raise RuntimeError('Use a new --factory-startup --app-template Video_Editing background session')
if not any(a.type=='SEQUENCE_EDITOR'for a in bpy.context.screen.areas):
    raise RuntimeError('Missing --app-template Video_Editing')
out=args.out.resolve()
if out.exists()or out.suffix.lower()!='.blend':raise FileExistsError(out)
base=out.parent
folder='剪辑素材'
root=base/folder
F=Reels()
T=translated()
ZH={'A':'分步装配','H':'营建史'}
EN={'A':'Assembly','H':'History'}
preference=bpy.context.preferences
preference.filepaths.save_version=0
preference.edit.keyframe_new_interpolation_type='LINEAR'
tracks={'original':3,'zh':4,'en':5,'de':6,'clean':0}
names=['原片配乐 · Score','无字画面 · Picture','成片题签 · Titles','中文 · Text','English · Text','Deutsch · Text','淡入淡出 · Fade']
def picture(r):return folder+'/'+EN[r]+'.mp4'
def title(k):return folder+'/Titles/'+k+'.png'
def audio(r):return '科隆大教堂_'+ZH[r]+'.mp4'
def exists(path):
    if not (base/path).is_file():raise FileNotFoundError(path)
for r in args.reels:
    exists(picture(r));exists(audio(r))
    for q in F.shots[r]:exists(title(key(r,q['n'])))
def clear_locations():
    for screen in bpy.data.screens:
        for a in screen.areas:
            for space in a.spaces:
                if space.type!='FILE_BROWSER' or not space.params:continue
                prm=space.params
                prm.directory=b'/'*1023
                prm.directory=b'//'
                if hasattr(prm,'filename'):
                    try:
                        prm.filename='_'*240;prm.filename=''
                    except (AttributeError,TypeError):pass
def setting(sc,r):
    sc.name='0'+str(1 if r=='H'else 2)+'   '+ZH[r]+'  ·  '+EN[r]
    sc['reel']=r
    sc['片长']=str(MAX[r]//FPS)+' s  ·  24 fps'
    sc['字幕切换']='3 成片题签，4 中文，5 English，6 Deutsch。只开启一条字幕轨。'
    sc['素材定位']='工程旁保留「剪辑素材」与对应的科隆大教堂 MP4 成片。第 1 轨直接引用成片声音。'
    sc['film_id']=r
    sc.frame_start=1;sc.frame_end=MAX[r]
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sc.view_settings.exposure=0
    sc.view_settings.gamma=1
    sc.sequencer_colorspace_settings.name='sRGB'
    sc.sync_mode='AUDIO_SYNC'
    sc.render.use_sequencer=True
    sc.render.use_compositing=False
    sc.render.resolution_x=2560
    sc.render.resolution_y=1440
    sc.render.resolution_percentage=100
    sc.render.use_file_extension=True
    sc.render.fps=FPS;sc.render.fps_base=1
    sc.render.image_settings.media_type='VIDEO'
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.filepath='//Exports/'+EN[r]+'_'
    v=sc.render.ffmpeg
    v.format='MPEG4';v.codec='H264';v.constant_rate_factor='PERC_LOSSLESS';v.gopsize=24
    v.audio_codec='AAC';v.audio_bitrate=256;v.audio_channels='STEREO';v.audio_mixrate=48000
    return sc.sequence_editor_create()
def fade(s,pts):
    for f,amp in pts:
        s.blend_alpha=amp
        s.keyframe_insert(data_path='blend_alpha',frame=f)
def add_fade(seq,label,f,d,fade_in):
    a=seq.strips.new_effect(name=label,type='COLOR',channel=7,frame_start=f,length=d+1)
    a.color=(0,0,0);a.blend_type='ALPHA_OVER'
    a.color_tag='COLOR_09'
    fade(a,[(f,1. if fade_in else 0.),(f+d,0. if fade_in else 1.)])
def font():
    filename='KDsans520.ttf'
    inp=P.parent/'film'/'artwork'/'fonts'/filename
    f=bpy.data.fonts.load(str(inp))
    f.name='KD Sans · 简体中文 / EN / DE'
    f.pack()
    f.filepath='//'+folder+'/Fonts/'+filename
    if not f.packed_file:raise ValueError('Font did not pack')
    return f
def labels(k):
    c=F.captions[k]
    a,b,t=c['时间或工序题签'],c['成片标题'],c['字幕正文']
    yield 4,'ZH',a+'　 '+b+'\n'+t
    for channel,lang in [(5,'en'),(6,'de')]:
        a,b,t=T[k][lang]
        head=a+'   ·   '+b
        if len(head)>54:head=a+'\n'+b
        yield channel,lang.upper(),head+'\n'+linebreak(t,lang)
def text_strip(seq,name,k,ch,lang,txt,start,d,ft):
    s=seq.strips.new_effect(name=k+'  '+lang+'  '+name,type='TEXT',channel=ch,frame_start=start,length=d)
    s.text=txt
    s.font=ft
    s.font_size=51 if ch==4 else 47
    s.location=(.5,.057)
    s.anchor_x='CENTER';s.anchor_y='BOTTOM';s.alignment_x='CENTER'
    s.color=(1,.956,.854,1)
    s.use_shadow=True
    s.shadow_color=(0,0,0,.8)
    s.use_box=True
    s.box_margin=.011
    s.box_color=(.014,.035,.057,.83)
    s.blend_type='ALPHA_OVER'
    s.color_tag=['COLOR_04','COLOR_05','COLOR_06'][ch-4]
    if s.text!=txt:raise ValueError('Text truncated '+k)
    return s
def cut(sc,seq,r,q,ft):
    n=q['n']
    k=key(r,n)
    c=F.captions[k]
    label=c['成片标题']
    start=q['start']+1;end=q['end']+1;duration=end-start
    sc.timeline_markers.new(k+'  '+label,frame=start)
    pic=seq.strips.new_movie(k+'  '+label,'//'+picture(r),2,1)
    if pic.content_duration!=MAX[r]:raise ValueError('Wrong clean reel length '+k)
    pic.left_handle=start
    pic.right_handle=end
    pic.channel=2
    pic.blend_type='REPLACE';pic.color_tag='COLOR_05'if n%2 else'COLOR_06'
    assert pic.content_start==1 and pic.duration==duration and pic.left_handle_offset==start-1
    assert pic.elements[0].orig_width==2560 and pic.elements[0].orig_height==1440
    titlepic=seq.strips.new_image(k+'  题签  '+label,'//'+title(k),3,start)
    titlepic.duration=duration
    titlepic.blend_type='ALPHA_OVER';titlepic.alpha_mode='STRAIGHT';titlepic.color_tag='COLOR_03'
    assert titlepic.elements[0].orig_width==2560 and titlepic.elements[0].orig_height==1440
    words=[text_strip(seq,label,k,ch,lang,t,start,duration,ft)for ch,lang,t in labels(k)]
    for s in (pic,titlepic,*words):
        assert s.left_handle==start and s.right_handle==end,(s.name,s.left_handle,s.right_handle)
    for channel in (titlepic,*words):
        if n==1:
            fade(channel,[(start+7,0.),(start+26,1.),(start+(139 if r=='H'else 80),1.),(end-1,0.)])
        if n==len(F.shots[r]):fade(channel,[(start,0.),(start+16,1.)])
        if k=='H54':fade(channel,[(end-15,1.),(end-1,0.)])
    return pic
def populate(sc,r,ft):
    seq=setting(sc,r)
    bpy.context.window.scene=sc
    score=seq.strips.new_sound('配乐  ·  '+EN[r],'//'+audio(r),1,1)
    if abs(score.content_duration-MAX[r])>1:raise ValueError('Wrong film duration')
    score.right_handle=MAX[r]+1
    score.color_tag='COLOR_04'
    score.volume=1.0
    primary=None
    for q in F.shots[r]:
        item=cut(sc,seq,r,q,ft)
        if primary is None:primary=item
    add_fade(seq,'片头',1,13,True)
    add_fade(seq,'片尾',MAX[r]-20,20,False)
    for j,name in enumerate(names,1):
        ch=seq.channels[j];ch.name=name
        ch.mute=3<=j<=6 and j!=tracks[args.language]
    for s in seq.strips:s.select=False
    seq.active_strip=primary;primary.select=True
    for j in (2,3,4,5,6):
        r0=sorted((s.left_handle,s.right_handle)for s in seq.strips if s.channel==j)
        assert len(r0)==len(F.shots[r]) and r0[0][0]==1 and r0[-1][-1]==MAX[r]+1
        assert all(a[1]==b[0]for a,b in zip(r0,r0[1:]))
    current=sample(r,F.shots[r][0])
    sc.frame_set(current)
    print('VSE',r,len(seq.strips),'strips',current,'initial',flush=True)
def view():
    for area in bpy.context.screen.areas:
        if area.type!='SEQUENCE_EDITOR':continue
        s=area.spaces.active
        s.use_proxies=False
        s.show_region_ui=False
        if s.view_type=='SEQUENCER':
            s.show_markers=True
            s.show_seconds=False
            s.show_overlays=True
            s.timeline_overlay.show_strip_name=True
            s.timeline_overlay.show_strip_source=False
            s.timeline_overlay.show_strip_duration=False
            s.timeline_overlay.show_strip_tag_color=True
            window=next(q for q in area.regions if q.type=='WINDOW')
            with bpy.context.temp_override(area=area,region=window):
                if bpy.ops.sequencer.view_all.poll():bpy.ops.sequencer.view_all()
        elif s.view_type=='PREVIEW':
            win=next(q for q in area.regions if q.type=='PREVIEW')
            with bpy.context.temp_override(area=area,region=win):
                if bpy.ops.sequencer.view_all_preview.poll():bpy.ops.sequencer.view_all_preview()
def notes():
    for record in ['README.zh.txt','README.en.txt','README.de.txt']:
        body=bpy.data.texts.new(record)
        body.write((P/record).read_text(encoding='utf8'))
        body.use_module=False
def main():
    clear_locations()
    # Establish the base path first so every strip receives a relative path at creation.
    with tempfile.TemporaryDirectory(dir=base)as tmp:
        scratch=Path(tmp)/'base.blend'
        anchor=base/('.vse-'+str(os.getpid())+'.blend')
        if anchor.exists():raise FileExistsError(anchor)
        try:
            bpy.ops.wm.save_as_mainfile(filepath=str(anchor),compress=True,relative_remap=False)
            ft=font()
            notes()
            a=bpy.context.scene
            for i,r in enumerate(args.reels):
                obj=a if i==0 else bpy.data.scenes.new('Other')
                populate(obj,r,ft)
            bpy.context.window.scene=a
            view();clear_locations()
            bpy.ops.wm.save_as_mainfile(filepath=str(scratch),compress=True,relative_remap=False,copy=True)
            scratch.replace(out)
            print('Saved',out.name,out.stat().st_size)
        finally:
            anchor.unlink(missing_ok=True)
main()
