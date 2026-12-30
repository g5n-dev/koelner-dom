"""Package a single offline HTML exhibit or the same study for a static website.

Examples, from the repository root
  python3 web/crane/build.py pack --data build/kran --plates build/views --stills downloads/镜头档案 --out build/offline
  python3 web/crane/build.py unpack downloads/科隆大教堂_南塔吊机.html --out build/kran
  python3 web/crane/build.py pack --data build/kran --out build/site/crane --online

Requires Python 3.11+. cwebp is needed only when compiling from Blender's PNGs.
Video and links to the main portal are relative to the HTML. The film is not
embedded, so an audio track is never part of the source tree.
"""
from pathlib import Path
import argparse,json,base64,sys,gzip,hashlib,struct,subprocess,re
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
sys.path.insert(0,str(ROOT/'crane'))
from script import SHOTS,CAPTIONS,PLATE_FRAMES
from names import PARTS,MATS
FRAMES=PLATE_FRAMES
TITLE='科隆大教堂_南塔吊机.html'

def b64(b):return base64.b64encode(b).decode('ascii')
def js(d):return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def read(p):return p.read_text(encoding='utf-8')
def raw(p):return p.read_bytes()
def digest(b):return hashlib.sha256(b).hexdigest()
def write(p,b,opt):
    if p.exists()and not opt.force:
        if raw(p)==b:return
        raise FileExistsError(p.name)
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_bytes(b)
def check(d,binfile):
    if digest(binfile)!=d['sha256']or d['format']!='Domkran1':raise ValueError('Unknown data')
    blob=gzip.decompress(binfile)
    if len(blob)!=d['bytes']or d['frames']!=1009 or d['fps']!=24 or len(d['parts'])!=104:raise ValueError('Inconsistent geometry')
    v=d['vertices']*24;t=v+d['indices']*4
    if len(blob)-t!=d['frames']*len(d['parts'])*48:raise ValueError('Unexpected number of keys')
    for j in d['parts']:
        if j['start']+j['count']>d['fullIndices']or j['nav']+j['navSize']>d['indices']:
            raise ValueError('Outside index range')
    if max(a for a, in struct.iter_unpack('<I',blob[v:t]))>=d['vertices']:raise ValueError('Index exceeds vertex count')
    mat=bytearray(len(blob)-t)
    span=len(d['parts'])*48
    for c in range(span):
        mat[c::span]=blob[t+c*d['frames']:t+(c+1)*d['frames']]
    if digest(mat)!=d['matrix_sha256']:raise ValueError('Pose data')
def convert(p,size):
    if not p.is_file():raise FileNotFoundError(p)
    cmd=['cwebp','-quiet','-q','93'if size==0 else'80','-m','6','-metadata','none']
    if size:cmd+=['-resize',str(size),'0']
    return subprocess.check_output([*cmd,str(p),'-o','-'])

def unpack(a):
    html=read(a.file)
    d=json.loads(html.split('id="db">',1)[1].split('</script>',1)[0])
    if d['online']:raise ValueError('Please use the offline release')
    geo=base64.b64decode(html.split('id="binary">',1)[1].split('</script>',1)[0],validate=True)
    check(d,geo)
    for k,s in d['images'].items():
        if not re.fullmatch(r'[KT][0-9]{1,2}|H20|H34',k):raise ValueError(k)
        bytes0=base64.b64decode(s.split(',',1)[1],validate=True)
        if not bytes0.startswith(b'RIFF')or bytes0[8:12]!=b'WEBP':raise ValueError(k)
        write(a.out/'plates'/(k+'.webp'),bytes0,a)
    for key in ['images','notes','shots','captions','online','partsI18n','matI18n','framesAt','movie','home','download','sources']:
        del d[key]
    write(a.out/'scene.bin',geo,a)
    write(a.out/'data.json',(js(d)+'\n').encode(),a)
    print('Unpacked and verified',d['matrix_sha256'])

