"""Create the clean picture for the VSE or a compact web copy of a finished film.

Use the original PNG frame sequence for --frames and the final subtitled film
for --film. Both commands require FFmpeg with libx264. Indexing starts at PNG 0.
"""
import argparse,json,os,sys,struct,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'film'))
from frame import Reels,MAX,FPS
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('reel',choices=['H','A'])
opt=cli.add_mutually_exclusive_group(required=True)
opt.add_argument('--frames',type=Path,help='Clean film directory, 000000.png onwards')
opt.add_argument('--film',type=Path,help='Completed film with sound and titles for the web edition')
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--threads',type=int,default=6)
cli.add_argument('--force',action='store_true')
a=cli.parse_args()
dest=a.out.resolve()
if dest.suffix!='.mp4' or dest.exists() and not a.force:raise FileExistsError(dest)
if a.film and dest==a.film.resolve():raise ValueError('Choose a different output path')
dest.parent.mkdir(exist_ok=True,parents=True)
R=a.reel;n=MAX[R]
Q=Reels().shots[R]
def check(path):
    result=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    return [s for s in result['streams']if s['codec_type']in ['audio','video']]
def verify(path,web):
    streams=check(path)
    if len(streams)!=(2 if web else 1):raise ValueError(str(path))
    v=streams[0]
    if not (int(v['nb_frames'])==n and v['avg_frame_rate']=='24/1'and
            [v['width'],v['height']]==([1280,720] if web else [2560,1440]) and
            abs(float(v['duration'])-n/24)<.002):
        raise ValueError('Frame rate, duration or resolution mismatch')
    if web:
        if path.stat().st_size>=97_000_000 or abs(float(streams[1]['duration'])-n/24)>.029:
            raise ValueError('Check the audio track and file size')
    print(path.name,n,'frames',path.stat().st_size,'bytes',flush=True)
def call(args):
    subprocess.run(['ffmpeg','-xerror','-loglevel','error','-nostdin','-y','-filter_threads','3',*args],check=True)
tag=['-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv']
breaks=','.join(f"{q['start']/24:.8f}" for q in Q)
base=['-c:v','libx264','-preset','slow','-threads:v',str(a.threads),'-pix_fmt','yuv420p',
      '-force_key_frames',breaks,'-fps_mode','passthrough',*tag]
tail=['-video_track_timescale','24000','-movflags','+faststart']
with tempfile.TemporaryDirectory(dir=dest.parent)as dr:
    tmp=Path(dr)/dest.name
    if a.frames:
        for j in range(n):
            name=a.frames/(f'{j:06d}.png')
            with name.open('rb')as f:
                f.seek(16)
                if struct.unpack('>II',f.read(8))!=(2560,1440):raise ValueError(str(name))
                f.seek(-8,2)
                if f.read(4)!=b'IEND':raise ValueError(str(name))
        vf='scale=iw:ih:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p'
        print(R,'Encoding text-free picture with one-second GOPs',flush=True)
        call(['-threads','3','-framerate','24','-start_number','0','-i',a.frames/'%06d.png',
              '-map','0:v:0','-frames:v',str(n),'-an','-vf',vf,*base,'-crf','15',
              '-x264-params','aq-mode=3:aq-strength=0.84:ref=4:keyint=24:min-keyint=8:open-gop=0',*tail,tmp])
        verify(tmp,False)
    else:
        src=check(a.film)
        if len(src)!=2 or int(src[0]['nb_frames'])!=n:raise ValueError('Incorrect film')
        vf='scale=1280:720:flags=lanczos+accurate_rnd+full_chroma_int:in_range=tv:out_range=tv,format=yuv420p'
        params=['-threads','4','-i',a.film,'-map','0:v:0','-vf',vf,*base,'-b:v','2690k'if R=='H'else'5150k',
                '-x264-params','aq-mode=3:aq-strength=0.83:ref=4:keyint=72:min-keyint=12:open-gop=0',
                '-passlogfile',Path(dr)/'enc']
        print(R,'Web edition • pass 1',flush=True)
        call([*params,'-an','-pass','1','-f','null',os.devnull])
        print(R,'Web edition • pass 2',flush=True)
        call([*params,'-map','0:a:0','-c:a','copy','-map_metadata','0','-map_chapters','0','-pass','2',*tail,tmp])
        verify(tmp,True)
    tmp.replace(dest)
