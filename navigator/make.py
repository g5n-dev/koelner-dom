#!/usr/bin/env python3
"""Prepare an offline Blender extension using only this project's published data.

Run from the repository root with python3 navigator/make.py. Blender must
be on PATH or located by build.py. Does not install anything or change prefs.
"""
import argparse,csv,json,os,runpy,subprocess,sys,tempfile,zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from build import find
sys.path.insert(0,str(ROOT/'crane'))
from script import SHOTS,CAPTIONS
from motion import N

def table(path,delimiter=','):
    with (ROOT/path).open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f,delimiter=delimiter))[1:]

def prepare():
    def rows(name):return table('index/'+name+'.csv')
    def book(name):return json.loads((ROOT/'evidence'/name).read_text(encoding='utf8'))
    def psv(name):return {row[0]:row for row in table(name+'.psv','|')}
    dom=book('Koelner_Dom_Master_QA.json')['scenes']
    assert len(dom)==17 and dom[:14]==book('Koelner_Dom_QA.json')['scenes']
    crane=['00   南塔木吊机  ·  Kölner Domkran','01   吊运分解  ·  Nahansichten']
    years={}
    steps={}
    films={}
    figures={}
    hist=psv('web/portal/history')
    captions=psv('film/translations')
    cams=book('cameras.json')
    for r in rows('营建史年表'):
        k=r[2]
        h=hist[k]
        years[k]=dict(f=int(r[4]),date=[r[3],h[1],h[4]],title=[r[8],h[2],h[5]],
             text=[r[9],h[3],h[6]],look=r[11],scope=r[12],page=int(r[13]),refs=r[19],
             links=['H%02d'%int(j)for j in r[15].split('、')if j])
    source={'H':[],'A':[]}
    for film,frame,tc,key,slot,sc,src,*_ in table('evidence/frames.csv'):
        assert int(frame)==1+len(source[film])
        source[film].append(int(src))
    for r in rows('分镜与字幕'):
        reel='H'if int(r[1])==8 else'A'
        k=reel+'%02d'%int(r[2])
        c=cams[k];cap=captions[k]
        assert int(r[8])<=c['frame']<=int(r[9])
        assert source[reel][c['frame']-1]==c['source']
        films[k]=dict(sc=int(r[1]),f=c['frame'],first=int(r[8]),last=int(r[9]),
                src=int(r[10]),label=[r[13],cap[1],cap[4]],title=[r[15],cap[2],cap[5]],
                text=[r[16],cap[3],cap[6]],page=r[17],master=c['edition']=='master')
    for r in rows('装配与代码'):
        k='S%02d'%int(r[0])
        link='A%02d'%int(r[16])
        s=films[link]
        steps[k]=dict(f=int(r[7]),a=int(r[5]),b=int(r[6]),title=[r[1],*s['title'][1:]],
           text=[r[3],*s['text'][1:]],check=r[4],func=r[11],page=int(r[12]),n=int(r[8]),year=r[14],link=link)
    assert (len(years),len(steps),len(films))==(48,26,83)
    assert (len(source['H']),len(source['A']))==(6120,2688)
    parts={}
    ids=rows('构件索引')
    for i,(r,other)in enumerate(zip(ids,rows('构件索引_精雕版'),strict=True),1):
        assert all(r[j]==other[j]for j in [0,1,2,3,4,5,6,8,9,23,28])
        intervals=[list(map(int,item.split('–')))for item in r[3].split(' / ')]
        dates=[int(d)for d,v in years.items()if any(a<=v['f']<=b for a,b in intervals)]
        assert dates
        parts['G%04d'%i]=dict(name=r[0],layer=r[1],times=r[2],intervals=intervals,
            dates=[dates[0],dates[-1]],now=r[4],assembly=r[5],step=int(r[6]or 0),at=int(r[8]or 0),
            color=r[23],apart=r[28])
    names=['Jude Thaddeus','Matthias','Simon','Bartholomew','Andrew','Peter','Christ','Mary',
        'John','James the Greater','Paul','Philip','James the Less','Thomas']
    for j,r in enumerate(rows('柱像与乐师')):
        figures[r[0]]=dict(title=[r[1],names[j],r[2]],note=r[3]+'  ·  '+r[4],
                            close=list(map(int,r[14:18])),place=list(map(int,r[18:21])))
    assert len(parts)==1992 and len(figures)==14
    machine={}
    labels=runpy.run_path(str(ROOT/'web'/'crane'/'names.py'))['PARTS']
    for row,pair in zip(rows('吊机构件'),labels,strict=True):
        machine[row[0]]=dict(title=[row[3],*pair],cut=row[5]=='1',note=row[9])
    lifts={}
    for j,pose in enumerate(SHOTS):
        limit=SHOTS[j+1][0] if j+1<len(SHOTS) else N+1
        lines=[s for s in CAPTIONS if pose[0]<=s[0]<limit]
        assert lines[0][0]==pose[0]
        lifts['L%02d'%(j+1)]=dict(f=pose[0],title=pose[1:4],captions=lines)
    motion=[[float(row[j])for j in [8,9,10,11,17]]for row in rows('吊机动作逐帧')]
    assert len(machine)==104 and len(lifts)==12 and len(motion)==N==1009
    return dict(dom=dom,crane=crane,years=years,steps=steps,films=films,source=source,parts=parts,
                figures=figures,machine=machine,lifts=lifts,motion=motion)

def make(out):
    out.mkdir(exist_ok=False,parents=True)
    names=['blender_manifest.toml','__init__.py','routes.py','panel.py','studies.py']
    for name in names:
        (out/name).write_bytes((HERE/'src'/name).read_bytes())
    (out/'LICENSE.txt').write_bytes((ROOT/'LICENSE').read_bytes())
    data=prepare()
    (out/'catalog.json').write_bytes((json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode('utf-8'))
    return names+['LICENSE.txt','catalog.json']

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out',type=Path,default=Path('build/Koelner_Dom_Navigator.zip'))
    ap.add_argument('--blender',default=os.getenv('BLENDER'))
    a=ap.parse_args()
    out=a.out.expanduser().resolve()
    if out.suffix!='.zip' or out.exists():ap.error('Use a new .zip file')
    exe=find(a.blender)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent)as work:
        staging=Path(work)/'stage'
        names=make(staging)
        def cli(*cmd):
            subprocess.run([exe,'-b','--factory-startup','--offline-mode','--command','extension',*map(str,cmd)],check=True)
        original=Path(work)/'package.zip'
        cli('build','--source-dir',staging,'--output-filepath',original)
        candidate=Path(work)/out.name
        with zipfile.ZipFile(original)as src,zipfile.ZipFile(candidate,'w')as dst:
            if sorted(src.namelist())!=sorted(names):raise ValueError(src.namelist())
            for name in names:
                data=src.read(name)
                if data!=(staging/name).read_bytes():raise ValueError(name)
                info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
                info.create_system=3
                info.external_attr=0o100644<<16
                dst.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        cli('validate',candidate)
        if out.exists():raise FileExistsError(out)
        candidate.replace(out)
    print(out.name,out.stat().st_size,'bytes')
if __name__=='__main__':main()
