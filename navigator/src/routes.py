# SPDX-License-Identifier: GPL-3.0-or-later
"""Navigation logic. This module is also usable by the tests outside Blender."""
from bisect import bisect_right
from pathlib import Path
from typing import NamedTuple
import json
import re
import unicodedata

DATA=json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf-8'))
DOM=DATA['dom']
CRANE=DATA['crane']
YEARS=DATA['years']
STEPS=DATA['steps']
FILMS=DATA['films']
PARTS=DATA['parts']
FIGURES=DATA['figures']
MACHINE=DATA['machine']
LIFTS=DATA['lifts']
MOTION=DATA['motion']
SOURCES=DATA['source']
STUDIO=(1,33,65,97,129,161,193,225,257,289,321,361,409,457)
PART_FIELDS={0:'now',1:'name',2:'assembly',7:'name',10:'color',11:'apart',16:'now'}
REVERSE={}
for field in set(PART_FIELDS.values()):
    REVERSE[field]={v[field]:k for k,v in PARTS.items()if v[field]}
    assert len(REVERSE[field])==sum(bool(v[field])for v in PARTS.values())

class Target(NamedTuple):
    scene:int
    frame:int
    part:str=''

class RouteError(ValueError):
    pass

def series(catalog):
    return tuple((v['f'],k)for k,v in catalog.items())

MARKS={
    1:series(YEARS),
    2:series(STEPS),
    8:tuple((s['first'],k)for k,s in FILMS.items()if k[0]=='H'),
    9:tuple((s['first'],k)for k,s in FILMS.items()if k[0]=='A'),
    12:tuple((1+96*i,'T'+str(i+1))for i in range(5)),
    13:tuple((1+72*i,'R%02d'%(i+1))for i in range(18)),
    14:tuple((f,'F'+k+'ABCD'[j])for k,v in FIGURES.items()for j,f in enumerate(v['close'])),
    15:tuple((f,'W%02d'%j)for j,f in enumerate(STUDIO)),
    16:tuple((f,'I'+k+'ABC'[j])for k,v in FIGURES.items()for j,f in enumerate(v['place']))
}
STEP_STARTS=tuple((v['a'],k)for k,v in STEPS.items())
MARKS[7]=MARKS[1]
LIFT_MARKS=series(LIFTS)
DETAILS={k:Target(sc,f)for sc in range(12,17)for f,k in MARKS[sc]}
SEARCH_PARTS=tuple((k,(p['name']+' '+p['layer']).casefold())for k,p in PARTS.items())
SEARCH_MACHINE=tuple((k,' '.join(p['title']+[p['note']]).casefold())for k,p in MACHINE.items())

DATES=tuple(map(int,YEARS))

def model_year(code):
    return code.isascii() and code.isdigit() and len(code) in (3,4) and DATES[0]<=int(code)<=DATES[-1]

def year_frame(code):
    if code in YEARS:return YEARS[code]['f']
    if not model_year(code):raise RouteError('unknown')
    y=int(code)
    index=bisect_right(DATES,y)
    a,b=DATES[index-1:index+1]
    base,end=YEARS[str(a)]['f'],YEARS[str(b)]['f']
    return base+round((end-base)*(y-a)/(b-a))

def current(sc,frame,crane=False):
    arr=LIFT_MARKS if crane else MARKS.get(sc)
    if not arr:return '',None,None
    if not crane and sc==2:arr=STEP_STARTS
    i=max(0,bisect_right(arr,(frame,'\uffff'))-1)
    return arr[i][1],arr[i-1][1]if i else None,arr[i+1][1]if i+1<len(arr)else None

def source(k,f):
    shot=FILMS[k]
    if not shot['first']<=f<=shot['last']:raise RouteError('frame')
    return Target(shot['src'],SOURCES[k[0]][f-1])

def normal(raw):
    word=unicodedata.normalize('NFKC',raw.strip()).upper()
    word=re.sub(r'^(?:STEP|工序|SCHRITT)\s*','S',word)
    word=re.sub(r'^(?:YEAR|年份|JAHR)\s*','',word)
    word=word.replace('年','').replace(' ','')
    m=re.fullmatch(r'([A-Z])([0-9]{1,4})([A-D]?)',word)
    if m:
        letter,n,variant=m.groups()
        if letter in ('F','I')and not variant:variant='B'
        width={'T':1,'K':3,'G':4}.get(letter,2)
        return letter+n.zfill(width)+variant
    return word

def find(raw,crane=False):
    key=normal(raw)
    if not key:return []
    if crane:
        if key in LIFTS or key in MACHINE:return [key]
    elif key in PARTS or key in FILMS or model_year(key) or key in STEPS or key in DETAILS:return [key]
    needle=unicodedata.normalize('NFKC',raw.strip()).casefold()
    if not needle or re.fullmatch(r'[a-z]?[0-9]+[a-z]?',needle):return []
    tables=[LIFTS]if crane else[YEARS,STEPS,FILMS]
    keys=[k for table in tables for k,p in table.items()if any(needle in t.casefold()for t in p['title'])]
    if not crane:
        keys+=['F'+k+'B'for k,p in FIGURES.items()if needle in ' '.join(p['title']+[p['note']]).casefold()]
    lookup=SEARCH_MACHINE if crane else SEARCH_PARTS
    return keys+[k for k,label in lookup if needle in label]

def in_history(p,frame):
    return any(a<=frame<=b for a,b in p['intervals'])

def part_target(key,sc,frame,placement=''):
    if key in MACHINE:
        opened=MACHINE[key]['cut']
        if placement=='cut'and not opened:raise RouteError('missing')
        return Target(int(opened and(placement=='cut'or(sc==1 and not placement))),frame,key)
    p=PARTS[key]
    first=YEARS[str(p['dates'][0])]['f']
    if model_year(placement):
        frame=year_frame(placement)
        if not in_history(p,frame):raise RouteError('missing')
        return Target(1,frame,key)
    if placement=='first':return Target(1,first,key)
    if placement=='last':return Target(1,YEARS[str(p['dates'][-1])]['f'],key)
    if placement=='at'and p['assembly']:return Target(2,p['at'],key)
    if placement=='now'and p['now']:return Target(0,1,key)
    if placement=='color'and p['color']:return Target(10,1,key)
    if placement=='apart'and p['apart']:return Target(11,239,key)
    if placement:raise RouteError('missing')
    if sc in (1,7)and in_history(p,frame):return Target(sc,frame,key)
    if sc==2 and p['assembly']:return Target(sc,max(p['at'],frame),key)
    if sc in (0,10,11,16)and p[PART_FIELDS[sc]]:return Target(sc,frame,key)
    return Target(1,first,key)

def jump(key,sc,frame,crane=False,variant=''):
    key=normal(key)
    if crane:
        if key in MACHINE:return part_target(key,sc,frame,variant)
        if key in LIFTS:return Target(1,LIFTS[key]['f'])
    else:
        if key in PARTS:return part_target(key,sc,frame,variant)
        if model_year(key):
            detail=variant=='detail'or(sc==7 and variant!='overview')
            return Target(7 if detail else 1,year_frame(key))
        if key in STEPS:
            return Target(2,STEPS[key][{'start':'a','end':'b'}.get(variant,'f')])
        if key in FILMS:
            shot=FILMS[key]
            if variant=='source':return source(key,frame)
            return Target(shot['sc'],shot[variant if variant in ('first','last')else'f'])
        if key in DETAILS:return DETAILS[key]
    raise RouteError('unknown')
