#!/usr/bin/env python3
"""Edit the reader or repack its source media. Only the Python standard library is needed.

unpack reads non-executable data sections. No JavaScript from the supplied file is run.
build uses only the HTML, styles, scripts and fonts beside this file.
"""
from pathlib import Path
import argparse,csv
import base64,shutil
import json
import re

P=Path(__file__).resolve().parent
def read(f):
    return f.read_text(encoding='utf8')
def pack(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def b64(f):
    return base64.b64encode(f.read_bytes()).decode('ascii')
def section(name,text):
    if '</script' in text.lower():
        raise ValueError('Invalid data section '+name)
    return '<script type="application/octet-stream" id="'+name+'">'+text+'</script>\n'
def unpack(src,dest):
    dest.mkdir(parents=True,exist_ok=True)
    if next(dest.iterdir(),None):
        raise FileExistsError(dest)
    doc=read(src)
    token='<script type="application/octet-stream" id="'
    n=0
    for block in doc.split(token)[1:]:
        k,data=block.split('">',1)
        data,end=data.split('</script>',1)
        if not re.fullmatch('[a-zA-Z0-9_-]+',k):
            raise ValueError('Invalid section')
        if k=='database':
            out=dest/'database.json'
            json.loads(data)
            val=data.encode('utf8')
        elif k=='licenses':
            out=dest/'licenses.txt'
            val=data.encode('utf8')
        elif k in {'geomd','geomq','geomf'}:
            out=dest/(k[4]+'.gz')
            val=base64.b64decode(data,validate=True)
        elif k.startswith('pic')or k.startswith('glass'):
            out=dest/(k+'.webp')
            val=base64.b64decode(data,validate=True)
        else:
            raise ValueError(k)
        with out.open('xb')as f:f.write(val)
        n+=1
    if n<11:raise ValueError('No complete source archive found')
    print(n,'sections extracted')

def build(src,dest,geo,online=False,force=False):
    if dest.suffix!='.html' or (dest.exists()and not force):raise FileExistsError(dest)
    db=json.loads(read(src/'database.json'))
    # The geometry pack order differs from the construction register. Use
    # its exact, unique Blender name to add a stable external identifier.
    with (P.parents[1]/'index'/'构件索引.csv').open(encoding='utf-8-sig',newline='')as f:
        idx=csv.reader(f)
        next(idx)
        numbers={r[0]:n for n,r in enumerate(idx,1)}
    for i in db['sids']['1'] if isinstance(db['sids'],dict) else db['sids'][1]:
        obj=db['objects'][i]
        obj['gid']=numbers[obj['n']]
    if {v['gid']for v in db['objects'] if v and 'gid'in v}!=set(range(2,1993)):
        raise ValueError('Expected 1991 displayed parts')
    if geo:
        meshes=json.loads(read(geo/'geo'/'base.json'))['meshes']
        if [(v['name'],v['nv'],v['nt'])for v in meshes]!=[(v['name'],v['nv'],v['nt'])for v in db['mesh']]:
            raise ValueError('This database and mesh order differ. Check the source Blender file.')
        geo=geo/'interact'
    else:geo=src
    fonts=''.join('@font-face{font-family:'+name+';font-display:swap;src:url(data:font/woff2;base64,'+b64(P/'fonts'/(name+'.woff2'))+') format("woff2")}'for name in ('KDGara','KDMono','KDSong'))
    before,after=read(P/'app.html').replace('/*FONTS*/',fonts).replace('/*STYLE*/',read(P/'main.css')).split('<!--RAW-->')
    dest.parent.mkdir(exist_ok=True,parents=True)
    if online:
        bundle=dest.parent/'assets'
        bundle.mkdir(parents=True,exist_ok=True)
        db['web']=True
        db['pictures']=sorted(f.stem for f in src.glob('pic*.webp'))
        if len(db['pictures'])!=267:raise ValueError('Expected the complete 267-picture guide')
    tmp=dest.with_suffix('.html.new')
    with tmp.open('w',encoding='utf8',newline='\n')as f:
        f.write(before)
        f.write(section('database',pack(db)))
        for i in range(5):
            k='glass'+str(i)
            if online:shutil.copy2(src/(k+'.webp'),bundle/(k+'.webp'))
            else:f.write(section(k,b64(src/(k+'.webp'))))
        for k in 'dqf':
            if online:shutil.copy2(geo/(k+'.gz'),bundle/(k+'.bin'))
            else:f.write(section('geom'+k,b64(geo/(k+'.gz'))))
        f.write(section('licenses',read(src/'licenses.txt')))
        for im in sorted(src.glob('pic*.webp')):
            if not re.fullmatch('pic[a-zA-Z0-9_-]+',im.stem):raise ValueError(im)
            if online:shutil.copy2(im,bundle/im.name)
            else:f.write(section(im.stem,b64(im)))
        f.write('<script>\n"use strict";\nconst D=JSON.parse(document.getElementById("database").textContent);\n')
        f.write(read(P/'renderer.js'))
        f.write('\n</script>')
        f.write('<script>\n"use strict";\n'+read(P/'content.js')+'\n'+read(P/'app.js')+'\n</script>')
        f.write(after)
    tmp.replace(dest)
    print(dest.name,dest.stat().st_size,'bytes')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('op',choices=['unpack','build'])
    cli.add_argument('src',type=Path)
    cli.add_argument('dest',type=Path)
    cli.add_argument('--geometry',type=Path,help='Optional working directory with geo/base.json and interact/{d,q,f}.gz')
    cli.add_argument('--online',action='store_true',help='Write pictures and geometry separately, loaded as needed')
    cli.add_argument('--force',action='store_true',help='Replace an existing HTML destination')
    opt=cli.parse_args()
    if opt.op=='unpack':unpack(opt.src,opt.dest)
    else:build(opt.src,opt.dest,opt.geometry,opt.online,opt.force)
