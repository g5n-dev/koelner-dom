#!/usr/bin/env python3
"""Produce the paired study pictures and small contact sheets using cwebp (libwebp).

The 1600 × 900 native render and projection map must share a pixel grid.
Only actual full-size rendered frames are accepted. Use --partial to prepare
the available pairs during a long render. Incomplete sets cannot be published.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,struct,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'film'))
from frame import Reels, read_json
def png(path,size):
    with path.open('rb')as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':raise ValueError(path)
        f.seek(16)
        if struct.unpack('>II',f.read(8))!=size:raise ValueError(path)
        f.seek(-8,2)
        if f.read(4)!=b'IEND':raise ValueError(path)
def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def convert(f,out,size,q):
    tmp=out.with_suffix('.webp.new')
    subprocess.run(['cwebp','-quiet','-m','5','-q',str(q),'-sharp_yuv',f,'-resize',str(size),'0','-o',tmp],check=True)
    tmp.replace(out)
def run(a):
    cams=read_json(a.registration/'cameras.json')
    if len(cams)!=83:raise ValueError('Need 83 camera records')
    folders={'H':a.history,'A':a.assembly}
    meta=a.out/'stills.json'
    records=read_json(meta)if meta.is_file()else {}
    for folder in ['clay','color','thumb']:(a.out/folder).mkdir(exist_ok=True,parents=True)
    for k,c in sorted(cams.items()):
        if k in a.skip:
            if not a.partial:raise ValueError('Use --partial with --skip')
            continue
        reg=a.studies/(k+'.json')
        if not reg.exists()and a.partial:continue
        match=read_json(reg)
        if any(match[v]!=c[v]for v in ('frame','camera','camera_to_world','projection','width','height')):
            raise ValueError('Mismatched camera '+k)
        art=a.studies/(k+'.png')
        color=folders[k[0]]/('%06d.png'%(c['frame']-1))
        if not color.is_file()and a.partial:continue
        png(art,(1600,900));png(color,(2560,1440))
        sources=[hashfile(x)for x in (color,art)]
        imgs=[a.out/u/(k+'.webp')for u in ['color','clay','thumb']]
        if not a.force and k in records and sources==records[k]['source']and all(e.is_file()for e in imgs):
            if records[k]['images']==[hashfile(x)for x in imgs]:continue
        for im,src,w,quality in zip(imgs,[color,art,color],[1600,1600,336],[91,88,81]):
            convert(src,im,w,quality)
        records[k]={'frame':c['frame'],'source':sources,'images':[hashfile(x)for x in imgs]}
        meta.write_text(json.dumps(records,sort_keys=True,indent=2)+'\n',encoding='utf8')
        print(k,c['frame'],sum(i.stat().st_size for i in imgs),'bytes',flush=True)
    print(len(records),'of',len(cams),'pairs')
    if not a.partial and sorted(records)!=sorted(cams):raise ValueError('Incomplete')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['history','assembly','studies','registration','out']:cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--partial',action='store_true')
    cli.add_argument('--skip',nargs='*',default=[])
    cli.add_argument('--force',action='store_true')
    run(cli.parse_args())
