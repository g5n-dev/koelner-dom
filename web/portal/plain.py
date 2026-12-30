"""Generate a small script-free companion index for offline and remote readers."""
from html import escape as h
from pathlib import Path


def write(dest: Path, catalog):
    """All links are relative to the media folder except published sources."""
    local = catalog['local']
    repo = catalog['repo']
    url = repo+'/releases/download/'+catalog['tag']+'/'
    book = '../科隆大教堂_营建史与建模手册.pdf' if local else url+'Koelner_Dom_Handbook.pdf'
    atlas = '../科隆大教堂_建筑图集_A2.pdf' if local else url+'Koelner_Dom_Atlas.pdf'
    up = '../打开这里.html' if local else '../index.html'
    movies = (dict(H='../科隆大教堂_营建史.mp4', A='../科隆大教堂_分步装配.mp4', K='../科隆大教堂_南塔吊运.mp4')
              if local else dict(H='history.mp4', A='assembly.mp4', K='../crane/hoist.mp4'))
    body = []
    add = body.append

    def link(target, label):
        return '<a href="'+h(target)+'">'+h(label)+'</a>'

    def film(at):
        q = catalog['shots'][at]
        seconds = (q['a']-1)/24
        return link(movies[q['r']]+'#t='+str(round(seconds,4)), at)

    def page(p):
        return link(book+'#page='+str(p), 'PDF · '+str(p))

    def image(name):
        return '<img alt="" loading="lazy" width="1512" height="1134" src="'+h(name)+'">'

    def tr(item):
        en, de = item['tr']
        return ('<p lang="en"><b>'+h(en[1])+'</b>　'+h(en[2])+'</p>'
                '<p lang="de"><b>'+h(de[1])+'</b>　'+h(de[2])+'</p>')

    add('<header id="top"><p class="line">KÖLNER DOM　 /　 313 — 2026</p>')
    add('<h1>科隆大教堂</h1><p lang="en">Cologne Cathedral in Blender</p>'
        '<p lang="de">Kölner Dom in Blender</p><nav>')
    add(link(up,'互动版 · Interactive · Interaktiv')+link('#history','营建史 · History · Baugeschichte'))
    add(link('#steps','建模 · Modelling · Modellbau')+link('#sources','资料 · Sources · Quellen'))
    add('</nav><nav>')
    for reel,label in [('H','营建史 · 04:15'),('A','装配 · 01:52'),('K','吊机 · 00:42')]:
        add(link(movies[reel],label))
    add(link(book,'手册 · PDF')+link(atlas,'图集 · A2')+link(repo,'GitHub')+'</nav></header>')
    add('<aside><p>这页不用运行脚本。可以搜索全文、打印，或按镜号跳到影片中的对应时刻。'
        '在 Blender 里，前半部的帧号用于场景 01 和 07，后半部用于场景 02。'
        '年份之间的时间比例会变化。早期建筑、工地、彩窗和部分损毁按史料推演。模型不具备测绘精度。</p>')
    add('<p lang="en">This index works without scripts. Film links point to the start of a shot. '
        'The frame numbers refer to Blender scenes 01 and 07 for the history, 02 for the modelling sequence. '
        'Dates are unevenly spaced. Early buildings, work sites, glazing and some damage are interpretive. '
        'Dimensions describe the model.</p>')
    add('<p lang="de">Diese Seite funktioniert ohne Skripte. Filmlinks führen zum Beginn einer Einstellung. '
        'Die Bildnummern beziehen sich auf die Szenen 01 und 07 zur Baugeschichte und 02 zum Modellaufbau. '
        'Der Zeitmaßstab wechselt. Frühe Bauten, Baustellen, Fenster und einige Schäden sind modellhaft dargestellt. '
        'Die Maße beziehen sich auf das Modell.</p></aside>')
    add('<h2 id="history">48　营建史 · History · Baugeschichte</h2>')
    add('<nav class="grid">'+''.join(link('#y'+str(r['y']),str(r['y'])) for r in catalog['events'])+'</nav>')
    for n,r in enumerate(catalog['events'],1):
        add(f'<article id="y{r["y"]}"><div>{image("art/h"+str(r["y"])+".webp")}')
        add(f'<code>01 · 07　/　F {r["rec"]}</code></div>')
        add('<div><small>'+h(r['time'])+'</small><h3>'+h(r['title'])+'</h3>')
        add('<p>'+h(r['text'])+'</p><p>'+h(r['more'])+'</p>'+tr(r))
        add('<p class="note">'+h(r['note'])+'</p><nav>'+page(r['page']))
        for shot in r['shots']:
            add(film(shot))
        for tag in r['refs']:
            add(link('#ref-'+tag,tag))
        add(link('#history','↑')+'</nav></div></article>')
    add('<h2 id="steps">26　建模 · Modelling · Modellbau</h2><aside>'
        '<p>按今天的工程拆解建模，工序与历史上实际施工的次序不同。</p>'
        '<p lang="en">These are steps in modelling today’s cathedral. The historical order is different.</p>'
        '<p lang="de">Die Schritte zeigen den Aufbau des heutigen Modells. Die historische Baufolge weicht davon ab.</p></aside>')
    add('<nav class="grid">'+''.join(link('#a'+str(r['n']),str(r['n']).zfill(2)) for r in catalog['steps'])+'</nav>')
    for r in catalog['steps']:
        k = r['key']
        shot = catalog['shots'][k]
        add(f'<article class="step" id="a{r["n"]}"><div>{image("color/"+k+".webp")}')
        add(f'<code>02　/　F {r["mark"]}</code></div>')
        add('<div><small>'+str(r['n']).zfill(2)+' / 26</small><h3>'+h(r['name'])+'</h3>')
        add('<p>'+h(r['how'])+'</p><p>'+h(r['check'])+'</p>'+tr(shot))
        add('<nav>'+page(r['page'])+page(r['detail'])+film(k)+link('#y'+str(r['year']),str(r['year']))+link('#steps','↑')+'</nav></div></article>')
    add('<h2 id="sources">95　资料 · Sources · Quellen</h2><ol>')
    for tag,(title,href,p,_) in catalog['sources'].items():
        add('<li id="ref-'+h(tag)+'"><b>'+h(tag)+'</b>　'+link(href,title)+'　'+page(p)+'</li>')
    add('</ol><nav>'+link('#top','↑　科隆大教堂 · Kölner Dom')+link(repo,'GitHub')+'</nav>')
    html = (Path(__file__).resolve().parent/'plain.html').read_text(encoding='utf8')
    (dest/'text.html').write_text(html.replace('<!--INDEX-->','\n'.join(body)),encoding='utf8')

