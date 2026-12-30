"""Draw the original frame, captions and live elevation diagram on a blank page.

The opening is 1920 by 1200 pixels at (58,106). This module only draws the
printed part. finish.py uses FFmpeg to place the Cycles render in the opening.
"""
import argparse,math
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import motion as m
from script import SHOTS,CAPTIONS,active
from views import CUES

BASE=Path(__file__).resolve().parent.parent
FACE=BASE/'film'/'artwork'/'fonts'
WIDTH,HEIGHT=2560,1440
VIEW=(58,106,1920,1200)
BKG='#091e29';BLUE='#102c39';C='#f7f4e6';G='#efc786';T='#c0d3d5';L='#50717e'
FAINT='#314f5d';COPPER='#ed9663';ICE='#88d2cc';GRID='#17343f'
@lru_cache(None)
def font(k,n):
    f=BASE/'drawings'/'mono.ttf'if k=='m'else FACE/('KD'+{'g':'garamond600','h':'sans520','s':'serif650','r':'sans400'}[k]+'.ttf')
    return ImageFont.truetype(str(f),n)
def write(d,x,y,text,n,c=C,key='h',align='left',gap=0,maxwidth=2500):
    ft=font(key,n)
    w=sum(ft.getlength(a)for a in text)+(len(text)-1)*gap
    if align=='center':x-=w/2
    if align=='right':x-=w
    if x<0 or x+w>=WIDTH or w>maxwidth:raise ValueError((text,x,w))
    for a in text:
        d.text((round(x),y),a,font=ft,anchor='ls',fill=c)
        x+=ft.getlength(a)+gap
    return x
def path(d,pts,c,w=2):
    d.line([(round(x),round(y))for x,y in pts],fill=c,width=w,joint='curve')
def line(d,x,y,u,v,c=FAINT,w=2):
    path(d,[(x,y),(u,v)],c,w)
def dot(d,x,y,r,c=G,fill=None,t=2):
    d.ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=fill,outline=c,width=t)
def diamond(d,x,y,size=10,col=G):
    d.polygon([(x-size,y),(x,y-size),(x+size,y),(x,y+size)],fill=col)
def vignette(d,x,y):
    for k in (-1,1):
        q=x+15*k
        path(d,[(q-9,y+19),(q-9,y-3),(q-5,y-6),(q,y-26),(q+5,y-6),(q+9,y-3),(q+9,y+19)],G,2)
        line(d,q-8,y+8,q+8,y+8,G)
        for a in (-4,0,4):line(d,q+a,y+11,q+a,y+19,G)
        path(d,[(q-4,y+3),(q-4,y-1),(q,y-6),(q+4,y-1),(q+4,y+3)],G,2)
    line(d,x-27,y+20,x+27,y+20,G,3)
    path(d,[(x-6,y-2),(x,y-11),(x+6,y-2)],G)
    dot(d,x,y+5,4,G)
@lru_cache(maxsize=3)
def static(caption):
    im=Image.new('RGB',(WIDTH,HEIGHT),BKG)
    d=ImageDraw.Draw(im)
    frame=CAPTIONS[caption][0]
    j=active(SHOTS,frame)
    f,t,en,de,heading=SHOTS[j]
    x,y,w,h=VIEW
    # Title, top folio and key line.
    vignette(d,88,54)
    write(d,148,70,'KÖLNER DOM',43,C,'g',gap=4)
    line(d,507,35,507,75,L)
    write(d,548,69,'科隆大教堂',36,C,'s',gap=4)
    diamond(d,794,56,5,G)
    write(d,831,69,'南塔木吊机',36,G,'s',gap=4)
    write(d,1978,67,'工艺推演   /   塔顶局部',27,T,'r','right',gap=2)
    line(d,2020,y-1,2502,y-1,L)
    write(d,2021,68,'SÜDTURM',32,G,'g',gap=5)
    write(d,2502,67,'1868  ·  拆除',27,T,'r','right',gap=1)
    d.rectangle((x-2,y-2,x+w+1,y+h+1),outline=FAINT,width=2)
    d.rectangle((x,y,x+w-1,y+h-1),fill=BLUE)
    # Plate number and title.
    write(d,2022,185,f'{j+1:02}',67,G,'g')
    write(d,2107,182,'/ 12',28,T,'m')
    write(d,2502,181,['总览','踏轮','踏轮','主卷筒','吊臂','导轮','吊钳','牵引','牵引','牵引','主绳','落座'][j],30,G,'r','right',gap=3)
    write(d,2022,286,heading,63,C,'s',gap=3,maxwidth=482)
    # Live orthographic locator.
    for a in range(2024,2503,24):line(d,a,363,a,841,GRID,1)
    for b in range(363,842,24):line(d,2024,b,2502,b,GRID,1)
    for a,k in ((2024,1),(2502,-1)):
        for b,u in ((363,1),(841,-1)):
            line(d,a,b,a+19*k,b,L)
            line(d,a,b,a,b+19*u,L)
    line(d,2021,914,2502,914,L)
    write(d,2022,975,'模型读数',30,T,'h',gap=3)
    write(d,2502,975,'M   /   DEG',23,G,'m','right',gap=1)
    for i,text in enumerate(('吊点升高','向内移动','主绳偏角')):
        y0=1073+99*i
        write(d,2022,y0-1,text,32,C,'r',gap=1)
        if i<2:line(d,2021,y0+34,2502,y0+34,FAINT,1)
    # Draughtsman's register cuts.
    for a,k in ((x-3,-1),(x+w+2,1)):
        for b,u in ((y-3,-1),(y+h+2,1)):
            line(d,a+6*k,b,a+23*k,b,L)
            line(d,a,b+6*u,a,b+16*u,L)
    write(d,x+w/2,1393,CAPTIONS[caption][1],54,C,'h','center',gap=1,maxwidth=1840)
    line(d,2021,1305,2502,1305,L)
    write(d,2502,1390,'00:42',31,T,'m','right')
    return im

