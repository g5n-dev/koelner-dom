#!/usr/bin/env python3
"""Find a camera, building state and reference from a film frame. No Blender dependency.

python3 film/frame.py 01:37:08           # history at MM:SS:FF (F starts at zero)
python3 film/frame.py A 1713              # assembly frame, numbered from 1
python3 film/frame.py H16                 # a registered camera study
python3 film/frame.py A 00:22:08 --json
python3 film/frame.py H20 --find 吊机
python3 film/frame.py --verify
"""
from pathlib import Path
import sys, csv, json, math, re, argparse

P = Path(__file__).resolve().parent
ROOT = P.parent
IDX = ROOT / 'index'
FPS = 24
MAX = {'H':6120, 'A':2688}
FILM = {'H':'营建史', 'A':'分步装配'}
SCENE = {'H':'08', 'A':'09'}
MASTER = {14,15,16,*range(33,47)}
def read_csv(name):
    with (IDX/(name+'.csv')).open('r',encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))
def read_json(name):
    return json.loads(name.read_text(encoding='utf-8'))
def timecode(f):
    if f<1:raise ValueError('Frames start at 1')
    i=f-1
    return f'{i//1440:02}:{i//24%60:02}:{i%24:02}'
def parse_frame(s):
    s=str(s)
    if s.isdigit():return int(s)
    if not re.fullmatch(r'[0-9]{1,2}:[0-5][0-9]:[0-2][0-9]',s):
        raise ValueError('Enter MM:SS:FF at 24 fps or a 1-based frame number')
    m,t,r=map(int,s.split(':'))
    if r>=FPS:raise ValueError('The last two digits are frames 00…23')
    return (m*60+t)*FPS+r+1
def edition(reel,j):
    return 'master' if reel=='H' and j in MASTER else 'standard'
def project(reel,j):
    return 'Koelner_Dom'+('_Master' if edition(reel,j)=='master' else '')+'.blend'
def sample(reel,q):
    if reel=='A' and q['n']==2:return 183
    t=.84 if reel=='A' and 3<=q['n']<=27 else .5
    return q['start']+1+round(t*(q['end']-q['start']-1))
def interp(a,b,v):return a+(b-a)*v
def smooth0(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)
def pose(shot,t):
    """Follow the actual animation equations, including the special 1863 camera."""
    f=interp(t,smooth0(t),shot['ease'])
    if shot['key']=='open':f=.129*t+.871*smooth0((t-.208)/.792)
    p=[interp(a,b,f) for a,b in zip(shot['a'],shot['b'])]
    if shot['arc']!=0:
        dx=shot['b'][0]-shot['a'][0]
        dy=shot['b'][1]-shot['a'][1]
        k=math.sin(math.pi*f)*shot['arc']/(math.hypot(dx,dy)+1e-11)
        p[0]+=k*dy
        p[1]-=k*dx
    rt=smooth0((t-.09)/.68) if shot['building'] else f
    return p,round(interp(*shot['src'],rt))
def sample_pose(q,f):
    if f<=q['start'] or f>q['end']:raise ValueError(f)
    return pose(q,(f-q['start']-1)/(q['end']-q['start']-1))
def number_list(s):
    return [int(i)for i in s.split('、')if i]
def key(r,n):return r+str(n).zfill(2)
def intervals(s):
    return [tuple(map(int,t.split('–')))for t in s.split(' / ') if t]
def record(reel,q,f):
    v,raw=sample_pose(q,f)
    return [reel,f,timecode(f),key(reel,q['n']),SCENE[reel],q['sc'],raw,edition(reel,q['n']),
      *[f'{x:.8f}' for x in v],q['ev'],q['ss']]
