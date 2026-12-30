"""Open the GLBs in Three.js and check marker counts, clip durations and sample views on localhost."""
import argparse,contextlib,functools,http.server,json,threading,urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
THREE=HERE/'node_modules'/'three'
VIEWS={
 'Kran':[(0,0,141),(1,0,415),(2,0,946)],
 'Kran_Open':[(0,0,141),(1,0,415),(2,0,946)],
 'Dom':[(0,-1,1),(3,0,1441),(4,1,1849)],
 'Dom_Study':[(0,-1,1),(0,0,1441),(2,1,1849),(3,0,4513),(4,1,1849),(0,1,1020)]
}
class Read(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def translate_path(self,path):
        url=urllib.parse.urlsplit(path).path
        if url=='/check.html':return str(HERE/'check.html')
        if url in ('/glb/'+name+'.glb'for name in VIEWS):
            return str(Path(self.directory)/url[5:])
        if url.startswith('/three/')and url.endswith('.js'):
            p=(THREE/url[7:]).resolve()
            if p.is_relative_to(THREE.resolve())and p.is_file():return str(p)
        return str(HERE/'_unknown_')
    def send_head(self):
        if self.path=='/favicon.ico':
            self.send_response(204);self.end_headers();return
        return super().send_head()

@contextlib.contextmanager
def serve(root):
    handler=functools.partial(Read,directory=str(root.resolve()))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)as httpd:
        thread=threading.Thread(target=httpd.serve_forever,daemon=True)
        thread.start()
        try:yield f'http://127.0.0.1:{httpd.server_port}/'
        finally:httpd.shutdown();thread.join()

def check(browser,url,name,out):
    errs=[]
    tab=browser.new_page(viewport={'width':960,'height':832})
    tab.on('pageerror',lambda m:errs.append(str(m)[:250]))
    tab.on('console',lambda msg:errs.append(msg.text[:300])if msg.type=='error'else None)
    try:
        tab.goto(url+'check.html?f='+name,wait_until='domcontentloaded')
        tab.wait_for_function('!!(window.ready||window.fail)',timeout=300000)
        if tab.evaluate('window.fail || null')or errs:raise RuntimeError(errs)
        info=tab.evaluate('window.stats')
        reference=json.loads((HERE.parent/'evidence'/'exchange'/(name+'.three.json')).read_text(encoding='utf8'))
        if info!=reference['stats']:raise ValueError(info)
        canvas=tab.locator('canvas')
        reports=[]
        for j,key in enumerate(VIEWS[name]):
            shot=tab.evaluate('p=>window.capture(...p)',key)
            ref=reference['pictures'][j]
            if any(shot[k]!=ref[k]for k in ['v','t','f','visible'])or shot['triangles']<=0:raise ValueError(shot)
            print(name,j,shot,flush=True)
            reports.append(shot)
            canvas.screenshot(path=str(out/(name+'_'+str(j)+'.png')),timeout=90000)
        if errs:raise RuntimeError(errs)
        (out/(name+'.three.json')).write_text(json.dumps(dict(model=name,stats=info,pictures=reports),
              ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    finally:
        if errs:print(errs[:5],flush=True)
        tab.close()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--models',type=Path,default=Path('build/exchange/models'))
    ap.add_argument('--out',type=Path,default=Path('build/webgl-check'))
    ap.add_argument('--name',action='append',choices=VIEWS,help='One model, repeatable. Default: all.')
    ap.add_argument('--chrome',action='store_true',help='Use a local Chrome installation')
    args=ap.parse_args()
    if not (THREE/'build'/'three.module.js').is_file():ap.error('Run npm ci --ignore-scripts in exchange/')
    for name in args.name or VIEWS:
        if not (args.models/(name+'.glb')).is_file():ap.error('Missing '+name+'.glb')
    args.out.mkdir(parents=True,exist_ok=False)
    with serve(args.models)as url,sync_playwright()as pw:
        browser=pw.chromium.launch(channel='chrome'if args.chrome else None,headless=True,
            args=['--mute-audio','--disable-background-timer-throttling'])
        try:
            for name in args.name or VIEWS:check(browser,url,name,args.out)
        finally:browser.close()

if __name__=='__main__':main()
