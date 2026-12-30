"""Single set of captions and dates for print, GitHub and the viewer."""
from pathlib import Path
import csv,json,re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
BASE='https://g5n-dev.github.io/koelner-dom/'
ART=ROOT/'web'/'portal'/'art'
LANGS=['zh','en','de']
CHAPTERS=[
    ['旧堂与圣物','Cathedral and relics','Alter Dom und Reliquien'],
    ['从东端奠基','Starting in the east','Baubeginn im Osten'],
    ['未完工的岁月','The unfinished cathedral','Der unvollendete Dom'],
    ['复工与封顶','Building to the sky','Weiterbau und Vollendung'],
    ['风化与战争','Weathering and war','Verwitterung und Krieg'],
    ['一座仍在使用的教堂','A living cathedral','Der Dom heute'],
]
SAMPLES=[873,1248,1322,1449,1525,1842,1860,1863,1876,1880,1945,2026]
# Alternate views for episodes for which the handbook shows a general view,
# and a legible copy of the two-panel west-front elevation.
DETAIL={313:'close313',873:'close873',1050:'close1050',1248:'H10',1525:'close1525',1816:'r12',1880:'H38',1996:'r03'}
def table(p,d=','):
    with p.open(encoding='utf-8-sig',newline='')as f:return [r for r in csv.reader(f,delimiter=d) if r][1:]
def rows():
    data=table(ROOT/'index'/'营建史年表.csv')
    notes=table(HERE/'notes.psv','|')
    texts=table(ART.parent/'history.psv','|')
    pano=table(ROOT/'index'/'全景机位与年代.csv')
    assert len(notes)==len(data)==len(texts)==48
    result=[]
    for r,x,n in zip(data,texts,notes):
        assert r[2]==x[0]==n[0] and len(x)==7 and len(n)==4
        i,y,f=int(r[0]),int(r[2]),int(r[4])
        idx=next(j for j,l in enumerate(CHAPTERS)if l[0]==r[1])
        pics=[k[4]for k in pano if k[3]==r[2]]
        item=dict(i=i,y=y,f=f,page=int(r[13]),chapter=idx,
                  title=[r[5],x[2],x[5]],label=[r[3],x[1],x[4]],caption=n[1:],
                  info=[r[9],x[3],x[6]],scope=r[12],observation=r[11],pano=pics,
                  detail=DETAIL.get(y,'j'+str(y)),shot=[int(a)for a in re.findall(r'\d+',r[15])],
                  refs=r[19].split())
        result.append(item)
    return result
def photo(row,stills):
    name=row['detail']+'.webp'
    if name.startswith('close'):return (HERE/'details'/name).resolve()
    return (stills/'color'/name if name.startswith('H')else ART/name).resolve()
if __name__=='__main__':
    for r in rows():print(r['y'],r['detail'],','.join(r['pano']))

