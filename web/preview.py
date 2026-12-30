"""Publish the views and films present in v0.8.0. Pure file copy and HTML typesetting.

  python3 web/preview.py --media downloads/镜头档案 --online --out site
  python3 web/preview.py --media downloads/镜头档案 --out local
"""
import argparse,sys,csv,shutil
from pathlib import Path
from html import escape
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'chronicle'))
from catalog import rows,CHAPTERS
REPO='https://github.com/g5n-dev/koelner-dom'
REL=REPO+'/releases/tag/v0.8.0'
RAW=REPO+'/releases/download/v0.8.0/Koelner_Dom_'
def data(stem):
    with (ROOT/'index'/(stem+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f))[1:]
def tr(*values):
    return ''.join('<span lang="'+a+'">'+escape(b)+'</span>'for a,b in zip(('zh','en','de'),values))
def a(url,s,new=False):
    return '<a href="'+escape(url,quote=True)+'"'+(' target="_blank" rel="noopener"'if new else'')+'>'+s+'</a>'
def gallery(p):
    dest=p.out.resolve()
    local=not p.online
    media='镜头档案'if local else'media'
    target=dest/media
    target.mkdir(parents=True,exist_ok=True)
    def put(f,name):
        path=target/name
        if path.resolve()==f.resolve():return
        path.parent.mkdir(parents=True,exist_ok=True)
        if not f.stat().st_size:raise ValueError(f)
        shutil.copyfile(f,path)
    for file in (HERE/'portal'/'fonts').iterdir():
        if file.suffix in ('.woff2','.txt'):put(file,'fonts/'+file.name)
    for key in ['cover-zh.jpg','cover-de.jpg','cover-en.jpg','chronology-zh.webp','timeline-zh.webp','timeline-zh-mobile.webp']:
        put(ROOT/'docs'/'img'/key,key)
    if p.plates:
        if not p.stills:raise ValueError('Missing --stills')
        for o in rows():
            for suffix in ('','d'):
                n=suffix+str(o['y'])+'.webp';put(p.plates/n,'years/'+n)
        for f in (p.stills/'color').glob('*.webp'):put(f,'shots/'+f.name)
    else:
        for group in ('shots','years'):
            for f in (p.media/group).glob('*.webp'):put(f,group+'/'+f.name)
    assert len(list((target/'years').glob('*.webp')))==96
    assert len(list((target/'shots').glob('*.webp')))==70
    def picture(name,description,cls=''):
        return f'<img loading="lazy" class="{cls}" src="{media}/{name}.webp" alt="{escape(description,quote=True)}">'
    viewers=dict(guide='科隆大教堂_互动导览.html',panorama='科隆大教堂_时光全景.html',drawing='矢量图纸/index.html',
                 reader='阅览室/index.html',figures='科隆大教堂_柱像图鉴.html',crane='科隆大教堂_南塔吊机.html')
    def link(k,label,anchor=''):
        base=viewers[k]if local else k+'/index.html'
        return a(base+('#'+anchor if anchor else''),label,True)
    book=lambda n:link('reader',tr('手册','Book','Buch')+' · '+str(n),'handbook/'+str(n))
    actions=[('guide','三维导览','3D model','3D-Modell'),('panorama','时光全景','Panoramas','Panoramen'),
            ('drawing','矢量图纸','Drawings','Zeichnungen'),('reader','阅览室','Library','Lesesaal'),
            ('figures','柱像图鉴','Sculptures','Skulpturen'),('crane','南塔吊机','Crane','Kran')]
    toc=['<nav class="dest">'+''.join(link(k,tr(*titles))for k,*titles in actions)+'</nav>']
    for tag,lab in [('films',('现有影片','Films','Filme')),('history',('营建年表','Chronology','Chronik')),
                    ('steps',('装配','Assembly','Modellaufbau')),('shots',('分镜','Shots','Szenen'))]:
        toc.append(a('#'+tag,tr(*lab)))
    top=''.join(toc[1:])+a(REL,tr('下载','Download','Download'),True)
    body=[toc[0],'<section id="films"><h2>'+tr('影片','Films','Filme')+'</h2><div class="films">']
    for key,label,path,pic,length in [
        ('H',('营建史 · 前 42 镜','History · shots 1–42','Baugeschichte · Szenen 1–42'),'科隆大教堂_营建史_前42镜.mp4','H16','03:19.5'),
        ('A',('分步装配','Assembly','Modellaufbau'),'科隆大教堂_分步装配.mp4','A15','01:52'),
        ('K',('南塔吊运','South tower crane','Südturmkran'),'科隆大教堂_南塔吊运.mp4','H20','00:42')]:
        remote={'H':RAW+'History_Preview.mp4','A':'media/assembly.mp4','K':'crane/hoist.mp4'}[key]
        txt=tr(*label)+f'<small>{length}'+(tr('　下载',' · Download',' · Download')if key=='H'and p.online else'')+'</small>'
        body+=['<div id="film/'+key+'/1">'+a(path if local else remote,picture('shots/'+pic,label[0])+txt,True)+'</div>']
    body+=['</div></section><section id="history"><h2>'+tr('营建年表','Building chronology','Bauchronik')+'</h2><p>'+
        tr('图中标注的是事件年代。金线对应 1880 年，48 个时点共用一个机位。','The 48 views share a camera. Gold lines on the timeline mark the outline in 1880.','Die 48 Ansichten haben denselben Standort. Goldene Linien auf der Zeitachse zeigen den Umriss von 1880.')+
        '</p><div class="choices">'+a(media+'/chronology-zh.webp',tr('动图','Animation','Zeitraffer'))+
        a(media+'/timeline-zh.webp',tr('纵轴长图','Vertical timeline','Zeitachse'))+a(REPO+'/blob/main/docs/history.md',tr('证据与假设','Sources and scope','Quellen und Grenzen'))+'</div>']
    for j,q in enumerate(CHAPTERS):
        body.append(a('#part'+str(j),f'0{j+1} '+tr(*q)).replace('<a ','<a class="chapter" '))
    prev=-1
    for r in rows():
        y=r['y'];ch=r['chapter']
        if ch!=prev:
            body+=['<h3 id="part'+str(ch)+'">0'+str(ch+1)+'　'+tr(*CHAPTERS[ch])+'</h3>'];prev=ch
        title=r['title'][0]
        txt=link('guide','3D','year/'+str(y))+book(r['page'])
        if r['pano']:txt+=link('panorama','360°',r['pano'][0])
        txt+=a(media+'/years/d'+str(y)+'.webp',tr('特写','Detail','Detail'),True)
        body+=[f'<article class="event" id="time/{y}">'+a(media+'/years/'+str(y)+'.webp',picture(f'years/{y}',title,'building'),True)+
              '<div><small>'+tr(*r['label'])+f'　·　F {r["f"]}</small><h4>'+tr(*r['title'])+'</h4><p>'+tr(*r['info'])+
              '</p><div class="choices">'+txt+'</div></div></article>']
    body+=['</section><section id="steps"><h2>'+tr('26 道装配工序','26 assembly steps','26 Bauschritte')+'</h2>']
    for r in data('装配与代码'):
        n=int(r[0]);k='A%02d'%int(r[16])
        body+=[f'<article id="build/{n}"><div class="choices">'+a('#study/'+k,k)+'<strong>'+escape(r[1])+'</strong>'+book(r[12])+link('guide','3D','step/'+str(n))+'</div><p>'+escape(r[2])+'</p></article>']
    body+=['</section><section id="shots"><h2>'+tr('分镜与题签','Shot list','Szenenfolge')+'</h2><div class="filmgrid">']
    for r in data('分镜与字幕'):
        key=('H' if r[0]=='营建史'else'A')+f'{int(r[2]):02}'
        img='shots/'+key
        exists=(target/(img+'.webp')).is_file()
        full=media+'/'+img+'.webp'
        body+=[f'<article id="study/{key}">'+(a(full,picture(img,r[15]),True)if exists else '<small>'+tr('分镜规划','Planned shot','Geplante Szene')+'</small>')+
            f'<h4>{key}　{escape(r[15])}</h4><p>'+escape(r[16])+'</p>'+book(r[17])+'</article>']
    body+=['</div></section><footer>'+a(REPO,'GitHub')+'　·　'+a(REPO+'/blob/main/NOTICE.txt','NOTICE')+'　·　'+a('#top','↑')+'</footer>']
    template=(HERE/'preview.html').read_text()
    text=template.replace('@@MEDIA@@',media).replace('@@MAIN@@','\n'.join(body)).replace('@@TOC@@',top).replace('@@CREST@@',(HERE/'portal'/'crest.svg').read_text())
    file='打开这里.html' if local else 'index.html'
    (dest/file).write_text(text,encoding='utf8')
    (target/'text.html').write_text(text.replace('<head>','<head><base href="../'+file+'">'),encoding='utf8')
    print(file,len(text),len(body))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    src=ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--media',type=Path);src.add_argument('--plates',type=Path)
    ap.add_argument('--stills',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--online',action='store_true')
    gallery(ap.parse_args())
