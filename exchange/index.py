"""Write the human-readable GLB track sheet and a stable cross-reference.

The #part location in the guide expects the number in the Blender CSV,
not the OBJ number used internally by the guide's renderer.
"""
import csv,json,argparse,struct
from pathlib import Path
P=Path(__file__).resolve().parent
def glb(path):
    with path.open('rb')as f:
        magic,v,total,n,tag=struct.unpack('<4sIII4s',f.read(20))
        assert (magic,v,total,tag)==(b'glTF',2,path.stat().st_size,b'JSON')
        return json.loads(f.read(n))
def read(name):
    with (P.parent/'index'/name).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.reader(f))[1:]
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\r\n').writerows(rows)
def timecode(frame):
    f=frame-1
    return f'{f//1440:02d}:{f//24%60:02d}:{f%24:02d}'
def build(a):
    d=glb(a.dir/'Dom.glb')
    other=glb(a.dir/'Dom_Study.glb')
    assert d['nodes']==other['nodes'] and d['animations']==other['animations']
    chart=[['轨道','节点序号','标记名','工程帧','时间秒','分:秒:帧（24fps）','可见网格物体（去掉摄影地面）','手册页','延伸阅读','导览锚点']]
    for j,anim in enumerate(d['animations']):
        events=anim['extras']['markers']
        table=read('装配与代码.csv' if j else '营建史年表.csv')
        assert len(events)==len(table)
        for m,r in zip(events,table):
            f=m['frame']
            assert f==int(r[7 if j else 4])
            if j==0:assert m['objects']==int(r[16])-1
            chart.append([anim['name'],r[0],m['name'],f,round(m['seconds'],7),timecode(f),m['objects'],
                        r[12 if j else 13],r[13 if j else 14],('#step/'+r[0]) if j else('#year/'+r[2])])
    write(a.dir/'时间标记.csv',chart)
    cross=[['构件索引号','GLB 节点（从 0 起）','GLB 网格（从 0 起）','Blender 名称','图层','模型年代（起含止不含）',
        '场景 01 帧段','场景 02 工序','装配就位帧','精雕版网格数据名','互动导览锚点','同机位镜号（按所占图面递减）']]
    db=json.loads((a.registration/'picking.json').read_text('utf-8'))
    vis={}
    for key,shot in db['maps'].items():
        for id,count in shot['top']:vis.setdefault(id,[]).append((count,key))
    for n,obj in enumerate(d['nodes']):
        if 'mesh'not in obj:continue
        e=obj['extras'];k=e['id'];o=db['objects'][k]
        assert o['n']==e['label']and o['g']==e['group']
        visible=', '.join(q[1]for q in sorted(vis.get(k,[]),key=lambda q:-q[0]))
        cross.append([f'G{k:04}',n,obj['mesh'],obj['name'],e['group'],e['periods'],e['historyFrames'],
            e.get('assemblyStep',''),e.get('seatedFrame',''),d['meshes'][obj['mesh']]['name'],'#part/'+str(k),visible])
    assert len(cross)==1992 and len(chart)==75
    write(a.dir/'构件对照.csv',cross)
    print(len(cross)-1,'parts,',sum(bool(r[-1])for r in cross[1:]),'with related stills,',len(chart)-1,'markers')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('dir',type=Path)
    ap.add_argument('registration',type=Path,help='Contains picking.json from the offline film atlas')
    build(ap.parse_args())