def diagram(d,state,j):
    """Elevations of the structure, turning wheel, rope path and stone.

    Elements are keyed to the same data as the physical maquette. The symbol for
    the moving load is enlarged to remain readable on a small display.
    """
    x0=2160;y0=805;s=20.5
    def px(x,z):return x0+s*x,y0-s*z
    def poly(p,c,width=2):
        path(d,[px(x,z)for x,z in p],c,width)
    def disk(p,r,c=G,fill=None,w=3):
        dot(d,*px(*p),r*s,c,fill,w)
    def spot(p,r):
        x,y=px(*p)
        dot(d,x,y,r+7,'#84694a',None,2)
        dot(d,x,y,r,G,None,3)
        for k in (-1,1):
            line(d,x+(r-4)*k,y,x+(r+8)*k,y,G)
            line(d,x,y+(r-4)*k,x,y+(r+8)*k,G)
    for k in (-1,1):
        poly([(k*4.927,0),(k*3.52,5.2),(k*2.383,11.5),(-k*2.383,11.5),(-k*4.927,0)],L,3)
        poly([(k*4.895,0),(-k*3.52,5.2),(k*2.383,11.5)],L)
        poly([(k*1.09,11.5),(k*.85,15.415),(0,16.18),(-k*.85,15.415)],T)
        poly([(k*.24,1.5),(k*.24,15.5)],T)
        poly([(-3.53,5.2),(3.53,5.2)],T,3)
    poly([(-5.33,0),(11.7,0)],L,3)
    poly([(7.,.04),(7.,4.32),(11.51,4.32),(11.51,.04)],L,3)
    poly([(7.86,0),(7.86,2.67),(8.15,3.26),(9.18,3.82),(10.25,3.26),(10.63,2.67),(10.63,0)],L)
    poly([(3.83,m.RAIL),(11.62,m.RAIL)],T,4)
    poly([(5.32,m.RAIL),m.C,(m.C[0],m.RAIL)],L,3)
    poly([(-3.28,11.64),(-1.544,14.16),(13.91,18.92)],C,3)
    poly([(-3.28,11.64),(.07,11.55),(7.21,16.66)],T,3)
    loc=m.LIFT
    phi=state['phi']
    for i in range(4):
        a=math.pi*i/4-phi
        poly([m.point(loc,m.TYRE,a),m.point(loc,m.TYRE,a+math.pi)],T)
    disk(loc,m.TYRE,T,None)
    disk(m.point(loc,m.TYRE,-phi),.139,G,G)
    disk(loc,.27,C,BKG)
    main=G
    t=state['tangent'];q=state['q'];stone=state['stone']
    if j>=7:
        x,z=px(m.B[0]+m.R,m.B[1])
        for yy in range(round(z+15),round(px(*q)[1]),13):line(d,x,yy,x,yy+6,L,2)
    poly([(loc[0]+m.RAD,loc[1]),(m.A[0]-m.R,m.A[1]),(m.A[0],m.A[1]+m.R),(m.B[0],m.B[1]+m.R),t,q],main,3)
    for p in (m.A,m.B):disk(p,.32,G,BKG,3)
    poly([m.D,m.C]+state['pull'],COPPER,3)
    disk(m.C,.235,COPPER,BKG)
    disk(m.D,.25,COPPER,BKG)
    poly([q,(stone[0]-.71,stone[1]),(stone[0]+.71,stone[1]),q],C,2)
    x,z=px(*stone)
    d.rectangle((round(x-16),round(z-8),round(x+16),round(z+8)),fill=C,outline=G,width=2)
    disk(q,.179,main,main,2)
    p,r=[((0,10),0),(loc,50),(loc,50),(loc,19),((6.26,16.5),53),(m.B,24),
         (stone,31),(q,44),(m.D,30),(q,42),((t[0]*.5+q[0]*.5,t[1]*.5+q[1]*.5),48),(stone,37)][j]
    if r:spot(p,r)
    line(d,2024,878,2056,878,G,4);write(d,2075,889,'主绳',26,T,'r')
    line(d,2220,878,2252,878,COPPER,4);write(d,2270,889,'牵引索',26,T,'r')
    write(d,2502,889,'侧视',24,T,'r','right')
def page(f):
    if not 1<=f<m.N:raise ValueError(f)
    j=active(SHOTS,f)
    state=m.at(f)
    im=static(active(CAPTIONS,f)).copy()
    d=ImageDraw.Draw(im)
    diagram(d,state,j)
    vals=(state['q'][1]-m.at(1)['q'][1],m.at(1)['q'][0]-state['q'][0],abs(math.degrees(state['slope'])))
    for i,v in enumerate(vals):
        y=1073+i*99
        write(d,2443,y,f'{v:.2f}',49,G,'m','right')
        write(d,2502,y-1,'°'if i==2 else'm',36,T,'h','right')
    write(d,2022,1390,f'00:{int(state["t"]):02}',31,C,'m')
    line(d,2152,1379,2371,1379,L,3)
    x=2152+219*(f-1)/(m.N-2)
    line(d,2152,1379,x,1379,G,4);diamond(d,x,1379,8,G)
    return im
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('frames',nargs='*',type=int)
    cli.add_argument('--force',action='store_true')
    a=cli.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for f in a.frames or range(1,m.N):
        path0=a.out/f'{f:04}.png'
        if path0.exists()and not a.force:raise FileExistsError(path0)
        page(f).save(path0,compress_level=2)
        if f%100==0:print(f,flush=True)