COLUMNS='film frame timecode shot camera_scene model_scene model_frame edition x_m y_m z_m aim_x_m aim_y_m aim_z_m lens_mm shift_y shift_x exposure samples'.split()
class Reels:
    def __init__(self):
        self.shots=dict(zip('HA',read_json(P/'shots.json')))
        self.captions={key('HA'[int(z['镜头场景'])-8],int(z['镜号'])):z for z in read_csv('分镜与字幕')}
        self.history={int(z['模型年份']):z for z in read_csv('营建史年表')}
        self.topic={j:y for y,z in self.history.items() for j in number_list(z['相关营建史镜号'])}
        self.source={z['资料代码']:z for z in read_csv('文献与引用页')}
        self.step={int(z['工序']):z for z in read_csv('装配与代码')}
        self.archives={}
    def rows(self):
        for r,qs in self.shots.items():
            for q in qs:
                for f in range(q['start']+1,q['end']+1): yield record(r,q,f)
    def shot(self,r,frame):
        if r not in self.shots or not 1<=frame<=MAX[r]:
            raise ValueError('History covers 1…6120. Assembly covers 1…2688.')
        return next(q for q in self.shots[r]if q['end']>=frame)
    def get(self,r,f):
        q=self.shot(r,f)
        n=q['n']
        lab=key(r,n)
        c=self.captions[lab]
        p,u=sample_pose(q,f)
        s=self.step[n-1]if r=='A' and n not in (1,28)else None
        year=self.topic[n] if r=='H'else (int(s['对照历史年份']) if s else 2026)
        h=self.history[year]
        doc={'id':lab,'film':FILM[r],'timecode':timecode(f),'frame':f,'scene':SCENE[r],
            'project':project(r,n),'camera_marker':n,'camera_name':c['工程镜名'],
            'shot_frames_inclusive':[q['start']+1,q['end']],'study_frame':sample(r,q),
            'chapter':c['章节名称'],'label':c['时间或工序题签'],'title':c['成片标题'],'text':c['字幕正文'],
            'source_scene':q['sc'],'source_frame':u,'chapter_page':int(c['手册对照页']),
            'topic_year':year,'topic_page':int(h['手册页']),'topic':h['题目'],
            'reconstruction_note':h['复原范围'],
            'camera':{'world_m':p[:3],'aim_m':p[3:6],'lens_mm':p[6],'shift_xy':[p[8],p[7]],'sensor_width_mm':36},
            'cycles':{'exposure':q['ev'],'max_samples':q['ss']},
            'sources':[{'ref':k,'name':self.source[k]['来源与条目'],'url':self.source[k]['原文链接']} for k in h['资料代码'].split()]}
        if s:
            doc['assembly']={'step':n-1,'title':s['工序名称'],'method':s['建模操作'],'check':s['检查方法'],
                'objects_added':int(s['本步物体数']),'script_lines':s['源文件函数与定义行'],
                'detail_page':int(s['手册细节图页'])}
        if lab=='H19':
            doc['view_note']='彼得门的中世纪雕饰约作于 1370—1380 年。镜头借 1449 年的南塔状态近看门廊。'
        if lab=='H16':
            doc['view_note']='1322 年是唱诗班的祝圣年。柱像的制作年代存在分歧，详见柱像图鉴的定年专题。'
        if lab=='H47':
            doc['view_note']='镜头取 1971 年状态，解说涉及 1965—1973 年间的改造，天使和塔顶星的年代不同。'
        if lab=='A02':
            doc['view_note']='放样辅助线只在场景 09 出现。场景 02 保留基台和广场。'
        return doc
    def query(self,r,f,term):
        """Index components enabled in a state. This is not a frustum or occlusion test."""
        q=self.shot(r,f)
        v,t=sample_pose(q,f)
        ed=edition(r,q['n'])
        if ed not in self.archives:
            self.archives[ed]=read_csv('构件索引'+('_精雕版' if ed=='master'else''))
        hits=[]
        for row in self.archives[ed]:
            name=row['01与07历史对象']
            if term.casefold()not in (' '+name+' '+row['工程图层']+' '+row['网格数据名']).casefold():continue
            if q['sc']=='01':ok=any(a<=t<=b for a,b in intervals(row['历史可见帧（含首尾）']))
            elif q['sc']=='02':ok=bool(row['装配就位帧'])and int(row['装配就位帧'])<=t
            elif q['sc']in ('00','05'):ok=bool(row['00今日对象'])
            else:ok=False
            if not ok:continue
            hits.append({'name':name,'mesh':row['网格数据名'],'faces':int(row['多边形数']),
                         'section':row['工程图层'],'years':row['模型年代（起含止不含）'],
                         'step':row['装配序号']or None})
        return hits
    def check(self):
        if not __debug__:raise ValueError('Please run without -O to retain assertions.')
        assert len(self.captions)==83 and len(self.history)==48 and len(self.topic)==55
        assert len(self.step)==26 and len(self.source)==95
        for r,shots in self.shots.items():
            start=0
            for j,q in enumerate(shots,1):
                assert q['n']==j and q['start']==start
                doc=self.get(r,sample(r,q))
                c=self.captions[doc['id']]
                assert c['入点（分秒帧）']==timecode(start+1)
                assert (int(c['镜头首帧']),int(c['镜头末帧']))==(start+1,q['end'])
                assert c['取材场景']==q['sc'] and [int(c['取材首帧']),int(c['取材末帧'])]==q['src']
                assert 1<=doc['chapter_page']<=235
                assert [sample_pose(q,f)[1]for f in (start+1,q['end'])]==q['src']
                if r=='H' and q['sc']=='01' and not q['building'] and q['n']!=19 and q['src'][0]==q['src'][1]:
                    assert int(self.history[doc['topic_year']]['场景01和07标记帧'])==q['src'][0],doc['id']
                start=q['end']
            assert start==MAX[r]
        table=ROOT/'evidence'/'frames.csv'
        with table.open('r',encoding='utf-8',newline='')as f:
            rd=csv.reader(f)
            assert next(rd)==COLUMNS
            count=0
            for row in self.rows():
                assert next(rd)==list(map(str,row)),row[:4]
                assert parse_frame(row[2])==row[1]
                count+=1
            assert next(rd,None)is None and count==8808
        return count
