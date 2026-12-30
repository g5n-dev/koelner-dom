#!/usr/bin/env python3
"""Repack the local edition into release assets. Reads final files only. Does not publish.

    python3 tools/bundle.py --source downloads --out build/release
    python3 tools/bundle.py master index --source downloads --out build/subset
    python3 tools/download.py all --out build/test --manifest build/release/release.json --from-dir build/release

ZIP entries use UTF-8, a fixed timestamp and forward slashes. Individual file
digests are independent of the zlib version used to package the release.
"""
import argparse, json, shutil, tempfile, zipfile
from pathlib import Path
import download as dl

# id, display title, GitHub basename, files and directories relative to the offline edition
PACKS = [
    ('base','标准工程 · Standard','Koelner_Dom.blend',['Koelner_Dom.blend']),
    ('master','精雕工程 · Master','Koelner_Dom_Master.blend',['Koelner_Dom_Master.blend']),
    ('navigator','Blender 侧栏 · Navigator',dl.NAVIGATOR,[dl.NAVIGATOR]),
    ('preview','营建史前 42 镜 · History preview','Koelner_Dom_History_Preview.mp4',['科隆大教堂_营建史_前42镜.mp4']),
    ('timeline','营建年表 · Chronicle','Koelner_Dom_Chronicle.zip',['年表图版','科隆大教堂_营建年表.webp']),
    ('A','分步装配 · Assembly','Koelner_Dom_Assembly.mp4',['科隆大教堂_分步装配.mp4']),
    ('crane','南塔吊机 · A lift on the south tower','Koelner_Dom_Crane.zip',
        ['Koelner_Dom_Kran.blend','科隆大教堂_南塔吊运.mp4','科隆大教堂_南塔吊机.html']),
    ('handbook','营建史与建模手册 · Handbook','Koelner_Dom_Handbook.pdf',['科隆大教堂_营建史与建模手册.pdf']),
    ('atlas','建筑图集 · Atlas','Koelner_Dom_Atlas.pdf',['科隆大教堂_建筑图集_A2.pdf']),
    ('archive','离线首页、阅览室与镜头档案 · Portal & reading room','Koelner_Dom_Archive.zip',
        ['打开这里.html','镜头档案','阅览室','请先阅读.txt','README.txt','LIESMICH.txt','授权说明']),
    ('guide','互动导览 · 3D reader','Koelner_Dom_Guide.zip',['科隆大教堂_互动导览.html']),
    ('figures','柱像图鉴 · Choir sculptures','Koelner_Dom_Choir.zip',['科隆大教堂_柱像图鉴.html']),
    ('panorama','时光全景 · Panoramas','Koelner_Dom_Panorama.zip',['科隆大教堂_时光全景.html','全景数据']),
    ('cad','矢量图纸 · Drawings','Koelner_Dom_Drawings.zip',['矢量图纸']),
    ('plates','建筑及雕塑选图 · Stills','Koelner_Dom_Stills.zip',['建筑图像','精雕选图']),
    ('index','重建与索引 · Scripts & indexes','Koelner_Dom_Index.zip',['重建与索引']),
    ('study','轻量动态模型 · Compact GLB','Koelner_Dom_Study.glb',['通用模型/Dom_Study.glb']),
    ('models','通用模型 · glTF 2.0','Koelner_Dom_glTF.zip',
        ['通用模型/Dom.glb','通用模型/Kran.glb','通用模型/Kran_Open.glb',
         '通用模型/README.txt','通用模型/时间标记.csv','通用模型/构件对照.csv'])
]
NEEDS={}
EXT={'.js','.json','.psv','.vtt','.txt','.py','.md','.svg','.dxf','.csv','.ttf',
     '.glb','.srt','.html','.webp','.woff2','.png','.blend','.pdf','.mp4','.jpg'}
