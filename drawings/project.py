"""Orthographic line extraction for the standard project. All coordinates are metres.
The input is the same little-endian mesh export as web/guide/export.py.
"""
from pathlib import Path
import argparse,csv,json,math,os,subprocess,sys,time

HERE=Path(__file__).resolve().parent
INDEX=HERE.parents[0]/'index'
def csvrows(stem):
    with (INDEX/(stem+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))
def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def read(path):return json.loads(path.read_text(encoding='utf8'))
AXES={'P':(1,2,3),'W':(-2,3,-1),'E':(2,3,1),'S':(1,3,-2),'N':(-1,3,2)}
# Plane axes point right and up. Third axis points *toward* the observer.
VIEWS={}
def view(i,title,sub,scene,axis,bounds,scale,page,area='',year=None):
    key=f'V{i:02}'
    VIEWS[key]=dict(key=key,zh=title,de=sub,scene=scene,axis=axis,bounds=bounds,denom=scale,
                    page=page,area=area,year=year)
PLAN=(-1.8,-44.5,146.38,44.5)
WEST=(-44.5,-1.6,44.5,158.8)
SOUTH=(-1.8,-1.6,146.38,158.8)
view(1,'地坪与柱网','Grundriss',4,'P',PLAN,200,3)
view(2,'屋脊与排水','Dachaufsicht',0,'P',PLAN,200,4)
view(3,'西立面','Westansicht',0,'W',WEST,225,5)
view(4,'东端','Ostansicht',0,'E',WEST,225,5)
view(5,'南立面','Südansicht',0,'S',SOUTH,300,6)
view(6,'北立面','Nordansicht',0,'N',(-146.38,-1.6,1.8,158.8),300,7)
view(7,'从西门到后殿','Längsschnitt',3,'S',SOUTH,300,8)
view(8,'长堂横断面','Langhaus',12,'W',(-29.5,-1,29.5,63.5),125,10,'T1')
view(9,'交叉部与横厅','Vierung und Querhaus',12,'W',(-44.5,-1,44.5,110.5),175,10,'T2')
view(10,'双塔横断面','Westtürme',12,'W',(-32,-1,32,158.5),225,11,'T3')
view(11,'南塔钟室与梯','Glockenstube',12,'S',(0,47,30,96),75,11,'T4')
view(12,'塔内石螺梯','Wendeltreppe',12,'S',(6.8,43.2,11.4,53.8),15,11,'T5')
view(13,'东段木屋架','Hölzernes Chordach',13,'S',(86,44.5,128,61.5),60,14,'R05')
view(14,'东段铁屋架','Eisendach über dem Chor',13,'S',(86,44.5,128,61.5),60,14,'R06')
view(15,'交叉塔的铁骨','Tragwerk des Dachreiters',13,'S',(71,44,87.4,110),100,15,'R08')
view(16,'交叉塔与天使','Dachreiter mit Engeln',13,'S',(71,44,87.4,110),100,16,'R12')
for j,(yr,zh,de,p) in enumerate([
    (1164,'旧堂与三王圣物','Der Alte Dom',19),
    (1322,'东端祝圣','Die Weihe des Chores',20),
    (1525,'未完工的长堂','Der unvollendete Dom',21),
    (1842,'再次奠基','Der Weiterbau beginnt',22),
    (1863,'连通东西两端','Öffnung des Langhauses',22),
    (1876,'西塔脚手架','Baugerüste am Westbau',22),
    (1880,'双塔落成','Die Vollendung',22),
    (1945,'战后的缺口','Nach dem Krieg',23)
],17):
    view(j,zh,de,1,'S',SOUTH,300,p,year=yr)

def intervals():
    result={}
    for ob in csvrows('构件索引'):
        seq=[tuple(map(int,p.strip().split('–')))for p in ob['历史可见帧（含首尾）'].split('/')]
        result[ob['01与07历史对象']]=seq
    return result

def make(meta,db,root,factor,angle):
    key=meta['key']
    scene=meta['scene']
    row=dict(meta)
    axes=AXES[meta['axis']]
    x,y,r,t=meta['bounds']
    area=meta['area']
    # Raster density is specified per printed millimetre. Sampling never snaps the line endpoints.
    den=meta['denom']
    ppm=1000*factor/den
    if ppm*max(r-x,t-y)>16384:ppm=16384/max(r-x,t-y)
    w,h=math.ceil((r-x)*ppm)+1,math.ceil((t-y)*ppm)+1
    if min(w,h)<10:raise ValueError('Too few samples')
    shortest=.078*den*.001
    section=next(i for i,m in enumerate(db['materials'])if '剖切面'in m['name'])
    objs=[];cmd=[]
    if meta['year']:
        target=next(c for c in csvrows('营建史年表')if c['模型年份']==str(meta['year']))
        frame=int(target['场景01和07标记帧'])
        row.update(frame=frame,book=int(target['手册页']),when=target['叙事时间'],note=target['复原范围'])
        present=intervals()
    for i,m in enumerate(db['scenes'][str(scene)]):
        if m['group'].startswith('00'):continue
        if scene==1 and not any(a<=frame<=b for a,b in present[m['name']]):continue
        if area and area not in m['plate'].split():continue
        a=m['m']
        tf=[(1 if n>0 else -1)*a[(abs(n)-1)*4+d]for n in axes for d in range(4)]
        cmd.append(' '.join(map(str,[m['i'],len(objs),*tf])))
        objs.append([m['name'],m['group'],m['i'],i,m.get('source','')])
    if not objs:raise ValueError(key)
    row.update(sample=[w,h,ppm],threshold=angle,minimum=shortest,projection=axes,items=objs)
    header=' '.join(map(str,[w,h,ppm,x,y,shortest,angle,section,len(cmd)]))
    viewfile=root/(key+'.view')
    viewfile.write_text(header+'\n'+'\n'.join(cmd)+'\n',encoding='ascii')
    save(root/(key+'.json'),row)
    print(key,meta['zh'],len(objs),'objects',w,h,'samples',flush=True)
    return viewfile

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--geo',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--bin',type=Path,required=True,help='Pass the compiled visibility executable')
    ap.add_argument('--samples',type=float,default=15,help='Occlusion samples per millimetre of paper')
    ap.add_argument('--angle',type=float,default=38,help='Minimum crease in degrees')
    ap.add_argument('--force',action='store_true')
    ap.add_argument('keys',nargs='*')
    args=ap.parse_args()
    if sys.byteorder!='little' or not 0<args.samples<=128 or not 0<=args.angle<=90:raise ValueError('Check platform and settings')
    args.out.mkdir(parents=True,exist_ok=True)
    db=read(args.geo/'base.json')
    for k in args.keys or VIEWS:
        info=VIEWS[k]
        dest=args.out/(k+'.seg')
        if dest.is_file() and not args.force:
            print('Keeping',dest,'(use --force to reproject)');continue
        src=make(info,db,args.out,args.samples,args.angle)
        tmp=dest.with_suffix('.new')
        subprocess.run([str(args.bin.resolve()),str(args.geo.resolve()),str(src),str(tmp)],check=True)
        if tmp.stat().st_size<40 or tmp.stat().st_size%40:raise ValueError('Invalid segment file')
        tmp.replace(dest)
if __name__=='__main__':main()
