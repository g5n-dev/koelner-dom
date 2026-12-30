"""Produce fixed-scale A1 vector plates. All geometry is editable SVG.
Text is outlined with fontTools for portable printing. No external images or files.
"""
from pathlib import Path
from functools import lru_cache
import argparse,html,json,math,time,re,textwrap
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from project import VIEWS,csvrows,HERE
from stitch import unpack
TYPE=HERE.parent/'film'/'artwork'/'fonts'
FILES=[TYPE/'KDserif650.ttf',TYPE/'KDsans400.ttf',TYPE/'KDgaramond600.ttf',HERE/'mono.ttf']
INK='#112d37'
GRAY='#415d65'
QUIET='#466068'
RUST='#a04523'
SEA='#1f6260'
THIN='#a2b0ad'
HAIR='#c7cec8'
CREAM='#fbfaf5'
PALETTE={1:(RUST,.30),2:(INK,.127),3:('#405967',.083),4:('#58756e',.067)}
HEADS={int(r['模型年份']):r for r in csvrows('营建史年表')}
ERAS=[d['year']for d in VIEWS.values()if d['year']]
LANG={
 1:('水平方向剖切','Z = 3.4512 m','正东向右，正北向上'),
 2:('屋面俯视','X / Y','正东向右，正北向上'),
 3:('从西向东','−Y / Z','北塔在左，南塔在右'),
 4:('从东向西','Y / Z','七个小堂围绕后殿'),
 5:('从南向北','X / Z','西立面在左，东端在右'),
 6:('从北向南','−X / Z','东端在左，西立面在右'),
 7:('从南向北剖切','Y = 0.2073 m','切面略偏离建筑中线'),
 8:('长堂切片','X = 44.637 … 50.680 m','向东看侧廊与中殿的高度差'),
 9:('交叉部切片','X = 78.486 … 88.892 m','向东看两翼横厅'),
 10:('双塔切片','X = 14.692 … 23.580 m','向东看方塔与镂空石冠'),
 11:('南塔切片','Y = −20.660 … −8.320 m','从南向北，图中仅示钟层附近'),
 12:('塔梯切片','Y = −26.613 … −24.431 m','从南向北，局部示意'),
 13:('从南向北','X / Z','十九世纪初的冷杉构架'),
 14:('从南向北','X / Z','唱诗班在 1883 年更换屋架'),
 15:('从南向北','X / Z','斜柱、拉环与八片格构梁'),
 16:('从南向北','X / Z','交叉塔与八位天使')
}
@lru_cache(None)
def font(i):
    f=TTFont(FILES[i])
    return f,f.getBestCmap(),f.getGlyphSet(),f['head'].unitsPerEm
@lru_cache(None)
def glyph(ch,kind):
    for k in dict.fromkeys((kind,1,3,0)):
        f,cmap,gs,unit=font(k)
        if ord(ch)not in cmap:continue
        name=cmap[ord(ch)]
        pen=SVGPathPen(gs)
        gs[name].draw(pen)
        return k,unit,f['hmtx'][name][0]/unit,pen.getCommands()
    raise ValueError('Missing character '+ch)
def n(x):
    return f'{x:.6f}'.rstrip('0').rstrip('.')if abs(x)>.0000005 else '0'