def members(src, groups):
    paths = []
    for name in groups:
        path=dl.unique_path(src,name)
        if not path.exists(): raise FileNotFoundError(path)
        group=[]
        for p in (path.rglob('*') if path.is_dir() else [path]):
            if p.name in ('.DS_Store','Thumbs.db'): continue
            if p.is_symlink() or p.name.startswith('.') or p.name=='__pycache__':
                raise ValueError('Unexpected item '+str(p))
            if p.is_dir(): continue
            if not p.is_file() or (p.suffix.lower() not in EXT and p!=src/dl.NAVIGATOR) or p.stat().st_size==0:
                raise ValueError('Unexpected file '+str(p))
            key=dl.nfc(p.relative_to(src).as_posix())
            dl.unique_path(src,key)
            group.append((key,p))
        if not group: raise ValueError('Empty '+name)
        paths.extend(group)
    return sorted(paths)

def writezip(items, dst):
    with zipfile.ZipFile(dst,'w',allowZip64=True) as z:
        for key,p in items:
            info=zipfile.ZipInfo(key, date_time=(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            info.file_size=p.stat().st_size
            if p.suffix not in {'.png','.jpg','.webp','.mp4','.woff2','.blend'}:
                info.compress_type=zipfile.ZIP_DEFLATED
            with p.open('rb') as stream, z.open(info,mode='w') as dest:
                shutil.copyfileobj(stream,dest,length=dl.BUFSIZE)
def save(item, root, out, force=False):
    k,title,name,groups=item
    paths=members(root,groups)
    dest=out/name
    stamp=[[p,f.stat().st_size,dl.sha(f)]for p,f in paths]
    if dest.exists() and not force: raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=out) as t:
        part=Path(t)/name
        if name.endswith('.zip') and name!=dl.NAVIGATOR: writezip(paths,part)
        else:
            if len(paths)!=1: raise ValueError(name)
            shutil.copyfile(paths[0][1],part)
        size=part.stat().st_size
        if size>=2**31: raise ValueError('Asset size limit '+name)
        part.replace(dest)
    dl.info(k, name, len(paths), size)
    return dict(title=title,asset=name,bytes=size,sha256=dl.sha(dest),files=stamp,requires=NEEDS.get(k,[]))
def publish_index(out,items):
    db=dict(format=1,repo=dl.REPO,version=dl.RELEASE,items=items)
    path=out/'release.json'
    path.write_text(json.dumps(db,ensure_ascii=False,indent=1)+'\n',encoding='utf-8',newline='\n')
    dl.load(path)
    helper=out/'download.py'
    shutil.copyfile(dl.HERE/'download.py',helper)
    lines=[item['sha256']+'  '+item['asset'] for item in items.values()]
    lines.extend(dl.sha(p)+'  '+p.name for p in (helper,path))
    (out/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='ascii',newline='\n')
    dl.info('Catalog',len(items),'items ·',sum(d['bytes']for d in items.values()),'bytes')
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('packages',nargs='*',help='Subset to create, default all')
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--extend',action='store_true',help='Keep existing catalog entries after rechecking their asset bytes')
    ap.add_argument('--force',action='store_true',help='Replace selected bundles')
    a=ap.parse_args()
    root,out=a.source.resolve(),a.out.resolve()
    if root==out or out.is_relative_to(root): raise ValueError('Use a separate output directory')
    out.mkdir(parents=True,exist_ok=True)
    entries=dl.load(out/'release.json') if a.extend else {}
    table={row[0]:{'requires':NEEDS.get(row[0],[])}for row in PACKS}
    keys=dl.select(table,a.packages or ['all'])
    result={}
    for item in PACKS:
        k=item[0]
        if k in keys and (k not in entries or k in a.packages or not a.packages):
            result[k]=save(item,root,out,a.force)
        elif k in entries:
            prior=entries[k]
            if not dl.ok(out/prior['asset'],prior['bytes'],prior['sha256']):
                raise ValueError('Asset changed '+k)
            result[k]=prior
    publish_index(out,result)
if __name__=='__main__': main()
