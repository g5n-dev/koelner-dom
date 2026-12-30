from printkit import *
from book.plan import *
from reportlab import rl_config
from PIL import Image
import time
W,Hh=1080,764
X=50;R=1030;PW=R-X
WINE='#782F22';ALGAE='#18534F';FAWN='#CA9757';TAUPE='#E7E1D2';PURE='#FFFCF5';BRASS='#E8B36E'
RULE='#BDD0C9';SHADOW='#152F3E';DLINE='#42606C';SOFT='#C1D1CF';FROST='#F0EFE6';TERR='#B95230'
rl_config.useA85=False
rl_config.warnOnMissingFontGlyphs=1
metadata={};registered={}
def draws(n):
 def accept(cb):registered[n]=cb;return cb
 return accept
def fitzsize(t,k,w,z,limit,minimum=None,track=0):
   if not minimum:minimum=z*.88
   while len(wrap(t,w,k,z,track))>limit and z>=minimum:z-=.13
   return z
def im(k):
 if k[0]=='@':return 'bookimg/'+k[1:]+'.jpg'
 if k[0]=='!':return 'buildpic/'+k[1:]+'.jpg'
 if k[0]=='$':return k[1:]
 return 'pdfimg/'+k+'.jpg'
@lru_cache(None)
def dims(path):
 with Image.open(path)as f:return f.size
class P(Page):
 def __init__(self,can,q,bare=False):
    super().__init__(can,W,Hh)
    self.q=q;self.key=q['key'];self.number=q['ix'];self.run=metadata[self.key]={'ix':self.number,'title':q['title'],'pics':[],'links':[],'sources':[],'text':[]}
    self.light(False);self.skip=bare
 def light(self,dark):
    self.dark=dark;self.fg=FROST if dark else INK;self.silver=SOFT if dark else MUTE;self.gold=BRASS if dark else RUST
    self.accent='#A8D4C4' if dark else TEAL;self.rule=DLINE if dark else THIN;self.paper=DEEP if dark else PAPER
 def start(self,dark=False,bg=True):
    self.light(dark)
    if bg:self.bg(self.paper)
 def text(self,x,y,t,k='N',z=12,c=INK,a='l',s=0,rot=0,w=None,minimum=.78):
    if not str(t):return 0
    self.run['text'].append(str(t))
    return super().text(x,y,t,k,z,c,a,s,rot,w,minimum)
 def go(self,k,x,y,w,h):
    assert k in plan,(self.key,k)
    assert x>=-.05 and y>=-.05 and x+w<=W+.1 and y+h<=Hh+.1,(self.key,k,x,y,w,h)
    self.run['links'].append(k)
    if not self.skip:self.link(k,x,y,w,h)
 def web(self,key,x,y,w,h):
    self.run['sources'].append(key)
    if not self.skip:self.link(sources[key][1],x,y,w,h,True)
 def frame(self,k,x,y,w,h,method='cover',u=.5,v=.5,bg=None,goto=None):
    f=im(k);self.run['pics'].append(k)
    a,b=dims(f)
    rat=(max if method=='cover' else min)(w/a,h/b)
    iw=rat*a;ih=rat*b
    if bg:self.rect(x,y,w,h,bg)
    if method=='cover':self.clip(x,y,w,h)
    self.image(f,x+(w-iw)*u,y+(h-ih)*v,iw,ih)
    if method=='cover':self.unclip()
    if goto:self.go(goto,x,y,w,h)
    return iw,ih
 def chevron(self,x,y,d=1,col=None,r=4):
    self.path([(x-r*d,y-r),(x,y),(x-r*d,y+r)],col or self.gold,1.04)
 def arrow(self,x,y,l,col=None,bend=0):
    col=col or self.gold
    self.line(x,y,x+l,y,col,1.1)
    self.chevron(x+l,y,1 if l>0 else-1,col,4)
 def head(self,add='',label=None,py=36):
    q=self.q
    self.flower(X+9,py-4.8,9.45,self.gold,.76)
    self.text(X+30,py,'KÖLNER DOM','GB',15.1,self.fg,s=1.5)
    self.line(228,py-12,228,py+1.5,self.rule,.68)
    self.text(245,py-.44,q['sec'],'M',12.6,self.gold)
    self.text(279,py-.44,label or q['rubric'],'NB',12.35,self.fg,s=.74)
    if add:
        x=279+spacing(label or q['rubric'],'NB',12.35,.74)
        self.line(x+14,py-4.85,x+36,py-4.85,self.rule,.7)
        self.text(x+50,py-.44,add,'NM',12.1,self.silver,s=.7,w=726-x)
    self.go('start',48,18,166,26)
    self.go(q['root'],236,18,290,26)
    for i,(nm,target)in enumerate([('总目录','index'),('本章',q['root']),('专题','tracks'),('文献','refs')]):
        x=809+i*65
        if i:self.line(x-17.5,py-10,x-17.5,py+.4,self.rule,.57)
        self.text(x,py-.74,nm,'NM',11.75,self.accent,s=.6)
        self.go(target,x-5,py-16,48,23)
    self.line(X,54.5,R,54.5,self.rule,.6)
 def foot(self,refs=(),label='',target=None,extra=''):
    if type(refs)==str:refs=refs.split()
    self.run['cites']=list(refs)
    self.line(X,710,R,710,self.rule,.6)
    x=X;y=740
    if refs:
        self.text(X,y-.9,'出处','NB',11.8,self.silver,s=1.3)
        self.go('refs',X-3,722,33,24)
        x+=44
        for k in refs:
            l=self.text(x,y-.25,k,'M',12.65,self.accent,s=.22)
            self.line(x,744,x+l,744,self.accent,.48)
            self.go(REF[k],x-4,723,l+8,24);x+=l+15
        if label:
            self.line(x+3,728,x+3,741,self.rule,.68);x+=21
    if label:
        w=self.text(x,y-.96,label,'NM',11.36,self.silver,s=.46,w=762-x)
        if target:self.go(target,x-5,721,w+10,25)
    if extra:self.text(844,y-1,extra,'NM',11.25,self.gold,'r',.58,w=176)
    self.line(869,725.8,869,741.2,self.rule,.66)
    self.chevron(895.5,733.4,-1,self.accent,4.3)
    self.text(953,740.7,pageof(self.key),'GB',22.44,self.fg,'c',1)
    self.chevron(1028,733.4,1,self.accent,4.3)
    self.go(keys[(self.number-2)%len(keys)],881,716.5,39,34)
    self.go('index',922,717,61,32)
    self.go(keys[self.number%len(keys)],996,717,43,33)
 def header(self,title,tag='',sub='',right='',dark=False,head=True):
    self.start(dark)
    if head:self.head(tag)
    self.text(X,113,title,'S',34,self.fg,s=1.04,w=700 if right else 980)
    if sub:self.text(X,144,sub,'NM',14.8,self.silver,s=.26,w=960)
    if right:self.text(R,111,right,'M',13.8,self.gold,'r',.5,w=310)
 def chip(self,k,x,y,w,txt=None,prefix=None,col=None,size=14.2):
    p=plan[k];col=col or self.accent
    n=txt or p['label']
    b=x
    if prefix:
        b+=self.text(x,y,prefix,'M',size*.95,self.gold)+13
    self.text(b,y,n,'NM',size,col,s=.24,w=w-(b-x)-54)
    self.text(x+w-17,y,pageof(k),'M',size*.94,col,'r')
    self.chevron(x+w-1,y-size*.33,1,col,3.6)
    self.go(k,x-1,y-size-4,w+4,size+12)
 def htag(self,x,y,n,t,w=None):
    a=self.text(x,y,n,'M',12.15,self.gold,s=.36)
    self.line(x+a+13,y-4.5,x+a+35,y-4.5,self.rule,.59)
    self.text(x+a+47,y-.2,t,'NB',12.02,self.accent,s=.68,w=w-a-47 if w else None)
 def stack(self,x,y,w,items,face='SL',size=16.3,col=None,lead=26,margin=10,limit=0):
    for j,it in enumerate(items):
        if j:y+=margin
        y=self.lines(x,y,w,it,face,size,col or self.fg,lead)
    if limit:assert y-lead<=limit,(self.key,round(y-lead,2),limit)
    return y
 def ruler(self,x,y,w,s=4):
    for i in range(s):
        self.rect(x+i*w/s,y,w/s,4.8,self.fg if i%2==0 else None,self.fg,.6)
