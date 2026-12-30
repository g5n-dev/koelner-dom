"""Typeset the README vertical timeline from the already exported views.
Python 3.10+, Playwright with Chromium and cwebp. No changes to the .blend files.
"""
from pathlib import Path
import argparse,base64,tempfile
from playwright.sync_api import sync_playwright
from catalog import ART,ROOT,HERE,LANGS,rows,photo
from typeset import webp

YEARS=[313,873,1164,1248,1265,1322,1449,1525,1842,1860,1863,1876,1880,1945,1956,2026]
HEAD={
313:['罗马城里的主教','A bishop in Roman Cologne','Ein Bischof im römischen Köln'],
873:['旧堂祝圣','The Old Cathedral','Weihe des Alten Doms'],
1248:['哥特式新堂奠基','The foundation stone','Grundsteinlegung'],
1322:['高唱诗班祝圣','The choir is consecrated','Weihe des Hochchors'],
1449:['半座塔，两口钟','Bells in an unfinished tower','Glocken im halben Turm'],
1525:['漫长的停工','Work comes to a halt','Jahrhunderte im Rohbau'],
1842:['大教堂复工','Work resumes','Der Weiterbau beginnt'],
1860:['铁架先于拱顶','Iron before the vaults','Eisen vor den Gewölben'],
1863:['隔墙拆去','The wall comes down','Die Mauer fällt'],
1876:['从方塔到八角楼','From square to octagon','Vom Quadrat zum Achteck'],
1880:['双塔封顶','Both spires complete','Vollendung der Türme'],
1945:['九跨拱顶坍塌','Nine lost vaults','Neun verlorene Gewölbe'],
1956:['中殿重新开放','The nave reopens','Das Langhaus öffnet wieder'],
2026:['修复飞扶壁','Caring for the buttresses','Arbeit am Strebewerk'],
}
def make(a):
    root=a.out;root.mkdir(parents=True,exist_ok=True)
    def read(s):return s.read_text(encoding='utf-8')
    def uri(k):return (a.art/k).resolve().as_uri()
    with sync_playwright()as pw,tempfile.TemporaryDirectory()as p:
        wd=Path(p)
        br=pw.chromium.launch(args=['--allow-file-access-from-files'])
        q=br.new_page(viewport={'width':1440,'height':1024},device_scale_factor=1)
        code=read(HERE/'ribbon.html').replace('<title>',f'<base href="{HERE.as_uri()}/"><title>')
        transfer=read(HERE/'plate.html').split('function project(')[1].split('function fit(')[0]
        code+='<canvas id="ink" hidden></canvas><script>const by=k=>document.getElementById(k);function project('+transfer+'</script>'
        (wd/'proof.html').write_text(code,encoding='utf8')
        q.goto((wd/'proof.html').as_uri())
        q.evaluate('project',[[2304,1944],base64.b64encode((a.art/'traces.bin').read_bytes()).decode()])
        ink=wd/'gold.png'
        ink.write_bytes(base64.b64decode(q.evaluate("by('ink').toDataURL().split(',')[1]")))
        crest=read(ART.parent/'crest.svg')
        for lang in a.lang:
            i=LANGS.index(lang)
            data=[dict(y=r['y'],head=HEAD.get(r['y'],r['title'])[i],period=r['label'][i],
                       note=r['caption'][i],img=uri(f"{r['y']}.webp"),picture=uri(f"d{r['y']}.webp"))
                  for r in rows() if r['y']in YEARS]
            assert len(data)==len(YEARS)
            for mobile in (False,True):
                kind='mobile'if mobile else'wide'
                w=784 if mobile else 1440
                q.set_viewport_size({'width':w,'height':940})
                width,h,high=q.evaluate('lay',[data,i,kind,crest,ink.as_uri()])
                assert width==w and 3000<h<=16383,(w,width,h)
                png=wd/'page.png'
                q.screenshot(path=png,type='png',full_page=True,animations='disabled')
                name=root/f'timeline-{lang}{"-mobile" if mobile else ""}.webp'
                webp(png,name,89)
                print(name.name,width,h,high,name.stat().st_size,flush=True)
        br.close()
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--art',type=Path,required=True)
    cli.add_argument('--out',type=Path,default=ROOT/'docs'/'img')
    cli.add_argument('--lang',nargs='+',choices=LANGS,default=LANGS)
    make(cli.parse_args())
