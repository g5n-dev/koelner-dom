"""Tie the films, pages, code, panoramas and studies to the same indices."""
from pathlib import Path
import ast,csv,json,sys
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
sys.path.insert(0,str(ROOT/'film'))
from frame import Reels,edition,read_json,read_csv,number_list,key,sample,sample_pose
from subtitles import translated
sys.path.insert(0,str(P.parent))
from relationships import SOUTH,STEP_SHEETS
sys.path.insert(0,str(P.parent/'crane'))
from names import PARTS as CRANE_PARTS

def rows(name):
    with (P/(name+'.psv')).open(encoding='utf8',newline='')as f:
        return list(csv.reader(f,delimiter='|'))

def export(cameras=None):
    reels=Reels()
    F=translated()
    his=rows('history')[1:]
    his={int(row[0]):[row[1:4],row[4:]] for row in his}
    assert list(his)==list(reels.history) and all(len(r)==3 for s in his.values()for r in s)
    raw=read_csv('全景机位与年代')
    pan={d['全景编号']:[int(d['年份']),d['站名'],d['题名'],d['年代观察']] for d in raw}
    assert len(pan)==76
    groups=list(dict.fromkeys(a['分章'] for a in reels.history.values()))
    events=[]
    for y,row in reels.history.items():
        nr=int(row['场景01和07标记帧'])
        refs=row['资料代码'].split()
        p=[k for k,x in pan.items()if x[0]==y]
        if y==1860:p.append('L1883')
        events.append(dict(y=y,rec=nr,part=groups.index(row['分章']),time=row['叙事时间'],
            marker=row['标记'],title=row['题目'],text=row['历史背景'],more=row['建筑与细节'],
            look=row['观察提示'],note=row['复原范围'],n=int(row['本节点网格物体数']),
            drawing=SOUTH.get(y,''),camera=row['07自动机位'],page=int(row['手册页']),shots=[key('H',x)for x in number_list(row['相关营建史镜号'])],
            photos=p,refs=refs,detail=(P/'art'/f'j{y}.webp').exists(),tr=his[y]))
    sources={k:[v['来源与条目'],v['原文链接'],int(v['手册文献页']),number_list(v['直接引用的模型年份'])]
             for k,v in reels.source.items()}
    shots={}
    frames={}
    cams=cameras if cameras is not None else read_json(ROOT/'evidence'/'cameras.json')
    if set(cams)!=set(reels.captions):
        raise ValueError('Camera set does not match the shot list')
    for r,qs in reels.shots.items():
        series=[]
        for q in qs:
            j=q['n']
            f=sample(r,q)
            d=reels.get(r,f);k=d['id']
            c=cams[k]
            assert c['frame']==f and c['source']==d['source_frame']
            if c['id']!=k or c['width']!=1600 or c['height']!=900 or c['edition']!=edition(r,j):
                raise ValueError('Invalid study geometry '+k)
            a=reels.captions[k]
            shots[k]=dict(r=r,n=j,id=k,name=d['title'],text=d['text'],date=d['label'],tr=[F[k]['en'],F[k]['de']],
                a=q['start']+1,b=q['end'],chapter=int(a['章节']),section=d['chapter'],cameraName=d['camera_name'],
                page=d['chapter_page'],year=d['topic_year'],sc=d['scene'],src=d['source_scene'],
                study=f,master=c['edition']=='master',lens=c['lens_mm'],samples=q['ss'],note=d.get('view_note',''),
                eye=c['camera_to_world'],pr=c['projection'],visible=c['visible_objects'])
            series.extend(sample_pose(q,i)[1]for i in range(q['start']+1,q['end']+1))
        frames[r]=series
    code=(ROOT/'blender'/'Koelner_Dom.py').read_text(encoding='utf8')
    lines=code.splitlines()
    defs={node.lineno:node for node in ast.walk(ast.parse(code))if isinstance(node,ast.FunctionDef)}
    excerpts={}
    steps=[]
    for j,s in reels.step.items():
        where=[]
        for ref in s['源文件函数与定义行'].split(' / '):
            nm,no=ref.strip().split(' · ')
            ix=int(no)
            node=defs[ix]
            assert node.name==nm
            excerpts[ix]=[nm,*lines[ix-1:node.end_lineno]]
            where.append(ix)
        steps.append(dict(n=j,drawing=STEP_SHEETS[j],name=s['工序名称'],title=s['目的'],how=s['建模操作'],check=s['检查方法'],
            a=int(s['02首件就位帧']),b=int(s['02末件就位帧']),mark=int(s['02完成标记帧']),
            page=int(s['手册累计图页']),detail=int(s['手册细节图页']),number=int(s['本步物体数']),
            faces=int(s['基础版本步面数']),year=int(s['对照历史年份']),key=key('A',int(s['分步装配镜号'])),lines=where))
    gallery=read_json(P/'gallery.json')
    g=rows('plates')
    assert len(g)==42 and [a[0]for a in g]==[a[0]for a in gallery]
    for a,b in zip(gallery,g):a.extend(b[1:])
    assert (len(shots),len(steps),len(excerpts),len(frames['A'])+len(frames['H']))==(83,26,80,8808)
    crane=[[p['编号'],int(p['编号所在组']),p['物体名'],en,de]for p,(en,de)in zip(read_csv('吊机构件'),CRANE_PARTS,strict=True)]
    assert len(crane)==104
    return dict(crane=crane,events=events,parts=groups,sources=sources,shots=shots,frames=frames,steps=steps,
                pan=pan,gallery=gallery,code=excerpts)

if __name__=='__main__':
    for k,v in export().items():print(k,len(v))