def pack(a):
    d=json.loads(read(a.data/'data.json'))
    binfile=raw(a.data/'scene.bin')
    check(d,binfile)
    def link(b,name,mime='image/webp'):
        if a.online:
            write(a.out/name,b,a);return name
        return 'data:'+mime+';base64,'+b64(b)
    img={}
    for i,f in enumerate(FRAMES):
        for size,k in [(0,'K'),(344,'T')]:
            name=k+str(i)
            b=convert(a.plates/f'K{i}_{f:04}.png',size)if a.plates else raw(a.data/'plates'/(name+'.webp'))
            img[name]=link(b,'plates/'+name+'.webp')
    for key in ['H20','H34']:
        b=raw((a.stills/'color' if a.stills else a.data/'plates')/(key+'.webp'))
        img[key]=link(b,'plates/'+key+'.webp')
    notes={}
    for base in ('notes','labels'):
        for row in read(P/(base+'.psv')).splitlines():
            if not row:continue
            k,*terms=row.split('|')
            if k in notes or len(terms)!=3 or not all(terms):raise ValueError(k)
            notes[k]=terms
    urls=[u for u in read(ROOT/'crane'/'exhibit.zh.txt').splitlines()if u.startswith('https://')]
    sources=[
       (urls[0],'Erzbistum Köln · 2018'),
       (urls[2],'Dombauarchiv Köln · Theodor Creifelds, 1868'),
       (urls[1],'DOMRADIO · Matthias Deml'),
       ('https://www.ub.uni-heidelberg.de/helios/fachinfo/www/kunst/digilit/koelner_domblatt.html',
        'UB Heidelberg · Richard Voigtel, 58. Baubericht · Nr. 273, 30.06.1868, S. 3'),
       ('https://zdv.de/domblaetter/ansicht/domblatt-1842-1892.html','Zentral-Dombau-Verein · 1842–1892')]
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',a.repo)or not re.fullmatch(r'[\w.-]+',a.tag):raise ValueError('Invalid URL components')
    links='https://github.com/'+a.repo+'/releases/download/'+a.tag+'/'
    d.update(notes=notes,shots=SHOTS,captions=CAPTIONS,images=img,online=a.online,
        partsI18n=PARTS,matI18n=MATS,framesAt=FRAMES,sources=sources,
        movie='hoist.mp4'if a.online else'科隆大教堂_南塔吊运.mp4',home='../index.html'if a.online else'打开这里.html',
        download=links+'Koelner_Dom_Crane.zip' if a.online else 'Koelner_Dom_Kran.blend')
    fonts=P.parent/'portal'/'fonts'
    css='/*\n'+read(fonts/'NOTICE.txt').replace('*/','* /')+'\n*/\n'
    for f in sorted(fonts.glob('*.woff2')):
        url=link(raw(f),'fonts/'+f.name,'font/woff2')
        css+='@font-face{font-family:'+f.stem+';src:url("'+url+'") format("woff2");font-weight:100 900;font-display:swap}\n'
    if a.online:
        write(a.out/'fonts'/'NOTICE.txt',raw(fonts/'NOTICE.txt'),a)
        write(a.out/'scene.bin',binfile,a)
    css+=read(P/'style.css')
    crest=read(P.parent/'portal'/'crest.svg')
    page=read(P/'page.html')
    for k,v in dict(ICON=b64(crest.replace('currentColor','#b78143').encode()),CREST=crest,STYLE=css,CATALOGUE=js(d),
                    BINARY=''if a.online else'<script type="application/octet-stream" id="binary">'+b64(binfile)+'</script>',
                    ENGINE=read(P/'engine.js'),APP=read(P/'app.js')).items():
        token='@@'+k+'@@'
        if page.count(token)!=1:raise ValueError(token)
        page=page.replace(token,v)
    out=a.out/('index.html'if a.online else TITLE)
    write(out,page.encode(),a)
    print('Built',out.name,out.stat().st_size,'bytes',len(img),'plates and thumbnails')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    cmds=ap.add_subparsers(required=True)
    for fn in [pack,unpack]:
        cli=cmds.add_parser(fn.__name__)
        cli.add_argument('--out',type=Path,required=True)
        cli.add_argument('--force',action='store_true')
        cli.set_defaults(func=fn)
        if fn is pack:
            cli.add_argument('--data',type=Path,required=True)
            cli.add_argument('--plates',type=Path)
            cli.add_argument('--stills',type=Path)
            cli.add_argument('--online',action='store_true')
            cli.add_argument('--repo',default='g5n-dev/koelner-dom')
            cli.add_argument('--tag',default='v1.0.0')
        else:cli.add_argument('file',type=Path)
    args=ap.parse_args()
    args.func(args)
