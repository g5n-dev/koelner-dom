"""Composite crane animation, dynamic plate and chapters. Needs FFmpeg with libx264.

Use --score for a local soundtrack that you have permission to synchronize here,
or --sound-from to keep the released movie's track in sync with this same film.
By default an export is silent. --web makes a smaller copy of the given film.
No temporary or standalone track is written.
"""
from pathlib import Path
import argparse,json,subprocess,struct,tempfile
from script import chapters,SHOTS
from motion import RATE,N

def ff(*args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-xerror','-y',*map(str,args)],check=True)
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_chapters',p]))
def scan(root,w,h):
    for frame in range(1,N):
        path=root/f'{frame:04}.png'
        with path.open('rb')as f:
            header=f.read(26);f.seek(-8,2)
            if (header[:8]!=b'\x89PNG\r\n\x1a\n'or struct.unpack('>II',header[16:24])!=(w,h)
                or header[24:26]!=bytes([8,2])or f.read(4)!=b'IEND'):
                raise ValueError('Missing or damaged '+str(path))
def verify(path,sound,web=False,check_titles=True):
    info=probe(path)
    video=[v for v in info['streams']if v['codec_type']=='video']
    audio=[v for v in info['streams']if v['codec_type']=='audio']
    if len(video)!=1 or len(audio)!=int(sound):raise ValueError('Unexpected stream count')
    v=video[0]
    w,h=(1280,720)if web else(2560,1440)
    if (v['codec_name'],v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])!=('h264',w,h,N-1,'24/1'):
        raise ValueError('Unexpected video format')
    if abs(float(v['duration'])-42)>.002:raise ValueError('Video length')
    if sound:
        a=audio[0]
        if (a['codec_name'],a['channels'],int(a['sample_rate']))!=('aac',2,48000)or abs(float(a['duration'])-42)>.024:
            raise ValueError('Expected 42 seconds of 48 kHz AAC stereo')
    if check_titles:
        if len(info['chapters'])!=len(SHOTS):raise ValueError('Chapter count')
        for c,q in zip(info['chapters'],SHOTS):
            if not c['tags']['title'].endswith(q[1])or abs(float(c['start_time'])-(q[0]-1)/RATE)>.002:
                raise ValueError('Chapter mismatch '+str(c))
    print('Verified',path.name,w,h,N-1,path.stat().st_size,'bytes',flush=True)
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    src=cli.add_mutually_exclusive_group(required=True)
    src.add_argument('--frames',type=Path)
    src.add_argument('--web',type=Path)
    cli.add_argument('--titles',type=Path)
    music=cli.add_mutually_exclusive_group()
    music.add_argument('--score',type=Path)
    music.add_argument('--sound-from',type=Path)
    cli.add_argument('--gain',type=float,default=0.,help='dB for a fresh --score')
    cli.add_argument('--threads',type=int,default=6)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--force',action='store_true')
    a=cli.parse_args()
    dest=a.out.resolve()
    if dest.suffix!='.mp4'or dest.exists()and not a.force:raise FileExistsError(dest)
    if any(p and p.resolve()==dest for p in (a.score,a.sound_from,a.web)):raise ValueError('Use a separate destination')
    dest.parent.mkdir(exist_ok=True,parents=True)
    if a.web and (a.titles or a.sound_from or a.score):raise ValueError('The web edition uses the soundtrack and titles in the given film')
    stamps=','.join(f'{(x[0]-1)/RATE:.4f}'for x in SHOTS)
    flags=['-c:v','libx264','-preset','slow','-threads:v',a.threads,'-force_key_frames',stamps,
           '-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',
           '-color_range','tv','-fps_mode:v','passthrough','-video_track_timescale',24000]
    qp=['-crf',15,'-x264-params','aq-mode=3:aq-strength=0.82:ref=4:keyint=96:min-keyint=12:open-gop=0']
    with tempfile.TemporaryDirectory(dir=dest.parent)as folder:
        clip=Path(folder)/'composite.mp4'
        tmp=Path(folder)/'ready.mp4'
        if a.web:
            sound=any(s['codec_type']=='audio'for s in probe(a.web)['streams'])
            verify(a.web,sound)
            ff('-threads',4,'-i',a.web,'-map','0:v','-map','0:a?','-map_chapters',0,'-filter_threads',3,
               '-vf','scale=1280:720:flags=lanczos+accurate_rnd+full_chroma_int',*flags,'-crf',20,
               '-x264-params','keyint=48:ref=4:open-gop=0','-c:a','aac','-b:a','160k','-ar',48000,
               '-t',42,'-movflags','+faststart',tmp)
            verify(tmp,sound,True)
        else:
            if not a.titles:raise ValueError('--titles required with --frames')
            scan(a.frames,1920,1200);scan(a.titles,2560,1440)
            def inp(root):return ['-framerate',RATE,'-threads',3,'-start_number',1,'-i',root/'%04d.png']
            graph=('[0:v][1:v]overlay=x=58:y=106:format=rgb:shortest=1,'
                   'scale=iw:ih:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,'
                   'format=yuv420p[out]')
            ff(*inp(a.titles),*inp(a.frames),'-filter_complex_threads',4,'-filter_complex',graph,
               '-map','[out]','-frames:v',N-1,'-an',*flags,*qp,clip)
            verify(clip,False,check_titles=False)
            chapters_path=Path(folder)/'chapters.txt'
            chapters_path.write_text(chapters(),encoding='utf-8')
            inp_audio=[];out_audio=['-an']
            if a.score:
                inp_audio=['-i',a.score]
                out_audio=['-map','2:a:0','-af',f'volume={a.gain:.4f}dB,afade=t=in:d=0.08,afade=t=out:st=41.10:d=0.90',
                           '-c:a','aac','-b:a','256k','-ar',48000,'-ac',2]
            if a.sound_from:
                verify(a.sound_from,True)
                inp_audio=['-i',a.sound_from];out_audio=['-map','2:a:0','-c:a','copy']
            ff('-i',clip,'-f','ffmetadata','-i',chapters_path,*inp_audio,'-map','0:v:0','-c:v','copy',*out_audio,
               '-map_metadata',1,'-map_chapters',1,'-metadata','title=科隆大教堂  ·  一块石料如何上塔',
               '-metadata','comment=Kölner Dom | 南塔木吊机，传动与动作推演。','-t',42,'-movflags','+faststart',tmp)
            verify(tmp,bool(a.score or a.sound_from))
        tmp.replace(dest)
if __name__=='__main__':main()
