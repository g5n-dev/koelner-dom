"""Build the downloadable and static web editions of the panorama viewer.
Reads either the output of pictures.py or the unpacked panorama release.
"""
from pathlib import Path
import argparse,base64,hashlib,json,re,shutil,struct,sys,zlib
P=Path(__file__).resolve().parent
U='全景数据'
NAME='科隆大教堂_时光全景.html'
ORDER='base start groups places photos markers parts mats steps paths eras sources book tour'.split()
def text(path):
    return path.read_text(encoding='utf8')
def load(k):
    return json.loads(text(P/(k+'.json')))
def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def base(path):
    return base64.b64encode(path.read_bytes()).decode('ascii')
def fonts():
    root=P/'fonts'
    notice=text(root/'NOTICE.txt').replace('*/','* /')
    faces=[]
    for name in ['KDMono','KDGara','KDSong']:
        value=base(root/(name+'.woff2'))
        faces.append("@font-face{font-family:"+name+";font-weight:100 900;src:url(data:font/woff2;base64,"+value+") format('woff2');font-display:swap;}")
    return '/*'+notice+'*/\n'+'\n'.join(faces)
def unbox(file,key):
    raw=file.read_bytes()
    prefix=b'window.KD360("'+key.encode('ascii')+b'",'
    if not raw.startswith(prefix)or not raw.endswith(b'");\n'):raise ValueError(file)
    dim,payload=raw[len(prefix):-4].split(b',"',1)
    return int(dim),base64.b64decode(payload,validate=True)
def verify(key,n,data):
    if key.endswith('_g'):
        if n!=1280:raise ValueError((key,n))
        if len(zlib.decompress(data))!=24*n*n:raise ValueError('Unexpected cube size '+key)
    else:
        expected=3584 if key.endswith('_m')else 8192
        if n!=expected or not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):raise ValueError('JPEG '+key)
        for tag in (b'GPano:ProjectionType="equirectangular"',b'GPano:FullPanoWidthPixels="'+str(n).encode('ascii')+b'"'):
            if tag not in data[:3800]:raise ValueError('GPano '+key)
def save(path,buf):
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(buf)
    tmp.replace(path)
def record(args):
    db=load('content')
    db.update(parts=load('parts'),paths=load('paths'))
    db={key:db[key] for key in ORDER}
    assert [len(db[k])for k in ('photos','markers','tour','places','parts','mats')]==[76,76,47,22,1993,199]
    cams=load('cams')
    assert set(cams)==set(db['photos'])==set(db['markers'])
    source=None
    for k in db['places']:
        item=db['places'][k]
        path=args.packed/'small'/(k+str(item['main'])+'.jpg')
        if path.is_file():
            item['thumb']=base(path)
        else:
            # Recover only JPEG bytes from the JSON. Do not evaluate script text.
            if source is None:
                page=text(args.packed/NAME)
                head='const DATA='
                offset=page.index(head)+len(head)
                source=json.JSONDecoder().raw_decode(page,offset)[0]['places']
            if source[k]['main']!=item['main']:raise ValueError('Station mismatch '+k)
            thumb=source[k]['thumb']
            data=base64.b64decode(thumb,validate=True)
            if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):
                raise ValueError('Invalid station preview '+k)
            item['thumb']=thumb
    if args.online:
        db['base']='views'
        db['online']='https://github.com/'+args.repo+'/releases/download/'+args.tag+'/Koelner_Dom_Panorama.zip'
    for i,(key,m)in enumerate(db['photos'].items(),1):
        assert m['key']==key and m['frame']==cams[key]['frame'] and m['station']==cams[key]['station']
        root=args.packed/U
        for suffix in (['_m','_g'] if args.online else ['','_m','_g']):
            k=key+suffix
            src=root/(k+'.js')
            if not args.online and not args.verify:
                if not src.is_file() or src.stat().st_size<100:raise FileNotFoundError(src)
            else:
                dim,buf=unbox(src,k)
                verify(k,dim,buf)
            if args.online:
                geo=suffix=='_g'
                if geo:m['side']=dim
                else:m.update(w=dim,lite=False)
                path=args.out/db['base']/(key+('.bin'if geo else'.jpg'))
                save(path,buf)
            else:
                path=args.out/U/src.name
                if path.resolve()!=src.resolve():
                    path.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(src,path)
        if i%10==0:print('Views',i,len(cams),flush=True)
    return db
def template(d):
    h=text(P/'page.inc')
    h=re.sub('__([a-z-]+)__',lambda m:'<svg class="ic" aria-hidden="true"><use href="#i-'+m.group(1)+'"/></svg>',h)
    for key,val in [('FONT',fonts()),('STYLE',text(P/'skin.css')),('LENS',text(P/'lens.js')),('APP',text(P/'app.js')),('DATA',encode(d))]:
        token='__'+key+'__'
        if token not in h:raise ValueError(token)
        h=h.replace(token,val)
    if d.get('online'):
        h=h.replace('请在启用 JavaScript 的浏览器中打开本地文件，保留同级的“全景数据”文件夹。','请在浏览器中启用 JavaScript 再打开全景。')
    return h
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--packed',required=True,type=Path,help='Output of pictures.py, or the folder with the offline panorama HTML and data')
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--online',action='store_true',help='Use lighter images and individual HTTP requests')
    ap.add_argument('--verify',action='store_true',help='Decode every wrapper and compressed surface stream')
    ap.add_argument('--repo',default='g5n-dev/koelner-dom')
    ap.add_argument('--tag',default='v0.8.0')
    args=ap.parse_args()
    if not __debug__:raise RuntimeError('Do not disable assertions')
    if not re.fullmatch(r'[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+',args.repo)or not re.fullmatch(r'[a-zA-Z0-9_.-]+',args.tag):raise ValueError('Unexpected repository or tag')
    data=record(args)
    page=template(data).encode('utf8')
    out=args.out/('index.html' if args.online else NAME)
    save(out,page)
    print(out,len(page),'bytes, sha256',hashlib.sha256(page).hexdigest())
if __name__=='__main__':main()

