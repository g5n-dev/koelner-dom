"""Chronicle image derivatives and viewer. The folded .html can be used alone.
  python3 chronicle/pack.py pictures --plates build/plates --tracing build/traces --stills build/stills --out build/pictures
  python3 chronicle/pack.py build --data build/pictures --out build/fold
  python3 chronicle/pack.py build --file downloads/科隆大教堂_营建年表.html --out site/chronicle --online
"""
from pathlib import Path
import argparse,base64,json,struct,subprocess,shutil,re,hashlib
from catalog import *

TITLE='科隆大教堂_营建年表.html'
read=lambda p:p.read_text(encoding='utf8')
def json_text(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def check(image,dim):
    if not image.startswith(b'RIFF')or image[8:12]!=b'WEBP' or struct.unpack('<I',image[4:8])[0]+8!=len(image):raise ValueError('Invalid WebP')
    if dim:
        if image[12:16]!=b'VP8X'or not (image[20]&16):raise ValueError('Expected transparent WebP')
        size=[int.from_bytes(image[j:j+3],'little')+1 for j in (24,27)]
        if size!=dim:raise ValueError('Different view size '+str(size))
def derivative(src,dst,quality=90,size=0):
    cmd=['cwebp','-quiet','-metadata','none','-q',str(quality),'-m','5','-alpha_q','100']
    if size:cmd+=['-resize',str(size),'0']
    subprocess.run([*cmd,str(src),'-o',str(dst)],check=True)
def pictures(a):
    out=a.out
    model=json.loads(read(a.plates/'station.json'))
    if model['render']!=[2304,1944]or model['ortho_scale']!=254:raise ValueError('Use the reference station')
    out.mkdir(exist_ok=True,parents=True)
    for r in rows():
        stem=str(r['y'])
        full=out/(stem+'.webp')
        if not full.is_file()or a.force:
            derivative(a.plates/(stem+'.png'),full,92)
        check(full.read_bytes(),model['render'])
        close=out/('d'+stem+'.webp')
        if not close.is_file()or a.force:
            src=photo(r,a.stills)
            if src.stat().st_size<160000:shutil.copyfile(src,close)
            else:derivative(src,close,88,920)
        check(close.read_bytes(),None)
        print(stem,full.stat().st_size,close.stat().st_size,flush=True)
    shutil.copyfile(a.plates/'station.json',out/'station.json')
    shutil.copyfile(a.tracing/'traces.bin',out/'traces.bin')

def build(a):
    d=rows()
    labels={}
    for row in table(HERE/'interface.psv','|'):
        if len(row)!=4 or row[0]in labels:raise ValueError(row)
        labels[row[0]]=row[1:]
    froot=ART.parent/'fonts'
    sources={s[1]:s[2:4] for s in table(ROOT/'index'/'文献与引用页.csv')}
    if any(not sources[k][1].startswith(('https://','http://'))for r in d for k in r['refs']):raise ValueError('Missing URL')
    if a.file:
        data=json.loads(read(a.file).split('<script type="application/json" id="records">',1)[1].split('</script>',1)[0])
        if data['online']:raise ValueError('Please supply the offline viewer')
        def raw(k):return base64.b64decode(data['pictures'][k].split(',',1)[1],validate=True)
    else:
        def raw(k):return (a.data/k).read_bytes()
    def write(name,b):
        p=a.out/name
        if p.exists()and not a.force:raise FileExistsError(p)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    def asset(name,payload,mime):
        if a.online:
            write('images/'+name,payload);return 'images/'+name
        return 'data:'+mime+';base64,'+base64.b64encode(payload).decode()
    files={}
    for r in d:
        for prefix in ('','d'):
            k=prefix+str(r['y'])+'.webp';img=raw(k)
            check(img,None if prefix else [2304,1944])
            files[k]=asset(k,img,'image/webp')
    trace=raw('traces.bin')
    if len(trace)%8:raise ValueError('Invalid tracing')
    files['traces.bin']=asset('traces.bin',trace,'application/octet-stream')
    hashes={k:hashlib.sha256(raw(k)).hexdigest()for k in files}
    if a.file and data['hashes']!=hashes:raise ValueError('Corrupt images or lines')
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',a.repo)or not re.fullmatch(r'[\w.-]+',a.tag):raise ValueError('Invalid release')
    db=dict(rows=d,chapters=CHAPTERS,lang=labels,sources=sources,online=a.online,pictures=files,hashes=hashes,
            release='https://github.com/'+a.repo+'/releases/download/'+a.tag+'/')
    css='/*\n'+read(froot/'NOTICE.txt')+'\n*/\n'
    for name in ['FolioGara','FolioSong','FolioMono','FolioSans']:
        filename=name+'.woff2'
        src=asset(filename,(froot/filename).read_bytes(),'font/woff2')
        css+='@font-face{font-family:'+name+';src:url("'+src+'") format("woff2");font-weight:100 900;font-display:swap}\n'
    crest=read(ART.parent/'crest.svg')
    html=read(HERE/'viewer.html')
    for token,payload in [('TITLE','科隆大教堂 · 营建年表'),('STYLE',css+read(HERE/'viewer.css')),('MARK',crest),
            ('ICON',base64.b64encode(crest.replace('currentColor','#c5914e').encode()).decode()),('SCRIPT',read(HERE/'viewer.js')),('DATA',json_text(db))]:
        assert html.count('@@'+token+'@@')==1
        html=html.replace('@@'+token+'@@',payload)
    write('index.html'if a.online else TITLE,html.encode())
    if a.online:write('images/NOTICE.txt',(froot/'NOTICE.txt').read_bytes())
    print('Viewer',len(html),'characters',len(files),'assets',len(d),'dates')

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(required=True)
    for fn in (build,pictures):
        p=sub.add_parser(fn.__name__);p.set_defaults(fn=fn)
        p.add_argument('--out',required=True,type=Path)
        p.add_argument('--force',action='store_true')
        if fn==build:
            src=p.add_mutually_exclusive_group(required=True)
            src.add_argument('--data',type=Path);src.add_argument('--file',type=Path)
            p.add_argument('--online',action='store_true')
            p.add_argument('--repo',default='g5n-dev/koelner-dom')
            p.add_argument('--tag',default='v1.0.0')
        else:
            for k in ['tracing','plates','stills']:p.add_argument('--'+k,type=Path,required=True)
    a=cli.parse_args();a.fn(a)
if __name__=='__main__':main()
