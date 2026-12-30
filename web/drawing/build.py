"""Build a standalone drawing table using the same packed paths as the DXFs."""
import argparse,csv,json,base64,sys,shutil,re
from pathlib import Path
P=Path(__file__).resolve().parent
Q=P.parent/'portal'
sys.path.insert(0,str(P.parents[1]/'drawings'))
from project import VIEWS,csvrows
from stitch import unpack
def read(f):return f.read_text(encoding='utf8')
def pack(d):return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def run(opt):
    d=opt.out
    d.mkdir(parents=True,exist_ok=True)
    online=opt.online
    data=d/('lines'if online else '线稿数据')
    data.mkdir(exist_ok=True)
    url='https://github.com/'+opt.repo+'/releases/download/'+opt.tag+'/Koelner_Dom_Drawings.zip'
    db=dict(online=online,zip=url,dir=data.name,views={},parts={})
    dates={int(e['模型年份']):e for e in csvrows('营建史年表')}
    for k,entry in VIEWS.items():
        src=opt.input/(k+'.bin')
        m=unpack(src)
        assert json.loads(pack(entry))=={key:m[key]for key in entry},k
        parts=m.pop('parts')
        db['parts'][k]=[[a[0],a[1],a[2]]for a in parts]
        m['n']=len(parts)
        if m['year']:
            row=dates[m['year']]
            m.update(history=row['历史背景'],title=row['题目'],refs=row['资料代码'])
        db['views'][k]=m
        if online:
            shutil.copy2(src,data/src.name)
        else:
            js=b'window.KDLines("'+k.encode('ascii')+b'","'+base64.b64encode(src.read_bytes())+b'");\n'
            (data/(k+'.js')).write_bytes(js)
        del parts
    for f in (Q/'fonts').glob('*'):
        if f.suffix in ['.woff2','.txt']:shutil.copy2(f,data/f.name)
    mark=read(Q/'crest.svg')
    (data/'mark.svg').write_text(mark.replace('currentColor','#a04523'),encoding='utf8')
    html=read(P/'layout.html').replace('<!--CREST-->',mark).replace('/*CSS*/',read(P/'style.css'))
    html=html.replace('/*BOOT*/',pack(db)).replace('/*SCRIPT*/',read(P/'drawing.js')).replace('__DIR__',data.name)
    (d/'index.html').write_text(html,encoding='utf8')
    n=sum(len(v)for v in db['parts'].values())
    print('Online' if online else 'Local',len(VIEWS),'sheets',n,'objects',len(html.encode('utf8')),'bytes')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--online',action='store_true')
    ap.add_argument('--repo',default='g5n-dev/koelner-dom')
    ap.add_argument('--tag',default='v0.8.0')
    args=ap.parse_args()
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',args.repo)or not re.fullmatch(r'[\w.-]+',args.tag):raise ValueError('Invalid source')
    run(args)
