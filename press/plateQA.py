import pymupdf,sys,glob,json
from pathlib import Path
from sources import sources
d=pymupdf.open(sys.argv[1] if len(sys.argv)>1 else 'temp/plates.pdf')
assert len(d)==24 and len(d.get_toc())==24
assert [r[2]for r in d.get_toc()]==list(range(1,25))
print('Toc',len(d.get_toc()))
jumps=0;web=0
alltxt=[]
for i,p in enumerate(d):
    assert abs(p.rect.width-1683.78)<.05 and abs(p.rect.height-1190.55)<.05
    out=p.get_links()
    if i==1:assert [x['page']for x in out if x['kind']==1 and x['page']>=2][-22:]==list(range(2,24))
    if i>1:assert 1 in [x.get('page')for x in out]
    for x in out:
        if x['kind']==1:
            assert 0<=x['page']<24;jumps+=1
        elif x['kind']==2:
            assert any(v[1]==x['uri'] for v in sources.values()),x['uri']
            web+=1
        else:raise Exception(x)
    tx=p.get_text()
    assert '�'not in tx
    for bl in p.get_text('blocks'):
        assert p.rect.contains(pymupdf.Rect(*bl[:4])),(i+1,bl[:5])
    images=p.get_images(full=True)
    for img in images:assert img[2]>790 and img[3]>590,(i,img)
    alltxt.append(tx)
for s in ['科隆大教堂','144.58','86.25','157.22','唱诗班','Domplombe','Klaraglocke','1883','104','2026']:
    assert s in '\n'.join(alltxt),s
print('Pass',len(d),'pages',jumps,'jumps',web,'links',sum(len(t)for t in alltxt),'chars')
Path('temp/plpages.txt').write_text('\n'.join(alltxt))
