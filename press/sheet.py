from printkit import *
from sources import sources
from studies import bells
from dates import F
from PIL import Image
import math
class Plate(Page):
 def __init__(self,c,n,title,sub,scale=0,note='',refs='',key='',dark=False):
    super().__init__(c,594,420,mm)
    self.n=n;self.dark=dark
    self.pp=DEEP if dark else PAPER;self.fg=CREAM if dark else INK
    self.hl=GOLD if dark else RUST;self.mute=SMOKE if dark else MUTE
    self.hair='#526971' if dark else THIN
    self.bg(self.pp);self.c.bookmarkPage('pl'+str(n));self.c.addOutlineEntry(f'{n:02d}   '+title,'pl'+str(n),level=0,closed=False)
    if n==1:return
    self.text(19,16.8,'K Ö L N E R   D O M     /     1248 – 1880','GB',13.7,self.hl,s=.55)
    self.text(19,31.4,title,'S',28,self.fg,s=1.1)
    self.text(575,16.6,'KÖLN   /   ARCHITEKTURSTUDIEN     ·     A2','M',9.6,self.mute,'r',s=.72)
    self.text(575,30.9,f'{n:02d}  /  24','M',16,self.hl,'r',s=.61)
    self.text(297,30.9,sub,'GB',17,self.fg,'c',s=1.24)
    self.line(19,38.2,575,38.2,self.fg,.29)
    self.line(19,380,575,380,self.fg,.29)
    self.text(19,389.6,'科隆大教堂    /    建筑图集','NM',12.2,self.fg,s=.1)
    self.text(19,398.4,'三维模型投影    ·    非实测施工图','N',9.7,self.mute)
    self.line(86,385,86,400,self.hair,.18)
    self.text(93,389.6,key,'NM',11.9,self.fg,s=.14,w=201)
    self.text(93,398.4,note,'N',10.5,self.mute,w=202)
    self.line(302,385,302,400,self.hair,.18)
    self.text(309,389.6,'查阅原文','NM',10.8,self.fg)
    x=309
    for k in refs.split():
        label,url=sources[k]
        w=self.text(x,398.4,k,'M',10.4,self.hl,s=.11)
        self.link(url,x-1,392.3,w+2,8.6,True)
        x+=w+4.65
    assert x<413,(n,x)
    self.line(411,385,411,400,self.hair,.18)
    if scale:
        self.text(419,389.6,f'1 ∶ {scale}','NM',12.1,self.fg)
        self.text(419,398.4,'原幅比例','N',9.7,self.mute)
        self.bar(465,397,scale)
    else:
        self.text(419,389.6,('图集导航' if n==2 else '轴测示意' if n in (14,24) else '多比例图版'),'NM',11.6,self.fg)
        self.text(419,398.4,('左上角返回' if n==2 else '比较形态与位置' if n in (14,24) else '各图下方另注'),'N',9.7,self.mute)
        self.text(505,389.6,'按 A2 原尺寸输出','NM',11.5,self.fg)
        self.text(505,398.4,'缩印后请以标注数值为准','N',9.7,self.mute)
    if n!=2:self.link('pl2',17,10,80,24)
    if n>2:self.link('pl'+str(n-1),524,24,25,12)
    if n<24:self.link('pl'+str(n+1),550,24,25,12)
    for x,dx in ((12.5,1),(581.5,-1)):
        for y,dy in ((12.7,1),(407.3,-1)):
            self.line(x,y,x+3*dx,y,self.mute,.14);self.line(x,y,x,y+3*dy,self.mute,.14)
 def bar(self,x,y,r):
    size={10:.2,20:.5,25:.5,50:1,100:2,125:2.5,150:3,200:5,250:5,300:5,400:10,500:10,600:10,750:15,800:20,1000:20}.get(r,r*.02)
    dx=size*1000/r
    m=4 if dx>21 else 5;h=1.63
    for j in range(m):
        self.rect(x+j*dx,y-h,dx,h,self.fg if j%2==0 else self.pp,self.fg,.18)
        if j==0:self.rect(x+dx/2,y-h,dx/2,h,self.pp,self.fg,.18)
    for i in range(m+1):
        u=f'{i*size:g}'+(' m' if i==m else '')
        self.text(x+dx*i,y-4.79,u,'M',9.6,self.mute,'c')
 def pic(self,name,x,y,w=None,h=None,r=None,mode=None,cen=True,clip=None):
    mode=mode or ('night' if self.dark else 'print')
    z=json.load(open(DATA/'lineart'/(name+'.json'),encoding='utf-8'))
    filename='platepic/'+name+'_'+mode+'.jpg'
    if r:
        w=z['w']/z['dpi']*1000/r
        h=z['h']/z['dpi']*1000/r
    if w is None:w=h*z['w']/z['h']
    if h is None:h=w*z['h']/z['w']
    if cen:x-=w/2;y-=h/2
    if clip:self.clip(*clip)
    self.image(filename,x,y,w,h)
    if clip:self.unclip()
    a,b=z['m'][:2]
    def pos(x0,y0,z0):
        return (x+(.5+a[0]*x0+a[1]*y0+a[2]*z0+a[3])*w/z['w'],y+(.5+b[0]*x0+b[1]*y0+b[2]*z0+b[3])*h/z['h'])
    pos.box=(x,y,w,h)
    return pos
 def dim(self,a,b,y,txt,u=None,v=None,c=None,z=11.8):
    c=c or self.hl
    if a>b:a,b=b,a;u,v=v,u
    for x,h in ((a,u),(b,v)):
        self.line(x,y-2.15,x,y+2.15,c,.23)
        if h!=None:self.line(x,h+(1.4 if y>h else -1.4),x,y,c,.154)
        self.line(x-1.19,y+1.21,x+1.19,y-1.21,c,.44)
    mid=(a+b)/2;d=width(txt,'M',z)/self.U/2+2.6
    assert mid-a>d,(txt,a,b)
    self.line(a-2.8,y,mid-d,y,c,.239)
    self.line(mid+d,y,b+2.8,y,c,.239)
    self.text(mid,y+1.5,txt,'M',z,c,'c')
 def vdim(self,a,b,x,txt,u=None,v=None,c=None,z=11.8):
    c=c or self.hl
    if a>b:a,b=b,a;u,v=v,u
    for y,h in ((a,u),(b,v)):
        self.line(x-2.15,y,x+2.15,y,c,.23)
        if h!=None:self.line(h+(1.4 if x>h else -1.4),y,x,y,c,.154)
        self.line(x-1.15,y+1.2,x+1.15,y-1.2,c,.445)
    mid=(a+b)/2;d=width(txt,'M',z)/self.U/2+2.6
    assert mid-a>d,(txt,a,b)
    self.line(x,a-2.8,x,mid-d,c,.23)
    self.line(x,mid+d,x,b+2.8,c,.23)
    self.text(x+1.38,mid,txt,'M',z,c,'c',rot=90)
 def tick(self,x0,y,x1,txt,c=None,dx=0):
    c=c or self.hl
    sign=1 if x1>=x0 else -1
    self.line(x0,y,x1,y,c,.234)
    self.path([(x1+1.6*sign,y),(x1-1.6*sign,y-2.8),(x1+4.8*sign,y-2.8)],c,.16,c,True)
    a='l'if sign==1 else 'r';self.text(x1+sign*6.4+dx,y+.04,txt,'M',11.25,c,a)
 def pin(self,x,y,txt,rad=3.86,c=None):
    self.circle(x,y,rad,self.pp,self.hl,.24)
    self.text(x,y+1.16,txt,'M',10 if len(txt)<3 else 9.1,c or self.hl,'c')
 def label(self,pt,x,y,t,k='NM',z=12.4,c=None):
    c=c or self.hl
    a,b=pt
    sign=1 if x>=a else -1
    u=x-sign*3.2;m=y-1.41;d=min(abs(a-u)*.77,abs(m-b))
    self.circle(a,b,.881,c)
    self.path([(a,b),(a+sign*d,m),(u,m)],c,.22)
    self.text(x,y,t,k,z,c,'l' if sign>0 else 'r')
 def sub(self,x,y,cod,t,extra='',w=0,sz=17.2):
    tag=self.text(x,y,cod,'M',12.4,self.hl,s=.19)
    self.text(x+tag+4.8,y,t,'S',sz,self.fg,s=.1)
    if extra:self.text(x+w,y,extra,'M',10.9,self.mute,'r',s=.14)
 def cap(self,x,y,w,n,t,note,sub='',fz=12.75):
    self.sub(x,y,n,t,sub,w)
    self.line(x,y+4,x+w,y+4,self.hair,.173)
    return self.lines(x,y+13.02,w,note,'N',fz,self.mute,lead=fz/mm*1.69)
 def compass(self,x,y,k=1):
    self.text(x,y-14.8*k,'N','GB',15*k,self.fg,'c')
    self.path([(x-3.01*k,y+6*k),(x,y-11*k),(x+3.01*k,y+6*k),(x,y+3.48*k)],self.fg,.206,None,True)
    self.path([(x,y-11*k),(x+3.01*k,y+6*k),(x,y+3.48*k)],self.fg,.17,self.fg,True)
    self.line(x,y-9*k,x,y+10.69*k,self.fg,.21)
    self.circle(x,y+2.5*k,4.62*k,b=self.fg,lw=.18)
 def keybox(self,x,y,title,desc,w=145):
    self.text(x,y,title,'S',19.3,self.fg,s=.16)
    return self.lines(x,y+11.9,w,desc,'N',13.3,self.mute,8)
 def rule(self,x,y,l):self.line(x,y,x+l,y,self.hair,.15)
 def done(self):
    self.c.showPage()
    print(f'Plate {self.n:02d}',flush=True)
