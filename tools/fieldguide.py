#!/usr/bin/env python3
"""Generate linked GitHub field guides using the same catalog as the portal.

From the repository root, run python3 tools/fieldguide.py --check to audit
the two Markdown guides. Omit --check to regenerate them after changing data.
"""
from pathlib import Path
import argparse
import csv
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'web'/'portal'))
from catalogue import export

SITE = 'https://g5n-dev.github.io/koelner-dom/'


def link(target, label):
    return '['+str(label).replace('[','\\[').replace(']','\\]')+']('+target.replace('(','%28').replace(')','%29')+')'


def page(n):
    return link(SITE+'reader/#handbook/'+str(n), f'手册 {n}')


def pose(k):
    return link(SITE+'#study/'+k, k)


def source(n, name):
    return link('../blender/Koelner_Dom.py#L'+str(n),'`'+name+'` · '+str(n))


def item(f, key, value):
    return link(SITE+f+'/#'+key,value)


def csv_rows(name):
    with (ROOT/'index'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as s:
        return list(csv.DictReader(s))


def intro(groups):
    return '　·　'.join(link('#ch'+str(n+1),title) for n,title in enumerate(groups))


def chapter(n, name):
    return f'<a id="ch{n}"></a>\n\n## {n:02d}　{name}'


def cross(n, t):
    assert t['工程帧'] == str(n)
    seconds = float(t['时间秒'])
    return f'Blender {n} 帧　·　GLB {seconds:g} s'


def history(d,marks):
    out = ['# 科隆大教堂的 48 个时点',
           '[首页](../README.md) · [图文索引 / English / Deutsch]('+SITE+'media/text.html#history) · [建模工序](modelling.md) · [原始表格](../index/营建史年表.csv)',
           '以下使用场景 01、07 的时间轴和通用模型的第一条动画。三个世纪的停建和几年间的抢修，可能只隔着相同的帧数。'
           '标题里的年代按史料表述，链接里的年份用于定位模型。H 编号打开影片的同机位研究，影片有自己的时码。每节末尾列出复原假设和直接引用的资料。',
           intro(d['parts'])]
    art = ['h873','j1322','h1525','j1860','h1945','j2007']
    prior = -1
    for r,t in zip(d['events'],marks,strict=True):
        y = r['y']
        if r['part'] != prior:
            prior = r['part']
            out.extend([chapter(prior+1,d['parts'][prior])])
            k = art[prior]
            if not (ROOT/'web'/'portal'/'art'/(k+'.webp')).is_file():
                raise FileNotFoundError(k)
            out.append(f'![{d["parts"][prior]}](../web/portal/art/{k}.webp)')
        out.extend([f'<a id="y{y}"></a>\n\n### '+r['time']+'　'+r['title'],
                    cross(r['rec'],t)+'　·　'+item('guide','year/'+str(y),'三维视图')+
                    '　·　'+page(r['page'])+('　·　'+' · '.join(map(pose,r['shots'])) if r['shots'] else ''),
                    r['text'],r['more'],'**观察**　'+r['look'],'**复原范围**　'+r['note']])
        extra = [item('panorama',s,'全景 '+s) for s in r['photos']]
        if r['drawing']:
            extra.append(item('drawing',r['drawing'],'线稿 '+r['drawing']))
        extra.append(link(SITE+'#time/'+str(y),'打开年表'))
        out.append(' · '.join(extra))
        refs = ['['+tag+'] '+d['sources'][tag][0] for tag in r['refs']]
        out.append('资料　'+' · '.join(link(d['sources'][tag][1],name)
                                   for tag,name in zip(r['refs'],refs,strict=True)))
    return out


def modelling(d,marks):
    titles = ['先放线，再立柱','合起拱廊与门廊','从低屋面到交叉塔','在八角层上封顶','把礼仪空间放回建筑']
    out = ['# 完整的 26 道建模工序',
           '[首页](../README.md) · [图文索引 / English / Deutsch]('+SITE+'media/text.html#steps) · [营建史](history.md) · [Blender 重建与提取](../blender/README.md)',
           '沿场景 02 的时间轴重建今天的教堂。每一步都列出完成帧、GLB 第二轨的时间、相关函数和核对方法。每个函数名直达 Python 原稿的定义行。'
           '要单独拿出本步新增几何，可在 [stagecopy.py](../blender/stagecopy.py) 中使用 `--step` 与 `--only-step`。',
           '下列物体数指这一工序新增的网格对象数。同一对象可能包含完整的窗洞及许多装饰。同一网格也可以实例化多次。'
           '影片 A01 和 A28 为引子与结尾，工序 01–26 对应 A02–A27。视频中相机选取的状态可能稍早于完成标记。',intro(titles)]
    art = {1:'r11',6:'r16',13:'r21',19:'r29',24:'r04'}
    ix = 0
    for r,t in zip(d['steps'],marks,strict=True):
        n = r['n']
        if n in art:
            ix += 1
            out.extend([chapter(ix,titles[ix-1]),f'![{titles[ix-1]}](../web/portal/art/{art[n]}.webp)'])
        out.extend([f'<a id="a{n}"></a>\n\n### {n:02d}　'+r['name'],
                    r['title'].rstrip('。')+'。',cross(r['mark'],t)+f'　·　新增 {r["number"]} 件　·　'+
                    item('guide',f'step/{n}','三维视图')+'　·　'+pose(r['key']),
                    '**操作**　'+r['how'],'**核对**　'+r['check'],
                    ' · '.join(source(line,d['code'][line][0]) for line in r['lines']),
                    ' · '.join([page(r['page']),page(r['detail']),item('drawing',r['drawing'],'线稿 '+r['drawing']),
                              link('history.md#y'+str(r['year']),str(r['year'])+' 年'),
                              link(SITE+'#build/'+str(n),'看分步演示')])])
    return out


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    if not __debug__:
        cli.error('Enable assertions')
    d=export()
    marks=csv_rows('时间标记')
    for func,rows in [(history,marks[:48]),(modelling,marks[48:])]:
        target=ROOT/'docs'/(func.__name__+'.md')
        content='\n\n'.join(func(d,rows))+'\n'
        if args.check:
            if target.read_text(encoding='utf8')!=content:
                raise ValueError(f'Stale table {target.name}')
        else:
            target.write_text(content,encoding='utf-8',newline='\n')
        print(target.name,len(rows),'entries,',len(content),'characters')


if __name__=='__main__':
    main()