def esc(s):return html.escape(str(s),quote=True)
class Sheet:
    def __init__(self,meta):
        self.m=meta
        self.key=meta['key']
        self.ix=int(self.key[1:])
        self.den=meta['denom']
        self.history=meta['year'] is not None
        self.year=meta['year']
        self.paper=(841,594)if self.ix in [1,2,13,14]else(594,841)
        self.width,self.height=self.paper
        self.box=meta['bounds']
        self.out=[]
        self.defs={}
        self.ids=set()
        self.M=1000/self.den
        x,y,r,t=self.box
        self.ax=self.width/2-(x+r)*.5*self.M
        self.ay=(self.height+6)/2+(y+t)*.5*self.M
        if self.history:self.ay=self.height-72+y*self.M
        self.u,self.v=self.proj(x,t)
        self.r,self.b=self.proj(r,y)
        if self.v<63 or self.b>self.height-51 or self.u<20:raise ValueError((self.key,self.u,self.v,self.r,self.b))
    def proj(self,x,y):return self.ax+x*self.M,self.ay-y*self.M
    def line(self,a,b,c,d,stroke=THIN,w=.23,opt=''):
        self.out.append(f'<path stroke="{stroke}" stroke-width="{w}" d="M{n(a)} {n(b)}L{n(c)} {n(d)}" {opt}/>')
    def fill(self,x,y,w,h,c):
        self.out.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{c}"/>')
    def dot(self,x,y,r,c):
        self.out.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{c}"/>')
    def text(self,x,y,s,size=4,k=1,col=INK,align='left',gap=.0,limit=None):
        s=str(s)
        items=[]
        width=0
        for ch in s:
            kind,unit,a,d=glyph(ch,k)
            uid=f'f{kind}_{ord(ch):x}'
            if d:
                self.defs[uid]=d
                items.append((uid,width,size/unit))
            width+=a*size+gap
        width-=gap
        factor=min(1,(limit/width)if (limit and width>0)else 1)
        actual=width*factor
        if align=='right':x-=actual
        if align=='center':x-=.5*actual
        self.out.append(f'<g aria-label="{esc(s)}" transform="translate({n(x)} {n(y)}) scale({n(factor)} 1)" fill="{col}">')
        for uid,pos,sc in items:
            self.out.append(f'<use xlink:href="#{uid}" transform="translate({n(pos)} 0) scale({sc:.9g} {-sc:.9g})"/>')
        self.out.append('</g>')
    def paragraph(self,x,y,s,maxwidth=245,size=5,cols=44,color=GRAY):
        lines=[]
        buf=''
        for ch in s:
            buf+=ch
            if len(buf)>=cols and ch not in '（“' and ch not in '0123456789':
                lines.append(buf);buf=''
        if buf:lines.append(buf)
        for i in range(1,len(lines)):
            while lines[i]and lines[i][0]in '，。、！；：）”':
                lines[i-1]+=lines[i][0];lines[i]=lines[i][1:]
        for i,line in enumerate(lines):self.text(x,y+i*size*1.82,line,size,1,color,limit=maxwidth)
    def furniture(self):
        m=self.m;W,H=self.paper
        self.fill(0,0,W,H,CREAM)
        self.line(20,18,W-20,18,INK,.45)
        self.text(21,14,'K Ö L N E R   D O M',4.6,2,INK,gap=.38)
        self.text(W/2,14,'BAUGESCHICHTE   /   BLENDER',3.45,3,QUIET,'center',.22)
        self.text(W-20,14,'ARCHITEKTURSTUDIEN     +     A1',3.35,3,QUIET,'right',.12)
        self.text(20,43,self.key,17,2,RUST)
        self.line(59,26,59,46,HAIR,.45)
        self.text(69,40.8,m['zh'],11.8,0,INK,gap=.32)
        self.text(69,51.7,m['de'],6.3,2,QUIET,gap=.16)
        self.text(W-20,38.4,'1 : '+str(self.den),11.5,2,INK,'right',gap=.37)
        label=f"SCENE  {m['scene']:02}"
        if m['area']:label+='   /   '+m['area']
        if self.history:label+=f"   /   F {m['frame']:04}"
        self.text(W-20,50,label,4.2,3,SEA,'right')
        self.line(20,58,W-20,58,THIN,.24)
        self.line(20,H-51,W-20,H-51,THIN,.24)
        self.line(20,H-17,W-20,H-17,INK,.42)
        terms=LANG.get(self.ix,('南立面','X / Z','八幅历史图使用同一尺度与坐标'))
        self.text(20,H-38,terms[0],5.25,0,SEA)
        self.text(20,H-26,terms[1],4.44,3,INK)
        self.text(W/2-113,H-38,terms[2],4.7,1,INK)
        self.text(W/2-113,H-26,'切面'if m['counts'][1] else '轮廓',4.4,1,QUIET)
        self.line(W/2-96,H-27.4,W/2-75,H-27.4,RUST if m['counts'][1]else INK,.74)
        self.text(W/2-59,H-26,'折线与线脚',4.4,1,QUIET)
        self.line(W/2-30,H-27.4,W/2-9,H-27.4,QUIET,.32)
        self.text(W/2+11,H-26,'图集对读　'+f"{m['page']:02d}",4.4,1,QUIET)
        self.scale(W-21,H-32)
        self.text(20,H-8.4,'科隆大教堂　 /　 模型正投影　 ·　 非现场测绘',3.66,1,QUIET)
        self.text(W-20,H-8.4,f"{len(m['parts']):04}  BLENDER OBJECTS    /    {sum(m['counts']):,}  SEGMENTS    /    {self.ix:02}  OF  24",3.51,3,QUIET,'right')
        if self.history:self.notes()
    def scale(self,x,y):
        d=self.den
        span=max(t for t in [.05,.1,.2,.25,.5,1,2,2.5,5,10] if t*5*self.M<=141)
        step=span*self.M
        a=x-step*5
        self.text(a,y-6.3,'0',3.5,3,QUIET,'center')
        self.text(x,y-6.3,n(span*5)+' m',3.5,3,QUIET,'right')
        for j in range(5):
            self.fill(a+j*step,y,step,2.6,INK if j%2==0 else HAIR)
            self.line(a+j*step,y-1.2,a+j*step,y+3.7,INK,.19)
        self.line(x,y-1.2,x,y+3.7,INK,.19)
        self.text(a,y+10,'原幅比例　·　单位为米',3.82,1,QUIET)
    def notes(self):
        row=HEADS[self.year];W,H=self.paper
        self.text(39,110,str(self.year),37,2,RUST)
        self.text(41,128,row['叙事时间'],5.4,1,GRAY,limit=113)
        self.text(166,87,row['题目'],8.4,0,INK)
        self.paragraph(166,107,row['历史背景'],215,5.2,39,GRAY)
        self.text(410,87,'复原范围',5.3,0,SEA)
        self.paragraph(410,107,row['复原范围'],139,4.65,29,GRAY)
        self.text(410,143,'P. '+row['手册页'].zfill(3)+'   /   '+row['资料代码'],3.73,3,QUIET)
        self.text(41,146,'图号对读　/　按图版排列',3.47,1,QUIET)
        self.line(41,173,W-41,173,THIN,.31)
        for i,yr in enumerate(ERAS):
            x=41+(W-82)*i/(len(ERAS)-1)
            c=RUST if self.year==yr else QUIET
            self.dot(x,173,1.95 if self.year==yr else 1.1,c)
            self.text(x,165,'V'+str(i+17),3.73,3,c,'center')
            self.text(x,184.5,yr,4.8,3,c,'center')
    def ruler(self):
        W,H=self.paper
        dx,dy=self.m['projection'][:2]
        axis=lambda k:('−'if k<0 else '')+'XYZ'[abs(k)-1]
        self.text(self.u,self.b+8.4,axis(dx)+'   /   m',3.35,3,QUIET,limit=29)
        self.text(self.u-3,self.v-.4,axis(dy),3.3,3,QUIET,'right')
        u,v,r,b=self.u,self.v,self.r,self.b
        for px,s in [(u,1),(r,-1)]:
            for py,f in [(v,1),(b,-1)]:
                self.line(px,py,px+5*s,py,THIN,.25)
                self.line(px,py,px,py+5*f,THIN,.25)
        jump=min(f for f in [.05,.1,.2,.5,1,2,5,10,20,25,50,100]if f*self.M>=33)
        x,y,x1,y1=self.box
        for j in range(math.ceil(x/jump),math.floor(x1/jump)+1):
            val=j*jump
            tx=self.proj(val,0)[0]
            if tx<u+9 or tx>r-4:continue
            self.line(tx,v,tx,v+3,THIN,.2)
            self.line(tx,b,tx,b-3,THIN,.2)
            if tx>u+32:self.text(tx,b+8,n(val),3.4,3,QUIET,'center')
        for j in range(math.ceil(y/jump),math.floor(y1/jump)+1):
            val=j*jump
            ty=self.proj(0,val)[1]
            if ty<v+7 or ty>b-3:continue
            self.line(u,ty,u+3,ty,THIN,.2)
            self.line(r,ty,r-3,ty,THIN,.2)
            self.text(u-3.2,ty+1,n(val),3.4,3,QUIET,'right')
        if self.m['axis']=='P':
            xN=u+15;yN=v+14
            self.text(xN,yN-4,'N',5,3,INK,'center')
            self.out.append(f'<path d="M{n(xN)} {n(yN)}l-3 15 3-3 3 3Z" fill="{INK}"/>')
    def model(self):
        unit=self.m['units']
        ratio=self.M/unit
        self.out.append(f'<g id="projection" transform="translate({n(self.ax)} {n(self.ay)}) scale({ratio:.12g} {-ratio:.12g})" stroke-linecap="round" stroke-linejoin="round" fill="none">')
        for i,g,title,group,mesh,order,source,types in self.m['parts']:
            key=f'{self.key}_P{i+1:04}'
            self.out.append(f'<g id="{key}" class="part g{g:02}" data-mesh="{mesh}" data-order="{order}"><title>{key}　{esc(title)}　/　{esc(group)}</title>')
            for k,paths in types:
                color,mm=PALETTE[k]
                stroke=mm/ratio
                for j in range(0,len(paths),1400):
                    d=[]
                    for p in paths[j:j+1400]:
                        if p[:2]==p[-2:]and len(p)>=8:d.append('M'+' '.join(map(str,p[:-2]))+'Z')
                        else:d.append('M'+' '.join(map(str,p)))
                    self.out.append(f'<path class="{self.m["classes"][k]}" stroke="{color}" stroke-width="{n(stroke)}" d="{"".join(d)}"/>')
            self.out.append('</g>')
        self.out.append('</g>')
    def write(self,f):
        self.furniture()
        self.ruler()
        self.model()
        W,H=self.paper
        tmp=f.with_suffix('.tmp')
        with tmp.open('w',encoding='utf8',newline='\n')as out:
            out.write(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" role="img">\n')
            out.write(f'<title>{self.key}　{esc(self.m["zh"])} · Kölner Dom · {esc(self.m["de"])}</title>\n')
            out.write(f'<desc>Independent orthographic study, drawn at 1:{self.den} on A1. One local coordinate unit of projection equals 0.1 mm on the model. Not a measured survey.</desc>\n')
            out.write('<defs>\n')
            for key,cmd in self.defs.items():out.write(f'<path id="{key}" d="{cmd}"/>\n')
            out.write('</defs>\n<style>@media screen {g.part:hover path{stroke:#bd542a}}</style>\n')
            out.write('\n'.join(self.out))
            out.write('\n</svg>\n')
        tmp.replace(f)
        print(self.key,self.m['zh'],W,H,f.stat().st_size,flush=True)
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input',required=True,type=Path)
    cli.add_argument('--out',required=True,type=Path)
    cli.add_argument('--force',action='store_true')
    cli.add_argument('keys',nargs='*')
    a=cli.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for k in a.keys or VIEWS:
        dest=a.out/(k+'.svg')
        src=a.input/(k+'.bin')
        if not a.force and dest.is_file() and dest.stat().st_mtime>=max(src.stat().st_mtime,Path(__file__).stat().st_mtime):continue
        Sheet(unpack(src)).write(dest)
if __name__=='__main__':main()

