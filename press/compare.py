"""Check a typeset volume against a reference. No pixels or text are written to the report."""
from pathlib import Path
import argparse,collections,json,hashlib
import pymupdf as pdf

def digest(data):return hashlib.sha256(data).hexdigest()
def links(p):
    def point(x):return list(map(float,x)) if isinstance(x,(pdf.Point,pdf.Rect))else x
    return [[point(a.get(k))for k in ('from','kind','page','to','uri','zoom')]for a in p.get_links()]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('ref',type=Path)
    ap.add_argument('new',type=Path)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--scale',type=float,default=.64,help='Points to pixel scale for full-page comparisons')
    arg=ap.parse_args()
    if arg.scale<=0:raise ValueError('Invalid scale')
    a,b=map(pdf.open,[arg.ref,arg.new])
    if a.get_toc()!=b.get_toc()or len(a)!=len(b):raise ValueError('Different outlines or page count')
    diff=collections.defaultdict(list)
    stats=collections.Counter()
    pages=[]
    for i,(p,q)in enumerate(zip(a,b),1):
        if p.rect!=q.rect:diff['size'].append(i)
        if p.get_text()!=q.get_text():diff['text'].append(i)
        lp=links(p)
        if lp!=links(q):diff['links'].append(i)
        stats['internalLinks']+=sum(row[1]==pdf.LINK_GOTO for row in lp)
        stats['externalLinks']+=sum(row[1]==pdf.LINK_URI for row in lp)
        def images(x):
            return [([*obj['bbox']],obj['width'],obj['height'],obj['digest'])for obj in x.get_image_info(hashes=True)]
        ip=images(p)
        if ip!=images(q):diff['images'].append(i)
        stats['imagePlacements']+=len(ip)
        def raster(page):
            im=page.get_pixmap(matrix=pdf.Matrix(arg.scale,arg.scale),alpha=False,annots=False)
            return digest(im.samples_mv)
        cls=raster(p)
        if cls!=raster(q):diff['raster'].append(i)
        if p.read_contents()!=q.read_contents():diff['operators'].append(i)
        pages.append(cls)
        if i%15==0:print('Checked',i,'/',len(a),flush=True)
    report=dict(pages=len(a),outlines=len(a.get_toc()),**stats,differences=dict(diff),
                renderScale=arg.scale,pagesDigest=digest(('\n'.join(pages)).encode('ascii')))
    if arg.out:
        if arg.out.suffix!='.json':raise ValueError(arg.out)
        arg.out.write_text(json.dumps(report,indent=1)+'\n',encoding='utf-8')
    print(json.dumps(report))
    a.close();b.close()
    if set(diff)-{'operators'}:raise SystemExit(1)
if __name__=='__main__':main()
