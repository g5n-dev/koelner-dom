#!/usr/bin/env python3
"""Build a publishable static site from the installed edition and the web source.

    python3 tools/download.py archive guide figures panorama cad crane A
    python3 web/build.py --out site --only guide panorama figures drawing crane reader
    python3 web/preview.py --media downloads/镜头档案 --out site --online
    # See web/README.md for the two preview videos. A full build needs H01–H55.
    python3 web/build.py --out build/reader-test --only reader
    python3 web/build.py --out build/site --videos-from build/web-video
    python3 -m http.server 8000 -d site --bind 127.0.0.1

Requires Python 3.11+ and FFmpeg with libx264 and ffprobe for the films.
No network is used during this build. Never publishes or commits files.
Partial builds created with --only do not include other viewers or films.
"""
import argparse
import base64
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARTS = ('portal','reader','drawing','guide','figures','panorama','crane','videos')
FILMS = [('H','营建史','media/history.mp4',6120),
         ('A','分步装配','media/assembly.mp4',2688),
         ('K','南塔吊运','crane/hoist.mp4',1008)]
SCRIPTS = {'guide':'科隆大教堂_互动导览.html','figures':'科隆大教堂_柱像图鉴.html',
           'panorama':'科隆大教堂_时光全景.html','crane':'科隆大教堂_南塔吊机.html'}


def options():
    cli=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('--library',default=Path('downloads'),type=Path)
    cli.add_argument('--out',default=Path('site'),type=Path)
    cli.add_argument('--only',nargs='+',choices=PARTS)
    cli.add_argument('--videos-from',type=Path,help='Reuse web copies named history.mp4, assembly.mp4, hoist.mp4')
    cli.add_argument('--threads',default=6,type=int,help='Video encoder threads')
    cli.add_argument('--repo',default='g5n-dev/koelner-dom')
    cli.add_argument('--tag',default='v0.8.0')
    cli.add_argument('--local-maps',action='store_true',help='Verify custom camera projections with the supplied cameras.json')
    a=cli.parse_args()
    if sys.version_info < (3,11) or not __debug__:cli.error('Run with Python 3.11+ and assertions on')
    a.library=a.library.expanduser().resolve()
    a.out=a.out.expanduser().resolve()
    if not a.library.is_dir():cli.error('Install a release or supply --library')
    if a.out.exists():cli.error('Choose a new --out directory')
    if a.out.is_relative_to(a.library):cli.error('Use separate output and library directories')
    if a.threads<1:cli.error('Provide a positive thread count')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',a.repo):cli.error('Expected --repo owner/name')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',a.tag):cli.error('Expected a release tag')
    a.selected=set(a.only or PARTS)
    if 'videos' in a.selected:
        for program in (['ffprobe'] if a.videos_from else ['ffprobe','ffmpeg']):
            if not shutil.which(program):cli.error('Cannot find '+program)
    return a


def run(script,*args):
    command=[sys.executable,str(ROOT/script),*map(str,args)]
    print('·',shlex.join(command),flush=True)
    subprocess.run(command,check=True)


def regular(p):
    if not p.is_file() or p.stat().st_size<1:raise FileNotFoundError(p)
    return p


def preflight(a):
    lib=a.library
    for key in a.selected:
        if key in SCRIPTS:regular(lib/SCRIPTS[key])
        if key=='portal':
            for name in ['picking.json','stills.json']:regular(lib/'镜头档案'/name)
        if key=='reader':
            for book in ('handbook','atlas'):regular(lib/'阅览室'/book/'index.json')
        if key=='drawing':
            for j in range(1,25):regular(lib/'矢量图纸'/'线稿数据'/f'V{j:02d}.js')
        if key=='videos':
            for code,name,path,_ in FILMS:
                if a.videos_from:regular(a.videos_from/Path(path).name)
                else:regular(lib/f'科隆大教堂_{name}.mp4')


def drawing_files(lib,work):
    work.mkdir()
    for j in range(1,25):
        key=f'V{j:02d}'
        src=lib/'矢量图纸'/'线稿数据'/(key+'.js')
        raw=src.read_bytes()
        start=f'window.KDLines("{key}","'.encode('ascii')
        if not raw.startswith(start) or not raw.endswith(b'");\n'):raise ValueError(src)
        (work/(key+'.bin')).write_bytes(base64.b64decode(raw[len(start):-4],validate=True))


