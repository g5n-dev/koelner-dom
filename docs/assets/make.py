"""Typeset repository covers and animate the rendered stages.

Use Python 3.10+, Playwright Chromium and the cwebp/webpmux tools from libwebp.
All imagery comes from the Blender renders shipped with the portal.
"""
from pathlib import Path
import argparse
import csv
import subprocess
import tempfile
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'docs' / 'assets'
COVERS = {
    'zh': ['科隆大教堂', '一座大教堂的营建史'],
    'en': ['Cologne<br>Cathedral', 'An architectural history'],
    'de': ['Kölner Dom', 'Eine Baugeschichte'],
}
VIEWS = [
    (873, '旧堂祝圣', 'The Old Cathedral', 'Weihe des Alten Doms'),
    (1050, '从三廊到五廊', 'Two more aisles', 'Zwei weitere Seitenschiffe'),
    (1248, '哥特式新堂奠基', 'The foundation stone', 'Grundsteinlegung'),
    (1265, '七座小堂', 'Seven radiating chapels', 'Sieben Chorkapellen'),
    (1300, '外墙升高', 'The choir takes shape', 'Der Chor wächst'),
    (1322, '高唱诗班祝圣', 'Consecration of the choir', 'Weihe des Hochchors'),
    (1360, '南塔打基础', 'The south tower begins', 'Fundamente des Südturms'),
    (1449, '南塔与大钟', 'Bells for the south tower', 'Glocken für den Südturm'),
    (1525, '漫长的停工', 'Centuries of waiting', 'Jahrhunderte im Stillstand'),
    (1842, '复工奠基', 'Building resumes', 'Grundstein zum Weiterbau'),
    (1848, '侧廊合拢', 'The aisles connect', 'Verbundene Seitenschiffe'),
    (1855, '横厅立面', 'The transept façades', 'Die Querhausfassaden'),
    (1860, '架起铁屋架', 'The iron roof frame', 'Das eiserne Dachwerk'),
    (1863, '拆去隔墙', 'The partition comes down', 'Die Trennwand fällt'),
    (1868, '吊机退场', 'Removal of the old crane', 'Abbau des alten Krans'),
    (1876, '八角塔身', 'Octagonal tower stages', 'Achteckige Turmgeschosse'),
    (1880, '双塔封顶', 'The spires are finished', 'Die Türme sind vollendet'),
    (1945, '战后残迹', 'The war leaves its mark', 'Kriegsschäden'),
    (1956, '中殿重新开放', 'The nave reopens', 'Das Langhaus öffnet wieder'),
    (1971, '天使与星', 'Angels and the star', 'Engel und Stern'),
    (2026, '今日的修复工坊', 'Conservation today', 'Die Dombauhütte heute'),
]


def make(dest, engine):
    with (ROOT/'index'/'营建史年表.csv').open(encoding='utf-8-sig',newline='') as f:
        frame_ids = {int(r[2]):int(r[0]) for r in list(csv.reader(f))[1:]}
    dest.mkdir(exist_ok=True,parents=True)
    html = (BASE/'plates.html').read_text(encoding='utf8')
    html = html.replace('<!--MARK-->',(ROOT/'web'/'portal'/'crest.svg').read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        html = html.replace('<meta charset="utf-8">','<meta charset="utf-8"><base href="'+BASE.as_uri()+'/">')
        page = wd/'plates.html'
        page.write_text(html,encoding='utf-8')
        browser = engine.chromium.launch()
        tab = browser.new_page(viewport={'width':1440,'height':720},device_scale_factor=1)
        tab.goto(page.as_uri())
        for lang, pair in COVERS.items():
            tab.evaluate('render',[lang,pair])
            tab.screenshot(path=dest/('cover-'+lang+'.jpg'),type='jpeg',quality=93)
        tab.set_viewport_size({'width':1200,'height':576})
        cmd = ['webpmux']
        for year,*text in VIEWS:
            tab.evaluate('render',['time',[frame_ids[year],year,*text]])
            still = wd/(str(year)+'.webp')
            png = wd/'page.png'
            tab.screenshot(type='png',path=png)
            subprocess.run(['cwebp','-quiet','-q','85','-m','5',str(png),'-o',str(still)],check=True)
            wait = 2200 if year in (1322,1525,1880,1945,2026) else 1350
            cmd.extend(['-frame',str(still),'+'+str(wait)+'+0+0+0-b'])
        browser.close()
        subprocess.run(cmd+['-loop','0','-o',str(dest/'stages.webp')],check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=BASE.parent/'img')
    opts = parser.parse_args()
    with sync_playwright() as pw:
        make(opts.out,pw)
