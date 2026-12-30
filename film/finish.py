#!/usr/bin/env python3
"""Composite the title PNGs and create chaptered MP4s at the original frame rate.

Build from render.py PNGs or the clean reel in the Edit release. No audio is
needed to preview a shot. For the full film --sound-from can reference a finished
edition with its synchronized soundtrack. Never writes a separate music file.

    python3 film/finish.py A --frames rendered/A --titles build/Titles --cuts build/A --ids A01 A28
    python3 film/finish.py A --clean downloads/剪辑素材/Assembly.mp4 --titles downloads/剪辑素材/Titles \
      --cuts build/A --out build/Assembly.mp4 --sound-from downloads/科隆大教堂_分步装配.mp4
"""
from pathlib import Path
import argparse,json,struct,subprocess,tempfile

from frame import Reels,MAX,FPS,key

def run(args):
    subprocess.run(['ffmpeg','-loglevel','error','-nostdin','-xerror','-y',*map(str,args)],check=True)

def inspect(filename):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(filename)]))

def validate(path,frames,audio=False):
    d=inspect(path)
    streams=d['streams']
    video=[v for v in streams if v['codec_type']=='video']
    sound=[s for s in streams if s['codec_type']=='audio']
    if len(video)!=1 or len(sound)!=int(audio):
        raise ValueError('Unexpected stream count in '+path.name)
    v=video[0]
    if (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']),v['codec_name'])!=(2560,1440,'24/1',frames,'h264'):
        raise ValueError('Expected 2560 x 1440 H.264 at 24 fps, '+str(frames)+' frames, found '+repr(
            [v.get(k)for k in ('width','height','avg_frame_rate','nb_frames','codec_name')]))
    if abs(float(v['duration'])-frames/FPS)>.002:raise ValueError('Video duration mismatch')
    if sound:
        s=sound[0]
        if (s['codec_name'],int(s['sample_rate']),s['channels'])!=('aac',48000,2) or abs(float(s['duration'])-frames/FPS)>.026:
            raise ValueError('Expected synchronized 48 kHz stereo AAC')
    return d['chapters']

def png(p,alpha=False):
    with p.open('rb') as f:
        h=f.read(26)
        f.seek(-8,2)
        if not (h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',h[16:24])==(2560,1440)
                and h[24]==8 and h[25]==(6 if alpha else 2) and f.read(4)==b'IEND'):
            raise ValueError('Missing or invalid image '+p.name)

def graph(k,n,clean):
    start='[1:v]format=rgba'
    end=''
    if k in ['H01','A01']:
        start+=',fade=t=in:s=7:n=19:alpha=1,fade=t=out:s='+('139:n=16'if k=='H01'else'80:n=15')+':alpha=1'
        end='fade=t=in:s=0:n=13,'
    elif k in ['H55','A28']:
        start+=',fade=t=in:s=0:n=16:alpha=1'
        end='fade=t=out:s=75:n=20,'
    elif k=='H54':
        start+=',fade=t=out:s='+str(n-15)+':n=14:alpha=1'
    convert='scale=iw:ih:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p[vid]'
    if clean:
        return start+'[ink];[0:v]setpts=PTS-STARTPTS,fps=24,scale=iw:ih:in_range=tv:in_color_matrix=bt709:out_range=full,format=rgb24[flat];[flat][ink]overlay=format=rgb:shortest=1,'+end+convert
    return start+'[ink];[0:v][ink]overlay=format=rgb:shortest=1,'+end+convert

def cutname(r,item):return key(r,item['n'])+'.mp4'

def encode(q,opt):
    k=key(opt.reel,q['n'])
    path=opt.cuts/cutname(opt.reel,q)
    plate=opt.titles/(k+'.png')
    png(plate,True)
    a=q['start'];n=q['end']-a
    if opt.frames:
        sources=[opt.frames/(f'{j:06}.png')for j in range(a,a+n)]
        for name in sources:png(name)
        inp=['-framerate',FPS,'-start_number',a,'-t',str(n/FPS),'-i',opt.frames/'%06d.png']
    else:
        sources=[opt.clean]
        inp=['-ss',f'{a/FPS:.8f}','-threads',3,'-i',opt.clean]
    if not opt.force and path.is_file() and path.stat().st_mtime_ns>=max(f.stat().st_mtime_ns for f in [*sources,plate,Path(__file__)]):
        validate(path,n)
        print('Already encoded',k,flush=True)
        return
    print('Encoding',k,'frames',a+1,'through',a+n,flush=True)
    with tempfile.TemporaryDirectory(dir=path.parent)as d:
        tmp=Path(d)/'cut.mp4'
        run(['-filter_complex_threads',4,*inp,'-framerate',FPS,'-loop',1,'-i',plate,'-filter_complex',graph(k,n,not opt.frames),
             '-map','[vid]',*(['-r','24','-fps_mode','cfr']if opt.clean else []),'-frames:v',n,'-an','-c:v','libx264','-preset','slow','-crf',15,'-threads:v',opt.threads,
             '-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv',
             '-video_track_timescale',24000,'-x264-params','aq-mode=3:aq-strength=0.84:ref=4:keyint=96:min-keyint=24',tmp])
        validate(tmp,n)
        tmp.replace(path)
    print(k,path.stat().st_size,'bytes',flush=True)

def chapters(r,data):
    groups=[]
    for shot in data.shots[r]:
        cap=data.captions[key(r,shot['n'])]
        j=int(cap['章节'])
        if j>len(groups):
            if j!=len(groups)+1:raise ValueError('Invalid chapter sequence')
            groups.append([shot['start'],shot['end'],cap['章节名称']])
        else:groups[-1][1]=shot['end']
    if len(groups)!=({'H':14,'A':28}[r])or groups[-1][1]!=MAX[r]:raise ValueError('Chapter count')
    return groups

def metadata(r,groups):
    title='313 — 2026' if r=='H'else '从基台到塔尖'
    comment='建筑史复原。部分形态及细节为推演。详见图册。' if r=='H'else '26 步模型装配。建筑史分期另见营建史短片。'
    lines=[';FFMETADATA1','title=科隆大教堂  ·  '+title,'comment=Kölner Dom | '+comment]
    for a,b,t in groups:
        if any(x in t for x in '\r\n;#=\\'):raise ValueError('Escape special metadata characters first')
        lines.extend(['[CHAPTER]','TIMEBASE=1/24000',f'START={a*1000}',f'END={b*1000}','title='+t])
    return '\n'.join(lines)+'\n'

def join(data,opt):
    r=opt.reel
    dest=opt.out.resolve()
    manifest=['ffconcat version 1.0']
    groups=chapters(r,data)
    for q in data.shots[r]:
        k=cutname(r,q)
        f=opt.cuts/k
        n=q['end']-q['start']
        validate(f,n)
        manifest+=['file '+k,f'duration {n/FPS:.8f}']
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent)as d, tempfile.NamedTemporaryFile(
        dir=opt.cuts,prefix='film-',suffix='.txt',delete=False)as index:
        try:
            index.write(('\n'.join(manifest)+'\n').encode('ascii'))
            index.close()
            temp=Path(d)
            chapter_file=temp/'chapters.txt'
            chapter_file.write_text(metadata(r,groups),encoding='utf-8')
            tmp=temp/'mux.mp4'
            audio=['-i',opt.sound_from,'-map','0:v:0','-map','2:a:0','-c:a','copy']if opt.sound_from else['-map','0:v:0','-an']
            run(['-f','concat','-safe','1','-i',index.name,'-i',chapter_file,*audio,
                 '-map_metadata',1,'-map_chapters',1,'-c:v','copy','-t',str(MAX[r]/FPS),
                 '-movflags','+faststart','-video_track_timescale',24000,tmp])
            actual=validate(tmp,MAX[r],bool(opt.sound_from))
            if len(actual)!=len(groups):raise ValueError('Missing chapters')
            for (a,b,title),v in zip(groups,actual):
                if v['tags']['title']!=title or any(abs(t/FPS-float(v[k]))>.001 for t,k in [(a,'start_time'),(b,'end_time')]):
                    raise ValueError('Chapter mismatch '+title)
            tmp.replace(dest)
        finally:
            Path(index.name).unlink(missing_ok=True)
    print(dest.name,MAX[r],'frames,',len(groups),'chapters,',dest.stat().st_size,'bytes')

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('reel',choices=['H','A'])
    src=cli.add_mutually_exclusive_group(required=True)
    src.add_argument('--frames',type=Path,help='RGB PNGs at 2560x1440, named 000000.png onwards')
    src.add_argument('--clean',type=Path,help='History.mp4 or Assembly.mp4 in the Edit media, no sound or titles')
    src.add_argument('--join',action='store_true',help='Only assemble an existing, complete set of encoded cuts')
    cli.add_argument('--cuts',type=Path,required=True,help='Folder for H01.mp4, H02.mp4, etc.')
    cli.add_argument('--ids',nargs='+',help='Encode only selected shot IDs')
    cli.add_argument('--titles',type=Path,help='83 transparent PNGs from the Edit media or artwork/titles.py')
    cli.add_argument('--out',type=Path,help='Assemble complete film after encoding selected cuts')
    cli.add_argument('--sound-from',type=Path,help='Use audio from the matching completed 1440p film when assembling')
    cli.add_argument('--threads',type=int,default=8)
    cli.add_argument('--force',action='store_true',help='Regenerate cuts and replace the output if present')
    a=cli.parse_args()
    if a.threads<1:cli.error('Use a positive thread count')
    if a.join and (not a.out or a.ids):cli.error('Use --join with --out and without --ids')
    if not a.join and not a.titles:cli.error('Encoding requires --titles')
    if a.sound_from and not a.out:cli.error('--sound-from requires --out')
    if a.out and (a.out.suffix.lower()!='.mp4' or a.out.exists() and not a.force):raise FileExistsError('Choose a new .mp4 path')
    if a.clean:validate(a.clean,MAX[a.reel])
    if a.sound_from:validate(a.sound_from,MAX[a.reel],True)
    data=Reels()
    index={key(a.reel,q['n']):q for q in data.shots[a.reel]}
    if a.out and a.out.resolve() in {p.resolve() for p in [a.clean,a.sound_from,*[a.cuts/(i+'.mp4') for i in index]] if p}:
        cli.error('Output would overwrite a source')
    if a.ids and set(a.ids)-set(index):cli.error('Unknown shot ID for this film')
    a.cuts.mkdir(parents=True,exist_ok=True)
    if not a.join:
        for i in dict.fromkeys(a.ids or index):encode(index[i],a)
    if a.out:join(data,a)

if __name__=='__main__':main()