def film_file(path,count):
    command=['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(path)]
    movie=json.loads(subprocess.check_output(command))
    streams=movie['streams']
    video,=[x for x in streams if x['codec_type']=='video']
    audio,=[x for x in streams if x['codec_type']=='audio']
    facts=(int(video['nb_frames']),video['width'],video['height'],video['codec_name'],
           video['avg_frame_rate'],audio['codec_name'],int(audio['channels']),int(audio['sample_rate']))
    if facts!=(count,1280,720,'h264','24/1','aac',2,48000):raise ValueError((path,facts))
    if abs(float(audio['duration'])-count/24)>.04:raise ValueError('Audio duration '+str(path))
    if len(movie['chapters'])!={6120:14,2688:28,1008:12}[count]:raise ValueError('Missing chapters '+str(path))


def media(a,root):
    for code,name,path,frames in FILMS:
        out=root/path
        out.parent.mkdir(exist_ok=True,parents=True)
        src=a.library/f'科隆大教堂_{name}.mp4'
        if a.videos_from:shutil.copyfile(a.videos_from/out.name,out)
        elif code=='K':run('crane/finish.py','--web',src,'--out',out,'--threads',a.threads)
        else:run('edit/media.py',code,'--film',src,'--out',out,'--threads',a.threads)
        film_file(out,frames)


def populate(a,work,root):
    lib=a.library
    extra=['--repo',a.repo,'--tag',a.tag]
    if 'portal' in a.selected:
        opts=['--local-maps'] if a.local_maps else []
        run('web/portal/build.py','--media',lib/'镜头档案','--out',root,'--online',*opts,*extra)
    if 'reader' in a.selected:
        dest=root/'reader'
        for book,count in [('handbook',235),('atlas',24)]:
            source=lib/'阅览室'/book
            (dest/book).mkdir(parents=True)
            for name in ['index.json',*(f'{n:03d}.webp'for n in range(1,count+1))]:
                shutil.copyfile(regular(source/name),dest/book/name)
        run('web/reader/build.py','--out',dest,*extra)
    if 'drawing' in a.selected:
        drawings=work/'drawing'
        drawing_files(lib,drawings)
        run('web/drawing/build.py','--input',drawings,'--online','--out',root/'drawing',*extra)
    if 'guide' in a.selected:
        raw=work/'guide'
        run('web/guide/build.py','unpack',lib/SCRIPTS['guide'],raw)
        run('web/guide/build.py','build',raw,root/'guide'/'index.html','--online')
    if 'figures' in a.selected:
        raw=work/'choir'
        p=HERE/'sculpture'
        run('web/sculpture/unpack.py',lib/SCRIPTS['figures'],'--out',raw)
        run('web/sculpture/build.py','--meta',p/'figures.json','--art',raw/'art','--geo',raw/'geo',
            '--fonts',p/'fonts','--out',root/'figures'/'index.html','--online')
    if 'panorama' in a.selected:
        run('web/panorama/build.py','--packed',lib,'--out',root/'panorama','--online',*extra)
    if 'crane' in a.selected:
        raw=work/'hoist'
        run('web/crane/build.py','unpack',lib/SCRIPTS['crane'],'--out',raw)
        run('web/crane/build.py','pack','--data',raw,'--out',root/'crane','--online',*extra)
    if 'videos' in a.selected:
        media(a,root)
    (root/'.nojekyll').write_bytes(b'')
    full=a.selected==set(PARTS)
    if full:
        for key in PARTS:
            if key!='videos':regular((root if key=='portal'else root/key)/'index.html')
    total=0
    count=0
    for path in root.rglob('*'):
        if path.is_symlink():raise ValueError(path)
        if not path.is_file():continue
        if path.name!='.nojekyll':regular(path)
        n=path.stat().st_size
        if n>97_000_000:print('Large file. Check hosting limits:',path.name,n)
        total+=n
        count+=1
    result='Complete'if full else'Partial'
    print(result,'build ·',count,'files ·',total,'bytes',flush=True)


def main():
    a=options()
    preflight(a)
    a.out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='dom-web-') as tmp:
        work=Path(tmp)
        root=work/'site'
        root.mkdir()
        populate(a,work,root)
        if a.out.exists():raise FileExistsError(a.out)
        root.rename(a.out)
    print(a.out)


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.CalledProcessError) as error:raise SystemExit(str(error))from error