def run():
    import argparse
    opt=argparse.ArgumentParser()
    opt.add_argument('pages',nargs='*');opt.add_argument('--out',default='temp/dombook.pdf')
    opt.add_argument('--check',action='store_true',help='all pages without PDF generation')
    opt.add_argument('--allow',action='store_true')
    a=opt.parse_args()
    now=time.time()
    dest=a.out;subset=set()
    for item in a.pages:
        if item.startswith(':'):
            subset.update(k for k in plan if plan[k]['method']==item[1:])
        elif item.startswith('#'):
            lo,hi=map(int,item[1:].split('-'));subset.update(keys[lo-1:hi])
        else:
            assert item in plan,item
            subset.add(item)
    if subset and dest=='temp/dombook.pdf':dest='temp/sample.pdf'
    Path(dest).parent.mkdir(exist_ok=True,parents=True)
    c=canvas.Canvas(dest,pagesize=(W,Hh),pageCompression=1,lang='zh-CN')
    c.setTitle(BOOK_TITLE)
    c.setSubject('三维建筑图像、科隆主教座堂营建史、工艺与建模过程')
    c.setKeywords('科隆, Kölner Dom, Cologne Cathedral, 建筑史, Blender, Baugeschichte, Dombauhütte')
    c.setAuthor('科隆大教堂  /  建筑研究与数字重建')
    c.setViewerPreference('DisplayDocTitle','true')
    if a.check:
        P.image=lambda *args:None
    for k,q in plan.items():
        if subset and k not in subset:continue
        fn=q['method']
        if fn not in registered:
            if a.allow:continue
            raise RuntimeError('Missing '+fn)
        c.bookmarkPage(k)
        if not subset and not a.allow:c.addOutlineEntry(q['title'],k,level=q['level'],closed=q['level']<2)
        p=P(c,q,subset or a.allow)
        try:
            registered[fn](p,q['data'])
        except Exception:
            print('Page failure',k,q['ix'],fn)
            raise
        c.showPage()
    print('pages',len(metadata),'missing',sorted(missing),'elapsed',round(time.time()-now,1),flush=True)
    Path(dest+'.json').write_text(json.dumps(metadata,ensure_ascii=False))
    assert not missing,sorted(missing)
    if not a.check:
        c.save()
        print('written',dest,Path(dest).stat().st_size,round(time.time()-now,1))
