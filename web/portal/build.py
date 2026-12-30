#!/usr/bin/env python3
"""Compile the public film atlas for offline use or static serving. No package manager.

Rebuild using an extracted archive: python3 web/portal/build.py --out build/site --media downloads/镜头档案
Rebuild with new imagery: provide --registration and --stills in place of --media.
The two actual movies, the viewers and the books remain external to this build.
"""
from pathlib import Path
import argparse,sys,base64,re,hashlib,shutil,json,html
from catalogue import export,rows,P,ROOT
from plain import write as plain_index
def read(f):
    return f.read_text(encoding='utf-8')
def obj(d):
    return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def copy(src,dst,force=False):
    if not src.is_file():raise FileNotFoundError(src.name)
    if dst.is_file() and dst.samefile(src):return
    if force or not dst.is_file() or dst.stat().st_size!=src.stat().st_size or dst.stat().st_mtime<src.stat().st_mtime:
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(src,dst)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def ensure(dest):
    dest.mkdir(exist_ok=True,parents=True)
    return dest
def snapshot(a,d,folder,cams,manifest):
    """Gather stills and ID buffers, verifying counts, hashes and native camera indices."""
    asset=a.media or a.stills
    reg=a.media or a.registration
    if not asset or not reg:raise ValueError('Supply --media or both --registration and --stills')
    meta=json.loads(read(asset/'stills.json'))
    db=json.loads(read(reg/'picking.json'))
    if not a.preview:copy(manifest,folder/'cameras.json',True)
    if not a.preview and sorted(d['shots'])!=sorted(meta):raise ValueError('Expected all 83 study pairs')
    if sorted(db['maps'])!=sorted(d['shots']):raise ValueError('Expected all 83 pick maps')
    for k,s in d['shots'].items():
        copy(reg/'maps'/(k+'.js'),folder/'maps'/(k+'.js'),a.force)
        if k not in meta and a.preview:
            for part in ('color','clay','thumb'):
                copy(a.preview/(k+'.webp'),folder/part/(k+'.webp'),True)
            continue
        if meta[k]['frame']!=s['study']:raise ValueError('Unexpected registered frame for '+k)
        for part,expect in zip(['color','clay','thumb'],meta[k]['images'],strict=True):
            target=folder/part/(k+'.webp')
            copy(asset/part/target.name,target,a.force)
            if sha(target)!=expect:
                copy(asset/part/target.name,target,True)
                if sha(target)!=expect:raise ValueError('Incorrect content '+target.name)
        m=read(folder/'maps'/(k+'.js'))
        prefix='KDRegister("'+k+'","'
        if not m.startswith(prefix) or not m.endswith('");\n'):raise ValueError('Invalid map')
        z=base64.b64decode(m[len(prefix):-4],validate=True)
        if hashlib.sha256(z).hexdigest()!=cams[k]['sha256_zlib']:raise ValueError('Map mismatch '+k)
    copy(asset/'stills.json',folder/'stills.json',True)
    copy(reg/'picking.json',folder/'picking.json',True)
    (folder/'objects.js').write_text('KDObjects('+obj(db)+');\n',encoding='utf-8')
