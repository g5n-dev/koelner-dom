"""Package the registered camera studies. Needs NumPy and the adjacent index/ folder.

The stored maps are zlib streams containing five planes of 8-bit horizontal
differences. The ID and material are exact integers. Camera depth is log2 encoded.
The stage floor, including empty sky in Blender's viewport rays, is excluded.
"""
from pathlib import Path
import argparse
import base64
import csv
import hashlib
import json
import math
import sys
import zlib
import numpy as np
from frame import read_json, Reels, IDX, edition, sample, sample_pose, timecode
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--standard',type=Path)
cli.add_argument('--master',type=Path)
cli.add_argument('--studies',type=Path,help='Optional study.py output folder with matching manifests')
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--complete',action='store_true',help='Require the complete set of 83 paired views')
opt=cli.parse_args()
assert __debug__
out=opt.out
asset=out/'maps'
asset.mkdir(exist_ok=True,parents=True)
F=Reels()
tags=('queries','both_building','same_object','same_material','sky','misses','non_ground_queries','hit_depth_rel_max')
def files(name):
    with (IDX/name).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.reader(f))[1:]
def digest(data):return hashlib.sha256(data).hexdigest()
def dump(dest,what,pretty=False):
    text=json.dumps(what,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))
    (out/dest).write_text(text+'\n',encoding='utf-8')
entries=[None]
names={}
ordinary=files('构件索引.csv')
rich=files('构件索引_精雕版.csv')
assert len(ordinary)==len(rich)==1992
for a,b in zip(ordinary,rich):
    assert a[:10]==b[:10]
    name=a[0]
    box=[float(v) for v in a[17:23]]
    item={'n':name,'g':a[1],'t':a[2],'f':a[3],'k':int(a[6] or '0'),'at':int(a[8] or '0'),
          'm':a[10],'p':int(a[13]),'v':int(a[12]),'box':box}
    if a[10]!=b[10]:
        item['rich']={'m':b[10],'p':int(b[13]),'v':int(b[12]),'box':list(map(float,b[17:23]))}
    assert name not in names
    names[name]=len(entries)
    entries.append(item)
def item_id(data,d):
    label,mi,sc,raw,cat=d
    mesh,verts,faces,tris,_=data['meshes'][mi]
    name=raw[3:]if sc in ('05','02') else raw
    if name not in names:
        assert sc in ('06','09'),(raw,cat,sc)
        names[name]=len(entries)
        entries.append({'n':name,'g':cat or ('06/图纸室' if sc=='06'else'09/放样辅助线'),
             'k':0,'at':0,'f':'','t':'1814–1816' if sc=='06'else'装配演示',
             'm':mesh,'v':verts,'p':faces,'sc':sc})
    z=entries[names[name]]
    v=z.get('rich',z)if data['edition']=='master'else z
    assert (v['m'],v['p'],v['v'])==(mesh,faces,verts),(raw,mesh,v)
    return names[name]
def verify(src,code,d,data,pack_list,ids,floor):
    w=data['width'];h=data['height']
    # Compare our projected triangles to independent Blender ray queries.
    x,y,ob,ma,z=np.asarray(d['test'],dtype=float).T
    x=x.astype(int);y=y.astype(int)
    mat=pack_list[2,y,x]
    depth=np.exp2((pack_list[3,y,x]*256.+pack_list[4,y,x])/3072.-7.)
    r=ids[y,x]
    cast=ob.astype(int)
    for j in floor:
        cast[cast==j]=0
    correct=(cast>0)&(r>0)
    sky=(cast==0)&(r==0)
    union=(cast>0)|(r>0)
    delta=np.abs(depth[correct]/z[correct]-1.)
    val=[len(x),int(correct.sum()),int(((r==cast)&correct).sum()),int(((mat==ma)&correct).sum()),
         int(sky.sum()),int((~correct&~sky).sum()),int(union.sum()),float(delta.max())if len(delta)else 0.]
    return dict(zip(tags,val))
