from edition import font_file,DATA
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
from functools import lru_cache
from math import pi,sin,cos,hypot,sqrt,atan2,tau
import re,json,os,sys
fontkeys={'S':'KDserif650','SB':'KDserif750','SL':'KDserif500','N':'KDsans400','NM':'KDsans520','NB':'KDsans650','G':'KDgaramond500','GB':'KDgaramond600','M':'mono'}
@lru_cache(None)
def font(k):
 f=TTFont(k,str(font_file(fontkeys[k])))
 pdfmetrics.registerFont(f)
 return f
@lru_cache(None)
def width(t,k,size):
 font(k)
 return pdfmetrics.stringWidth(t,k,size)
missing=set()
def check(t,k):
 fw=font(k).face.charWidths
 for c in t:
    if ord(c)not in fw and c>' ':missing.add((k,c))
def spacing(t,k,z,s):
 return width(t,k,z)+(len(t)-1)*s if t else 0.
def wrap(t,n,f,z,track=0,balance=False):
 # Keep Latin tokens together. Avoid punctuation at the left edge or an opening quote at the end.
 tokens=re.findall(r"[a-zA-ZÀ-ž0-9_±+−%®°–./×²³=\-]+|.",t)
 lines=[];line=''
 start='、。，；：〉》）】”’！？.,)°%～…'+'」』'
 for u in tokens:
    if not line and u==' ':continue
    if line and spacing(line+u,f,z,track)>n+.021:
        mv=''
        ban='《〈（【‘“「『('
        if u[0] in start and len(line)>1:
            m=re.search('[A-Za-z0-9.]+$|.$',line)
            mv=m.group(0);line=line[:-len(mv)]
        while line and line[-1]in ban:mv=line[-1]+mv;line=line[:-1]
        lines.append(line.rstrip());line=mv+u.lstrip()
    else:line+=u
 if line.strip():lines.append(line.strip())
 if balance and len(lines)>1 and spacing(lines[-1],f,z,track)<.24*n:
    l=lines[-2];u=lines[-1]
    cut=next((j for j in range(len(l)-1,max(1,len(l)//2),-1) if l[j]in '，。？！' and j<len(l)-3),None)
    if cut is not None and spacing(l[cut+1:]+u,f,z,track)<n:
        lines[-2]=l[:cut+1];lines[-1]=(l[cut+1:]+u).strip()
 return lines
INK='#112F3A';DEEP='#0E2431';PAPER='#F7F4EB';RUST='#9C4525';TEAL='#226764';MUTE='#536C70';THIN='#AEB8B3';GOLD='#DFAD6E';CREAM='#F7E7CA';SMOKE='#97B5BB';BLUE='#44687A'
@lru_cache(None)
def clr(v):return HexColor(v)
class Page:
 def __init__(self,c,w,h,unit=1):
    self.c=c;self.W=w;self.H=h;self.U=unit;self.number=c.getPageNumber()
 def col(self,c):self.c.setFillColor(clr(c))
 def ink(self,c,lw):self.c.setStrokeColor(clr(c));self.c.setLineWidth(lw*self.U)
 def rect(self,x,y,w,h,c=None,b=None,lw=.19):
    q=self.c;u=self.U
    if c:self.col(c)
    if b:self.ink(b,lw)
    q.rect(x*u,(self.H-y-h)*u,w*u,h*u,stroke=b is not None,fill=c is not None)
 def line(self,x,y,xx,yy,c=INK,lw=.19,dash=None):
    q=self.c;u=self.U
    self.ink(c,lw)
    if dash:q.setDash([a*u for a in dash],0)
    q.line(x*u,(self.H-y)*u,xx*u,(self.H-yy)*u)
    if dash:q.setDash()
 def path(self,pts,c=INK,lw=.18,fill=None,closed=False):
    q=self.c;u=self.U
    if c:self.ink(c,lw)
    if fill:self.col(fill)
    p=q.beginPath()
    for i,(x,y)in enumerate(pts):
        (p.lineTo if i else p.moveTo)(x*u,(self.H-y)*u)
    if closed:p.close()
    q.drawPath(p,stroke=bool(c),fill=bool(fill))
 def circle(self,x,y,r,fill=None,b=None,lw=.18):
    q=self.c;u=self.U
    if b:self.ink(b,lw)
    if fill:self.col(fill)
    q.circle(u*x,(self.H-y)*u,r*u,stroke=bool(b),fill=bool(fill))
 def text(self,x,y,t,k='N',z=12,c=INK,a='l',s=0,rot=0,w=None,minimum=.78):
    t=str(t);q=self.c;u=self.U
    check(t,k)
    l=spacing(t,k,z,s)
    if w!=None and l>w*u:
        a0=(w*u-s*(len(t)-1))/width(t,k,z)
        assert a0>minimum,(self.number,t,round(a0,2))
        z*=a0;l=spacing(t,k,z,s)
    off=0 if a=='l' else l if a=='r' else l/2
    if not rot and (x*u-off<-.1 or x*u-off+l>self.W*u+.1):raise ValueError((self.number,t,'overset',x,l))
    q.saveState();self.col(c)
    q.translate(x*u,(self.H-y)*u)
    if rot:q.rotate(rot)
    b=q.beginText(-off,0);b.setFont(k,z);b.setCharSpace(s);b.textOut(t);b.setCharSpace(0);q.drawText(b);q.restoreState()
    return l/u
 def lines(self,x,y,w,t,k='N',z=12,c=INK,lead=None,s=0,balance=True,limit=0):
    if lead is None:lead=1.68*z/self.U
    ls=wrap(t,w*self.U,k,z,s,balance)
    if limit:assert len(ls)<=limit,(self.number,t,len(ls),limit)
    for i,tx in enumerate(ls):self.text(x,y+i*lead,tx,k,z,c,s=s,w=w)
    return y+len(ls)*lead
 def link(self,target,x,y,w,h,url=False):
    u=self.U
    r=(x*u,(self.H-y-h)*u,(x+w)*u,(self.H-y)*u)
    if url:self.c.linkURL(target,r,relative=0,thickness=0)
    else:self.c.linkAbsolute('',target,Rect=r,thickness=0)
 def clip(self,x,y,w,h):
    self.c.saveState();u=self.U
    p=self.c.beginPath();p.rect(x*u,(self.H-y-h)*u,w*u,h*u)
    self.c.clipPath(p,stroke=0,fill=0)
 def unclip(self):self.c.restoreState()
 def image(self,f,x,y,w,h):
    u=self.U;self.c.drawImage(str(f),x*u,(self.H-y-h)*u,w*u,h*u)
 def bg(self,c):self.rect(0,0,self.W,self.H,c)
 def star(self,x,y,r,stroke=RUST,lw=.19,fill=None):
    # Nineteen points in projection from a threefold axis, reduced for the printer's mark.
    vertices=[(x+r*(1. if j%2==0 else .343)*sin(pi*j/9), y-r*(1. if j%2==0 else .343)*cos(pi*j/9))for j in range(18)]
    for j in range(9):self.line(x,y,*vertices[2*j],stroke,lw)
    self.path(vertices,stroke,lw,fill,True)
    self.circle(x,y,r*.15,stroke)
 def flower(self,x,y,r,c=RUST,lw=.22):
    for a in [i*pi/2+pi/4 for i in range(4)]:
        u,v=x+.362*r*cos(a),y+.362*r*sin(a);m=.356*r
        self.circle(u,v,m,b=c,lw=lw)
    self.circle(x,y,r*.827,b=c,lw=lw)
    self.circle(x,y,r,b=c,lw=lw)
    for i in range(4):
        co,si=cos(i*pi/2),sin(i*pi/2)
        self.line(x+co*r*.546,y+si*r*.546,x+co*r*.826,y+si*r*.826,c,lw)
    self.circle(x,y,r*.125,c)