def make(a):
    if not __debug__:raise ValueError('Do not use -O')
    root=ensure(a.out.resolve())
    sub='media'if a.online else '镜头档案'
    dest=ensure(root/sub)
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',a.repo):raise ValueError('--repo owner/name')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+',a.tag):raise ValueError('--tag')
    menu=rows('labels')
    assert len(set(k[0]for k in menu))==len(menu)and all(len(k)==4 for k in menu)
    if a.local_maps:
        reg=dest if a.ui else a.media or a.registration
        if not reg:raise ValueError('Supply --registration or --media to locate new camera records')
        manifest=reg/'cameras.json'
    else:
        manifest=ROOT/'evidence'/'cameras.json'
    cams=json.loads(read(manifest))
    D=export(cams)
    labels={k[0]:k[1:]for k in menu}
    D.update(archive=sub,local=not a.online,labels=labels,repo='https://github.com/'+a.repo,tag=a.tag,
        preview=bool(a.preview))
    if not a.ui:snapshot(a,D,dest,cams,manifest)
    elif not (dest/'objects.js').is_file():raise ValueError('First run without --ui')
    files=['h'+str(t['y'])for t in D['events']]+['j'+str(t['y'])for t in D['events']if t['detail']]
    files.extend([c[0]for c in D['gallery']]+['day','night','domkran'])
    for nm in files:
        src=P/'art'/(nm+'.webp')
        if a.preview and not src.is_file():src=a.preview/src.name
        copy(src,dest/'art'/src.name,a.force)
    copy(ROOT/'docs'/'img'/'stages.webp',dest/'stages.webp',a.force)
    plain_index(dest,D)
    crest=read(P/'crest.svg')
    (dest/'mark.svg').write_text(crest.replace('currentColor','#ad652f'),encoding='utf-8')
    parts=crest.strip().split('>',1)[1].split('</svg>')[0]
    parts='<g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.21">'+parts+'</g>'
    style='\n'.join(read(P/m)for m in ('paper.css','stage.css','mobile.css'))
    js='\n'.join(read(P/m)for m in ('core.js','home.js','atlas.js','picker.js','cinema.js','router.js'))
    if '</script' in js.lower():raise ValueError('inline script')
    page=read(P/'page.html')
    ids=set(re.findall(r'data-(?:l|label)="(\w+)"',page))
    if ids-set(labels):raise ValueError(ids-set(labels))
    site='https://'+a.repo.split('/')[0]+'.github.io/'+a.repo.split('/')[1]+'/'
    meta=''
    if a.online:
        copy(ROOT/'docs'/'img'/'cover-zh.jpg',dest/'cover.jpg',a.force)
        meta=('<link rel="canonical" href="'+site+'"><meta property="og:url" content="'+site+'">'
              '<meta property="og:image" content="'+site+sub+'/cover.jpg">'
              '<meta property="og:image:width" content="1440"><meta property="og:image:height" content="720">'
              '<meta property="og:image:alt" content="Blender · 科隆大教堂的双塔夜景">'
              '<meta name="twitter:card" content="summary_large_image">')
    fontfiles=list(sorted((P/'fonts').glob('*.woff2')))
    css=[]
    for f in fontfiles:
        copy(f,dest/'fonts'/f.name,a.force)
        css.append('@font-face{font-family:'+f.stem+';src:url("'+sub+'/fonts/'+f.name+'") format("woff2");font-display:swap;font-weight:100 900}')
    if not a.preview and len(fontfiles)!=4:raise ValueError('Missing fonts')
    if fontfiles:copy(P/'fonts'/'NOTICE.txt',dest/'fonts'/'NOTICE.txt',a.force)
    page=page.replace('<!--META-->',meta).replace('__ARCH__',sub).replace('<!--CREST-->',parts)
    page=page.replace('/*FONTS*/','\n'.join(css)).replace('/*STYLE*/',style)
    page=page.replace('/*SOURCE*/',js).replace('/*DATA*/',obj(D))
    result=root/('index.html'if a.online else '打开这里.html')
    tmp=result.with_suffix('.html.new')
    tmp.write_text(page,encoding='utf8')
    tmp.replace(result)
    if a.online:(root/'.nojekyll').write_bytes(b'')
    print(result,len(page.encode()),'bytes,',len(files),'artworks,',len(D['shots']),'shots')
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--media',type=Path)
    cli.add_argument('--registration',type=Path)
    cli.add_argument('--stills',type=Path)
    cli.add_argument('--online',action='store_true')
    cli.add_argument('--local-maps',action='store_true',
                     help='Verify projections against cameras.json alongside the supplied maps. For new builds only.')
    cli.add_argument('--repo',default='g5n-dev/koelner-dom')
    cli.add_argument('--tag',default='v0.8.0')
    cli.add_argument('--force',action='store_true')
    cli.add_argument('--ui',action='store_true',help='Only update the interface and data on an existing build')
    cli.add_argument('--preview',type=Path,help='Folder of draft placeholders for local design tests')
    a=cli.parse_args()
    if a.preview and a.online:raise ValueError('Cannot publish a preview')
    make(a)
if __name__=='__main__':main()