def show(v):
    c=v['camera']
    print(v['film'],v['id'],v['timecode'],v['label'],v['title'])
    print(v['text'])
    print(v['project'],' · 场景',v['scene'],'第',v['frame'],'帧　/　取材',v['source_scene'],'第',v['source_frame'],'帧')
    print('机位',tuple(round(i,4)for i in c['world_m']),'m','→',tuple(round(i,4)for i in c['aim_m']),'m',round(c['lens_mm'],4),'mm')
    print('同机位对照帧',v['study_frame'],'　手册第',v['chapter_page'],'页')
    if 'assembly'in v:print(v['assembly']['script_lines'])
    print('相关年代',v['topic_year'],v['topic'],'　手册第',v['topic_page'],'页')
    print(v.get('view_note',v['reconstruction_note']))
    for x in v['sources']:print(' ',x['ref'],x['name'],x['url'])
    if 'matching_components'in v:
        print('模型状态中匹配的构件',len(v['matching_components']),'件。含画外或被遮挡的对象。')
        for item in v['matching_components']:print(' ',item['name'],item['years'],item['mesh'],item['faces'],'面')
def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('inputs',nargs='*',metavar='FRAME')
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--find',help='Find matching indexed objects enabled in the source state')
    parser.add_argument('--verify',action='store_true',help='Check all edits, references and per-frame records')
    parser.add_argument('--write',type=Path,help='Generate a new CSV. Refuses to overwrite existing files.')
    o=parser.parse_args()
    a=Reels()
    if o.write:
        with o.write.open('x',encoding='utf-8',newline='')as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(COLUMNS)
            w.writerows(a.rows())
    if o.verify:
        n=a.check()
        print('OK •',n,'frames · 83 shots · 48 historical topics · 26 assembly steps')
    if not o.inputs and (o.write or o.verify):return
    try:
        if len(o.inputs)==1 and re.fullmatch('[haHA][0-9]{1,2}',o.inputs[0]):
            k=o.inputs[0].upper()
            r=k[0];j=int(k[1:])-1
            if j<0 or j>=len(a.shots[r]):raise ValueError('Shot not found')
            f=sample(r,a.shots[r][j])
        elif len(o.inputs)==2:
            r=o.inputs[0].upper()
            f=parse_frame(o.inputs[1])
        elif len(o.inputs)==1:
            r='H';f=parse_frame(o.inputs[0])
        else:raise ValueError('Try H16, A 1713, 01:37:08 or --verify')
        d=a.get(r,f)
        if o.find:d['matching_components']=a.query(r,f,o.find)
        if o.json:print(json.dumps(d,ensure_ascii=False,indent=2))
        else:show(d)
    except ValueError as e:parser.error(str(e))
if __name__=='__main__':main()
