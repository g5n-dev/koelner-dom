"""Build a static reading copy of the two original books. Requires PyMuPDF,
pdftocairo (Poppler) and cwebp (libwebp). Text and links remain searchable.
The originals are available separately as print PDFs.
"""
from pathlib import Path
import argparse,json,subprocess,hashlib,sys,struct,re
from urllib.parse import urlparse
import pymupdf
P=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--handbook',type=Path,required=True)
cli.add_argument('--atlas',type=Path,required=True)
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--resolution',type=int,default=2160,help='Width of handbook images, in pixels')
cli.add_argument('--atlas-resolution',type=int,default=3360)
cli.add_argument('--quality',type=int,default=90)
cli.add_argument('--metadata-only',action='store_true')
cli.add_argument('--force',action='store_true')
a=cli.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
assert __debug__
def render(src,idx,target,pixels):
    part=target.with_suffix('.webp.new')
    raw=subprocess.check_output(['pdftocairo','-png','-singlefile','-scale-to',str(pixels),
                                 '-f',str(idx),'-l',str(idx),str(src.resolve()),'-'])
    assert raw[1:4]==b'PNG'
    w,h=struct.unpack('>II',raw[16:24])
    if w<pixels-1 or abs(h/w-.707)>0.002:raise ValueError((src.name,idx,w,h))
    subprocess.run(['cwebp','-quiet','-m','4','-q',str(a.quality),'-sharp_yuv','-o',str(part),'--','-'],
                   input=raw,check=True)
    part.replace(target)
def pct(v,axis):
    return round(min(1,max(0,v/axis))*100,4)
def rect(r,p):
    x,y,x2,y2=r[:4]
    return [pct(x,p.width),pct(y,p.height),pct(x2-x,p.width),pct(y2-y,p.height)]
def anchor(link,p,total):
    pos=rect(link['from'],p)
    if link['kind']==1:
        t=link['page']+1
        if not 1<=t<=total:raise ValueError(t)
    elif link['kind']==2:
        t=link['uri']
        if urlparse(t).scheme not in ('https','http'):raise ValueError('Unexpected URI')
    else:raise ValueError('Unexpected link type')
    return [*pos,t]
def emit(name,file,width,pages):
    f=pymupdf.open(file)
    toc=f.get_toc()
    if len(toc)!=len(f) or len(f)!=pages:raise ValueError('Use the indexed release PDF')
    folder=a.out/name
    folder.mkdir(exist_ok=True)
    m=folder/'index.json'
    samples=[]
    src_hash=hashlib.sha256(file.read_bytes()).hexdigest()
    old=json.loads(m.read_text(encoding='utf8'))if m.exists()else {}
    force=a.force or (old and old.get('settings')!=[src_hash,width,a.quality])
    for num,page in enumerate(f,1):
        level,title,i=toc[num-1]
        assert i==num
        w,h=page.rect.width,page.rect.height
        target=folder/f'{num:03d}.webp'
        if not a.metadata_only and (force or not target.exists()or target.stat().st_mtime<file.stat().st_mtime):
            render(file,num,target,width)
        blocks=[]
        for b in page.get_text('blocks'):
            if b[6]!=0:continue
            text=re.sub(' +',' ',b[4].strip())
            if text:blocks.append([*rect(b,page.rect),text])
        links=[anchor(k,page.rect,pages)for k in page.get_links()]
        samples.append(dict(title=title,level=level,w=round(w,4),h=round(h,4),words=blocks,links=links))
        if num in (1,2,3,pages)or not num%10:print(name,num,pages,len(links),len(blocks),flush=True)
    content=dict(settings=[src_hash,width,a.quality],pages=samples)
    m.write_text(json.dumps(content,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
    links=sum(len(c['links']) for c in samples)
    if name=='handbook':assert links==5455
    if name=='atlas':assert links==199
    print('OK',name,links,'links',sum(k.stat().st_size for k in folder.glob('*.webp')),'bytes',flush=True)
emit('atlas',a.atlas,a.atlas_resolution,24)
emit('handbook',a.handbook,a.resolution,235)