def pack(src,code,d,data,objects):
    k=code[0];j=int(code[1:])
    q=F.shots[k][j-1];f=d['frame']
    assert edition(k,j)==data['edition'] and sample(k,q)==f
    target=sample_pose(q,f)
    assert target[1]==d['source'] and abs(target[0][6]-d['lens_mm'])<.00001
    w=data['width'];h=data['height']
    if opt.studies:
        a=read_json(opt.studies/(code+'.json'))
        for t in ('id','camera','frame','camera_to_world','projection','lens_mm'):
            assert d[t]==a[t],(code,t)
        assert [a['width'],a['height']]==[w,h]
        assert a['enabled_mesh_objects']==len(d['enabled'])
    origin=src/'maps'/(code+'.raw')
    raw=origin.read_bytes()
    pixels=np.frombuffer(raw,np.uint8).copy().reshape(5,h,w)
    ids=pixels[0].astype(np.uint16)+pixels[1].astype(np.uint16)*256
    enabled=[0]+[objects[m]for m in d['enabled']]
    assert ids.max()<len(enabled) and pixels[2].max()<len(data['materials'])
    floors=[i for i,x in enumerate(enabled)if i and '摄影地面'in entries[x]['n']]
    assert len(floors)<=1
    for i in floors:
        ix=ids==i
        pixels[:,ix]=0
        ids[ix]=0
    audit=verify(src,code,d,data,pixels,ids,floors)
    # One row per object with at least one visible pixel. A deep zoom is not a substitute for the mesh.
    amounts=np.bincount(ids.ravel(),minlength=len(enabled))
    visible=[int(i)for i in np.argsort(-amounts,kind='stable')if i and amounts[i]]
    positions=[enabled[i]for i in visible]
    assert len(visible)==len(set(positions))
    top=[[enabled[i],int(amounts[i])] for i in visible]
    cp={k:v for k,v in d.items()if k not in ('test','enabled')}
    cp.update({'edition':data['edition'],'width':w,'height':h,'timecode':timecode(f),
        'enabled_mesh_objects':len(enabled)-1,'visible_objects':len(visible),
        'model_pixels':int(amounts[1:].sum()),'sha256_raw':digest(raw)})
    # Some engines honour visible-camera flags differently for the catch plane.
    # Discard its pixels in all maps. Store the original slot to component mapping.
    pixels[:,: ,1:]-=pixels[:,: ,:-1]
    z=zlib.compress(pixels.tobytes(),6)
    decoded=np.frombuffer(zlib.decompress(z),np.uint8).reshape(5,h,w)
    proof=np.cumsum(decoded[:2],dtype=np.uint8,axis=-1)
    assert np.array_equal(proof[0]+256.*proof[1],ids)
    cp['sha256_zlib']=digest(z)
    cp['map_bytes']=len(z)
    attach='KDRegister("'+code+'","'+base64.b64encode(z).decode('ascii')+'");\n'
    (asset/(code+'.js')).write_text(attach,encoding='ascii')
    print(code,len(visible),'visible',len(z),'bytes',audit['same_object'],'/',audit['both_building'],flush=True)
    return cp,audit,{'r':enabled,'top':top}
cameras={}
quality={'blender':{},'views':{}}
panel={'objects':entries,'materials':{},'maps':{}}
for mode in ('standard','master'):
    src=getattr(opt,mode)
    if not src:continue
    data=read_json(src/'register.json')
    assert mode==data['edition']
    quality['blender'][mode]={k:data[k]for k in ('frame_checks','shot_checks','max_error')}
    panel['materials'][mode]=data['materials']
    objects=[item_id(data,ob)for ob in data['objects']]
    for name,d in data['registration'].items():
        assert name not in cameras
        reg,validation,touch=pack(src,name,d,data,objects)
        cameras[name]=reg
        quality['views'][name]=validation
        panel['maps'][name]=touch
if opt.complete:
    assert len(cameras)==83 and sum(c['frame_checks']for c in quality['blender'].values())==8808
    assert len(entries)==1992+34+1
quality['summary']={t:(max if t.endswith('_max')else sum)(a[t]for a in quality['views'].values())for t in tags}
dump('picking.json',panel)
dump('cameras.json',dict(sorted(cameras.items())),True)
dump('quality.json',quality,True)
print(len(cameras),'pairs',sum(c['map_bytes']for c in cameras.values()),'bytes',quality['summary'])

