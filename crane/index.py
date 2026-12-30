"""Inspect a crane frame or write UTF-8 CSV indices. Requires only the standard library.

  python3 crane/index.py 601
  python3 crane/index.py --out build/index --data build/kran/data.json
"""
from pathlib import Path
from math import degrees,tau
import argparse,csv,json
from motion import at,N,RATE,HEIGHT,STONE
from script import SHOTS,CAPTIONS,active
from views import CUES,VIEWS

def frame(f):
    state=at(f)
    i=active(CUES,f)
    return {'帧':f,'时间秒':round(state['t'],6),'入片':int(f<N),
        '镜号':i+1 if f<N else '检查帧','机位':VIEWS[CUES[i][1]][0],
        '镜名':SHOTS[i][1],'吊环中心X米':round(state['q'][0],7),
        '吊环中心Z米':round(state['q'][1],7),'吊点升高米':round(state['q'][1]-at(1)['q'][1],7),
        '向内移动米':round(at(1)['q'][0]-state['q'][0],7),
        '主绳相对铅直线偏角度':round(abs(degrees(state['slope'])),6),
        '主卷筒净转数':round(state['phi']/tau,6),
        '卷入主绳米':round(state['travel'],7),'牵引索缩短米':round(state['pull_in'],7),
        '石块中心X米':round(state['stone'][0],7),'石块中心Z米':round(state['stone'][1],7),
        '石块相对吊环摆角度':round(degrees(state['sway']),7),
        '石块中心高度减半高及垫木标高米':round(state['stone'][1]-HEIGHT/2-STONE,7),
        '字幕':CAPTIONS[active(CAPTIONS,f)][1]if f<N else ''}
def write(path,rows,force):
    if path.exists()and not force:raise FileExistsError(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='')as out:
        table=csv.DictWriter(out,fieldnames=list(rows[0]))
        table.writeheader()
        table.writerows(rows)
    print(path.name,len(rows))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('number',type=int,nargs='?')
    ap.add_argument('--out',type=Path)
    ap.add_argument('--data',type=Path,help='data.json from web/crane/export.py or unpack')
    ap.add_argument('--force',action='store_true')
    a=ap.parse_args()
    if a.number is not None:print(json.dumps(frame(a.number),ensure_ascii=False,indent=2))
    if a.out:
        rows=[frame(j)for j in range(1,N+1)]
        write(a.out/'吊机动作逐帧.csv',rows,a.force)
        if a.data:
            d=json.loads(a.data.read_text(encoding='utf-8'))
            if d['frames']!=N or d['fps']!=RATE or len(d['parts'])!=104:raise ValueError('Wrong model')
            parts=[]
            for p in d['parts']:
                group=d['groups'][p['group']-1]
                parts.append({'编号':p['key'],'编号所在组':group[0],'组名':group[1],'物体名':p['name'],
                    '独立动画':int(p['animated']),'场景01剖开后可见':int(not p['omit']),'顶点':p['points'],
                    '多边形':p['polygons'],'网页完整三角面':p['count']//3,'说明':p['label']})
            write(a.out/'吊机构件.csv',parts,a.force)
            for r,v in zip(rows,d['readings'],strict=True):
                if any(abs(x-y)>.000001 for x,y in zip([r[k]for k in
                        ('吊点升高米','向内移动米','主绳相对铅直线偏角度','主卷筒净转数','牵引索缩短米','石块相对吊环摆角度')],v)):
                    raise ValueError('Measurements differ at frame '+str(r['帧']))
    if a.number is None and not a.out:ap.print_help()
if __name__=='__main__':main()
