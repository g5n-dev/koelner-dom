"""Build the two-book companion reader after pages.py. All paths are static."""
from pathlib import Path
import json,re,argparse,shutil,csv,sys
P=Path(__file__).resolve().parent
Q=P.parent/'portal'
sys.path.insert(0,str(P.parent))
from relationships import SOUTH,STEP_SHEETS,crosslinks
IDX=P.parents[1]/'index'
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--out',type=Path,required=True,help='Directory containing handbook/ and atlas/')
cli.add_argument('--repo',default='g5n-dev/koelner-dom')
cli.add_argument('--tag',default='v1.0.0')
cli.add_argument('--offline',action='store_true',help='Link to the finished PDFs beside the local portal')
args=cli.parse_args()
def read(f):return f.read_text(encoding='utf8')
def js(d):return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def csvrows(name):
    with (IDX/(name+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
if not re.fullmatch('[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+',args.repo) or not re.fullmatch('[a-zA-Z0-9_.-]+',args.tag):raise ValueError('Unexpected repository or tag')
cfg={'offline':args.offline,'repo':'https://github.com/'+args.repo+'/releases/download/'+args.tag+'/'}
for book,pages in [('handbook',235),('atlas',24)]:
    db=json.loads(read(args.out/book/'index.json'))
    if len(db['pages'])!=pages:raise ValueError(book)
    for i,row in enumerate(db['pages'],1):
        if not (args.out/book/(f'{i:03d}.webp')).is_file():raise FileNotFoundError((book,i))
    cfg[book]=db['pages']
cfg['related']={}
refs={}
for x in csvrows('文献与引用页'):
    refs[x['资料代码']]=[x['序号'],x['来源与条目'],x['原文链接'],int(x['手册文献页']),[int(n)for n in x['手册引用页'].split('、')if n]]
cfg['refs']=refs
assert len(refs)==95
cfg['chronology']={}
cfg['steps']={}
cfg['shots']={}
def link(page,path,label):
    items=cfg['related'].setdefault(int(page),[])
    if [path,label]not in items:items.append([path,label])
cfg['byPlate']={}
def atlaslink(page,path,label):
    items=cfg['byPlate'].setdefault(int(page),[])
    if [path,label]not in items:items.append([path,label])
for x in csvrows('营建史年表'):
    k=x['手册页'];link(k,'#time/'+x['模型年份'],'年表 · '+x['模型年份'])
    year=int(x['模型年份'])
    link(k,'guide#year/'+str(year),'3D · '+str(year))
    if year in SOUTH:link(k,'drawing#'+SOUTH[year],'南立面 · '+SOUTH[year])
    if year==1322:link(k,'figures#F05-body','柱像 · 彼得')
    cfg['chronology'][k]=[x[f] for f in ('叙事时间','场景01和07标记帧','历史背景','建筑与细节','观察提示','复原范围')]+[x['资料代码'].split()]
    assert all(k in refs for k in x['资料代码'].split())
for x in csvrows('装配与代码'):
    cfg['steps'][x['手册累计图页']]=[x[f] for f in ('目的','建模操作','检查方法','02首件就位帧','02末件就位帧','本步物体数','精雕版本步面数','手册细节图页','手册年代页')]
    for field in ('手册累计图页','手册细节图页'):
        link(x[field],'#build/'+x['工序'],'工序 '+x['工序'])
        link(x[field],'guide#step/'+x['工序'],'3D · 第 '+x['工序']+' 步')
        drawing=STEP_SHEETS[int(x['工序'])]
        link(x[field],'drawing#'+drawing,'线稿 · '+drawing)
        link(x[field],'#study/A'+x['分步装配镜号'].zfill(2),'A'+x['分步装配镜号'].zfill(2))
for x in csvrows('分镜与字幕'):
    j=int(x['镜号'])
    p=219 if x['镜头场景']=='9' else 216 if j<20 else 217 if j<38 else 218
    key=('A'if p==219 else'H')+f'{j:02d}'
    cfg['shots'].setdefault(p,[]).append([key]+[x[f]for f in ('入点（分秒帧）','工程镜名','字幕正文','手册对照页','镜头首帧','镜头末帧')])
    if x['镜头场景']=='8':
        name='H'+x['镜号'].zfill(2)
        link(x['手册对照页'],'#study/'+name,name)
for x in csvrows('全景机位与年代'):
    link(x['手册页'],'panorama#'+x['全景编号'],'360° '+x['全景编号'])
crosslinks(link,atlaslink)
for section,limit in [('related',235),('byPlate',24)]:
    assert all(1<=n<=limit for n in cfg[section])
    print(section,len(cfg[section]),'pages,',sum(map(len,cfg[section].values())),'direct links')
assert [len(cfg[k]) for k in ('chronology','steps')]==[48,26]
assert [len(cols)for cols in cfg['shots'].values()]==[19,18,18,28]
page=read(P/'reader.html').replace('/*STYLE*/',read(P/'reader.css')).replace('/*SCRIPT*/',read(P/'reader.js')).replace('/*CATALOGUE*/',js(cfg))
crest=read(Q/'crest.svg')
page=page.replace('<!--MARK-->',crest)
for f in (Q/'fonts').glob('*'):
    if f.name in ('NOTICE.txt','FolioSans.woff2','FolioSong.woff2','FolioGara.woff2','FolioMono.woff2'):shutil.copy2(f,args.out/f.name)
(args.out/'index.html').write_text(page,encoding='utf8')
print('Static reader',len(page.encode()),'bytes and',len(cfg['related']),'linked page entries')
