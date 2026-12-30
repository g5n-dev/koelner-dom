"""Typeset the fixed-camera sequence. Chromium rasterises the text and linework."""
import base64,argparse,subprocess,tempfile,os
from catalog import *
from playwright.sync_api import sync_playwright

SIZE={'wide':(1536,880),'mobile':(792,1068),'card':(800,764)}
def webp(src,out,q=87):
    subprocess.run(['cwebp','-quiet','-metadata','none','-q',str(q),'-m','5',str(src),'-o',str(out)],check=True)

def set_up(browser,wd,image,tracing,mode,scale):
    html=(HERE/'plate.html').read_text(encoding='utf8')
    html=html.replace('<!--CREST-->',(ART.parent/'crest.svg').read_text(encoding='utf8'))
    html=html.replace('<title>',f'<base href="{HERE.as_uri()}/"><title>')
    dest=wd/'exhibit.html'
    dest.write_text(html,encoding='utf8')
    width,height=SIZE[mode]
    p=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=scale)
    p.on('pageerror',lambda error:print('error',error,flush=True))
    p.goto(dest.as_uri())
    key=json.loads((image/'station.json').read_text(encoding='utf8'))
    lines=base64.b64encode((tracing/'traces.bin').read_bytes()).decode()
    p.evaluate('project',[key['render'],lines])
    return p,key

def run(mode,lang,browser,wd,a,items):
    series=[x['y']for x in items]
    out=a.out/mode/lang;out.mkdir(parents=True,exist_ok=True)
    tab,key=set_up(browser,wd,a.plates,a.tracing,mode,a.scale)
    frames=[]
    for row in items:
        y=row['y']
        if a.years and y not in a.years:continue
        image=(a.plates/f'{y}.png').resolve()
        if not image.exists() and a.draft:image=(a.plates/'1880.png').resolve()
        detail=photo(row,a.stills)
        for src in (image,detail):
            if not src.exists():raise FileNotFoundError(src)
        i=LANGS.index(lang)
        result=tab.evaluate('lay',[row,series,i,mode,image.as_uri(),detail.as_uri(),CHAPTERS[row['chapter']][i],key['ortho_scale']])
        print(mode,lang,y,*[round(d,1)for d in result],flush=True)
        shot=out/f'{y}.png'
        if a.audit:continue
        tab.screenshot(path=shot,type='png',animations='disabled')
        final=shot.with_suffix('.webp')
        webp(shot,final,90 if mode=='card' else a.quality)
        if not a.png:shot.unlink()
        t=3100 if y in (1322,1525,1880,1945,2026) else 2130 if y in SAMPLES else 1720
        frames.extend(['-frame',str(final),'+'+str(t)+'+0+0+0-b'])
    tab.close()
    if frames and not a.years and not a.draft and mode!='card':
        output=a.out/(mode+'-'+lang+'.webp')
        subprocess.run(['webpmux',*frames,'-loop','0','-o',str(output)],check=True)
        print(output.name,output.stat().st_size,flush=True)
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['plates','tracing','stills','out']:cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--languages',nargs='+',default=LANGS,choices=LANGS)
    cli.add_argument('--modes',nargs='+',default=list(SIZE),choices=list(SIZE))
    cli.add_argument('--quality',type=int,default=84)
    cli.add_argument('--years',nargs='+',type=int)
    cli.add_argument('--audit',action='store_true')
    cli.add_argument('--draft',action='store_true')
    cli.add_argument('--png',action='store_true')
    cli.add_argument('--scale',type=float,default=1.)
    a=cli.parse_args()
    with sync_playwright() as pw,tempfile.TemporaryDirectory()as d:
        browser=pw.chromium.launch(args=['--allow-file-access-from-files'])
        for mode in a.modes:
            for lang in a.languages:run(mode,lang,browser,Path(d),a,rows())
        browser.close()
if __name__=='__main__':main()
