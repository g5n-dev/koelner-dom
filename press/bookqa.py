from book.plan import *
import collections,sys
import pymupdf as pdf
a=Path(sys.argv[1]if len(sys.argv)>1 else 'temp/dombook.pdf')
meta=json.loads(Path(str(a)+'.json').read_text())
d=pdf.open(a)
assert len(d)==len(plan)==len(d.get_toc())==235
assert list(meta)==list(plan)
for i,(level,title,num)in enumerate(d.get_toc()):
    info=plan[keys[i]]
    assert num==i+1 and level==info['level']+1 and title==info['title']
bad=[];usage=collections.defaultdict(list);used=collections.Counter();embed=collections.Counter()
ols=[];badlinks=[];alllinks=0;allext=[];pics=collections.Counter()
fs={};text=''
def collide(a,b,req=1):
 x=min(a[2],b[2])-max(a[0],b[0]);y=min(a[3],b[3])-max(a[1],b[1])
 return x>req and y>req
for i,p in enumerate(d):
 key=keys[i];q=meta[key]
 pics.update(q['pics'])
 for r in q.get('cites',[]):usage[r].append(i+1)
 for ix,ext,tp,nm,*_ in p.get_fonts():fs[ix]=ext,tp,nm
 if p.rect.width!=1080 or p.rect.height!=764:bad.append(('size',i+1))
 lv=p.get_links();targets=[keys[l['page']] for l in lv if l['kind']==1]
 exts=[l['uri']for l in lv if l['kind']==2]
 alllinks+=len(targets);allext+=exts
 extref=[sources[e][1]for e in q['sources']]
 if targets!=q['links']:bad.append(('page-link',i+1))
 for v,u in zip(extref,exts):
    if u!=v:bad.append(('bad-url',i+1,v,u))
 if len(exts)!=len(extref)or len(lv)!=len(targets)+len(exts):bad.append(('no-url',i+1))
 for j,l in enumerate(lv):
    for prev in lv[:j]:
        if l.get('page',9999)!=prev.get('page',9999) and collide(l['from'],prev['from'],3):
            badlinks.append((i+1,prev.get('page',0)+1,l.get('page',0)+1,list(round(v,1)for v in prev['from']),list(round(v,1)for v in l['from'])))
 txt=p.get_text('dict',flags=0)
 spans=[]
 for bl in txt['blocks']:
    for li in bl['lines']:
        for s in li['spans']:
            t=s['text'];f=s['font'];y=s['origin'][1];z=s['size']
            if not t.strip():continue
            if '\ufffd'in t:bad.append(('missing',i+1,t))
            x0,_,x2,_=s['bbox']
            text+=t;used[f]+=len(t)
            if not (-1<=x0 and x2<=1081 and 2<y<762):bad.append(('outside',i+1,t,x0,x2,y))
            if li['dir'][0]>.999:
                b=(x0,y-z*.784,x2,y+z*.077)
                for e,v in spans:
                    if collide(b,e,1.5):
                        ols.append((i+1,t[:24],v[:24],list(map(round,b)),list(map(round,e))))
                spans.append((b,t))
for ix,(ext,tp,nm)in fs.items():
    fmt=nm.split('+')[-1]
    if ext=='n/a':
        assert fmt not in used
        continue
    assert len(d.extract_font(ix)[3])>150
    embed[fmt]+=1
print('book size',a.stat().st_size,'pages',len(plan),'links',alllinks,len(allext),len(usage),'pics',sum(pics.values()),len(pics),'text',len(text),'han',len(re.findall('[一-龥]',text)))
print('issues',len(bad),len(ols),len(badlinks))
print('fonts',used,embed)
for ar in (bad,ols,badlinks):
    print('===',len(ar))
    for u in ar[:22]:print(u)
Path('temp/textissues.json').write_text(json.dumps(dict(bad=bad,ols=ols,badlinks=badlinks),ensure_ascii=False,indent=2))
assert len(allext)==len(usage)==len(sources)and len(bad)==0
assert all(any(v in k for k in embed)for v in used)
print('PASS')

