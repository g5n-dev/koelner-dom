"""Deterministically weld exact drawing segments to 0.1 mm on the model.
No curve fitting or tracing. Coincident edges keep the strongest line style.
Each path stays in one Blender object and one line class.
"""
import argparse,itertools,math,struct,time,zlib,json
from collections import defaultdict
from pathlib import Path
from project import read,VIEWS
UNITS=10000
FAMILY=['底座与铺地','遗址与旧堂','工地与年代构件','基台与柱网','侧廊与环廊','东端礼拜堂','中殿与高窗','肋架与拱壳','双层飞扶壁','南北横厅','屋架与铅屋面','中央交叉塔','西面三门','南北塔下层','方塔与八角层','镂空塔盔','室内陈设']
CLASSES=['','CUT','PROFILE','CREASE','MATERIAL']
def connect(lines):
    """Stop at branches, remove collinear intermediate points, keep rings closed."""
    adj=defaultdict(list)
    for a,b in lines:
        adj[a].append(b)
        adj[b].append(a)
    used=set()
    def walk(start,prev):
        out=[*start,*prev]
        a,b=start,prev
        while True:
            used.add((min(a,b),max(a,b)))
            if len(adj[b])!=2 or b==start:break
            v,w=adj[b]
            c=w if v==a else v
            p,q=out[-4],out[-3]
            if (b[0]-p)*(c[1]-b[1])==(b[1]-q)*(c[0]-b[0]) and (b[0]-p)*(c[0]-b[0])+(b[1]-q)*(c[1]-b[1])>0:del out[-2:]
            out.extend(c)
            a,b=b,c
        return out
    for p,ns in adj.items():
        if len(ns)!=2:
            for q in ns:
                if (min(p,q),max(p,q))not in used:yield walk(p,q)
    for p,q in lines:
        if (p,q)not in used:yield walk(p,q)
    assert len(used)==len(lines)
def pack(data):
    return zlib.compress(json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8'),6)
def unpack(path):return json.loads(zlib.decompress(path.read_bytes()))
def convert(src,key,out):
    info=read(src/(key+'.json'))
    meta=info.pop('items')
    parts=[];count=[0]*5;total=0
    records=struct.iter_unpack('<2I4d',(src/(key+'.seg')).read_bytes())
    for i,rows in itertools.groupby(records,key=lambda u:u[0]):
        edges={}
        for _,kind,x,y,u,v in rows:
            a,b=(round(x*UNITS),round(y*UNITS)),(round(u*UNITS),round(v*UNITS))
            if a==b:continue
            if a>b:a,b=b,a
            edges[a,b]=min(kind,edges.get((a,b),5))
            total+=1
        batches=[[] for _ in range(5)]
        for pair,kind in edges.items():batches[kind].append(pair)
        types=[]
        for kind in [4,3,2,1]:
            if not batches[kind]:continue
            paths=list(connect(batches[kind]))
            count[kind]+=sum(len(p)//2-1 for p in paths)
            types.append([kind,paths])
        if types:
            item=meta[i]
            group=int(item[1].split('/')[0])
            assert 0<group<len(FAMILY)
            parts.append([i,group,*item,types])
    assert len(set(p[0]for p in parts))==len(parts)>0
    info.update(units=UNITS,classes=CLASSES,families=FAMILY,parts=parts,counts=count,raw=total,
                paths=sum(len(paths) for item in parts for _,paths in item[-1]))
    dest=out/(key+'.bin')
    tmp=dest.with_suffix('.new')
    tmp.write_bytes(pack(info))
    tmp.replace(dest)
    print(key,'objects',len(parts),'segments',sum(count),'of',total,'paths',info['paths'],'bytes',dest.stat().st_size,flush=True)
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input',required=True,type=Path)
    cli.add_argument('--out',required=True,type=Path)
    cli.add_argument('--force',action='store_true')
    cli.add_argument('--available',action='store_true')
    cli.add_argument('keys',nargs='*')
    a=cli.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for k in a.keys or VIEWS:
        f=a.input/(k+'.seg')
        if a.available and not f.is_file():continue
        dest=a.out/(k+'.bin')
        if not a.force and dest.is_file()and dest.stat().st_mtime>=max(f.stat().st_mtime,Path(__file__).stat().st_mtime):continue
        convert(a.input,k,a.out)
if __name__=='__main__':main()

