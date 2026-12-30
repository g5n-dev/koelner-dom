"""Pack the offline high-choir reader. Standard library, no web service."""
from pathlib import Path
import argparse,json,base64,re,shutil
from records import portraits,references,chapters
P=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--meta',type=Path,required=True,help='Chorfiguren.py --stats figures.json')
cli.add_argument('--art',type=Path,required=True,help='112 WebP plates, thumbnails and details')
cli.add_argument('--geo',type=Path,required=True,help='geometry.py output directory')
cli.add_argument('--fonts',type=Path,help='Optional subset WOFF2 fonts and NOTICE.txt')
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--force',action='store_true')
cli.add_argument('--online',action='store_true',help='Split out individual images and figure bundles')
args=cli.parse_args()
if args.out.suffix!='.html' or args.out.is_file() and not args.force:raise FileExistsError('Please choose a new .html file')
def read(f):return f.read_text(encoding='utf8')
def as64(f):return base64.b64encode(f.read_bytes()).decode('ascii')
def literal(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
def key(sc,fr):return '%02d_%04d'%(sc,fr)
def fonts():
    if not args.fonts:return ''
    css=['/*'+read(args.fonts/'NOTICE.txt').replace('*/','* /')+'*/']
    for f in sorted(args.fonts.glob('Ink*.woff2')):
        css.append('@font-face{font-family:'+f.stem+';font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,'+as64(f)+') format("woff2")}')
    return '\n'.join(css)
data=json.loads(read(args.meta))
rows=data['figures'];wk=data['workshop']
assets={};imgs=set();geometry={}
bundle=args.out.parent/'assets'
if args.online:bundle.mkdir(parents=True,exist_ok=True)
def attach(k,blob):
    assert k not in assets
    assets[k]='<script type="application/octet-stream" id="asset-'+k+'">'+blob+'</script>'
for name in ['damask']+['f%02d'%j for j in range(14)]:
    code=read(args.geo/(name+'.js'))
    assert code.startswith('window.ChorDaten("'+name+'",')and code.strip().endswith(');')
    a,m,b=json.loads('['+code[len('window.ChorDaten('):].strip()[:-2]+']')
    assert a==name
    geometry[a]=m
    if args.online:(bundle/(name+'.bin')).write_bytes(base64.b64decode(b,validate=True))
    else:attach(a,b)
for j,d in enumerate(rows):
    d['text']=portraits[j]
    prev=geometry['f%02d'%j]
    assert prev['name']==d['zh'] and d['vertices']==prev['vertices']
    for sc,col in ((14,'gallery'),(16,'in_place')):
        for r in d[col]:
            r['code']=key(sc,r['frame'])
            imgs.add(r['code'])
    d['thumb']='thumb%02d'%j;d['detail']='detail%02d'%j
    imgs.update([d['thumb'],d['detail']])
    for k in ['bounds','previous','previous_faces','updated']:d.pop(k,None)
for obj in wk:
    obj['code']=key(15,obj['frame'])
    imgs.add(obj['code'])
assert len(imgs)==140
for k in sorted(imgs):
    if not re.fullmatch('[a-z0-9_]+',k):raise ValueError(k)
    if args.online:shutil.copy2(args.art/(k+'.webp'),bundle/(k+'.webp'))
    else:attach(k,as64(args.art/(k+'.webp')))
data=dict(items=rows,workshop=wk,geom=geometry,refs=references,history=chapters)
if args.online:data['web']=True
ht=read(P/'page.html').replace('/*FONT*/',fonts()).replace('/*CSS*/',read(P/'style.css')).replace('/*DATA*/',literal(data))
ht=ht.replace('/*RENDERER*/',read(P/'render.js')).replace('/*APP*/',read(P/'app.js'))
head,last=ht.split('<!-- ASSETS -->')
args.out.parent.mkdir(exist_ok=True,parents=True)
tmp=args.out.with_suffix('.html.new')
with tmp.open('w',encoding='utf-8')as f:
    f.write(head)
    for s in assets.values():f.write(s+'\n')
    f.write(last)
tmp.replace(args.out)
print(len(imgs),'WebP,',len(geometry),'geometry and texture packs.',args.out.name,args.out.stat().st_size)

