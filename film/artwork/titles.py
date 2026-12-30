"""Draw original typography on transparent RGBA canvases for all 83 shots.
No 3D render or external image is needed. Requires Pillow and NumPy.
On Linux it is possible to install Pillow without complex text support, but
these captions use individual glyph positions, not a desktop layout engine.
"""
import argparse,sys,json
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
DIR=Path(__file__).resolve().parent
TYPE=DIR/'fonts'
W,H=2560,1440
PAPER=(254,250,239,255); GOLD=(250,218,157,255);INLAY=(236,196,126,255)
@lru_cache(None)
def font(key,size):
    return ImageFont.truetype(str(TYPE/(('' if key=='mono' else 'KD')+key+'.ttf')),size)
def width(t,f,gap=0):
    return sum(f.getlength(c) for c in t)+gap*(len(t)-1)
def label(d,x,y,t,f,color,gap=0,align='left',shadow=0):
    l=width(t,f,gap)
    if align=='center':x-=l/2
    if align=='right':x-=l
    assert x>=0 and x+l<W,(x,y,l,t)
    if shadow:
        label(d,x+1,y+3,t,f,(8,7,5,shadow),gap)
    for c in t:
        d.text((round(x),y),c,font=f,fill=color,anchor='ls')
        x+=f.getlength(c)+gap
    return x
def scrolled(d,cx,cy,r,color,wt=2):
    u=r*.363
    d.line([(cx,cy-r),(cx+r,cy),(cx,cy+r),(cx-r,cy),(cx,cy-r)],fill=color,width=wt,joint='curve')
    for m,n in [(0,1),(1,0),(0,-1),(-1,0)]:
        x=cx+m*u;y=cy+n*u;t=u*.646
        d.ellipse((x-t,y-t,x+t,y+t),outline=color,width=wt)
    d.ellipse((cx-wt,cy-wt,cx+wt,cy+wt),fill=color)
def ornament(d,x,y,r,col):
    for s in [1,-1]:
        d.line([(x+s*33,y),(x+s*r,y)],fill=col,width=2)
        d.ellipse((x+s*r-3,y-3,x+s*r+3,y+3),fill=col)
    scrolled(d,x,y,19,col,2)
@lru_cache(8)
def wash(corner=0,bottom=0,side=0,full=0,wide=0):
    # Gradient matte for the title art only.
    x=np.arange(W,dtype='f')[None,:]/W;y=np.arange(H,dtype='f')[:,None]/H
    a=corner*np.exp(-(x/.306)**2-(y/.248)**2)
    if corner>0:
        wx=.412 if wide else .339
        h=.329 if wide==2 else .218 if wide else .252
        a=np.maximum(a,.876*np.exp(-(x/wx)**3.52-(y/h)**3.11))
    if bottom:
        u=np.clip((y-.76)/.266,0,1)
        a=1-(1-a)*(1-(u*u*(3-2*u))*bottom)
    if side:
        u=np.clip(x/.628,0,1)
        a=1-(1-a)*(1-(1-u*u*(3-2*u))*side)
    a=1-(1-a)*(1-full)
    bg=Image.new('RGBA',(W,H),(9,16,26,0))
    bg.putalpha(Image.fromarray(np.uint8(np.rint(np.clip(a,0,1)*255))))
    return bg
def dateart(d,x,y,t):
    if '世纪' in t or '年' in t or '今日' in t or '起' in t or '约' in t or '科隆' in t:
        return label(d,x,y,t,font('serif650',70),GOLD,1.5,shadow=100)
    f=font('garamond600',106 if len(t)<8 else 89)
    return label(d,x-3,y,t,f,GOLD,1.4,shadow=100)
def history(v):
    ix=v['n']
    letters=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(letters)
    if ix==1:
        bg=wash(0,0,.796,0)
        cx=636
        ornament(d,cx,462,244,GOLD)
        label(d,cx,595,'KÖLNER DOM',font('garamond600',82),GOLD,10,'center')
        label(d,cx,802,'科隆大教堂',font('serif650',154),PAPER,20,'center',100)
        label(d,cx,941,'313 — 2026',font('garamond500',81),PAPER,7,'center')
        label(d,cx,1048,'从罗马城到今天的营建史',font('sans520',40),PAPER,6,'center')
    elif ix==55:
        bg=wash(0,0,0,.75)
        cx=W//2
        ornament(d,cx,451,270,GOLD)
        label(d,cx,604,'KÖLNER DOM',font('garamond600',82),GOLD,11,'center')
        label(d,cx,772,'科隆大教堂',font('serif650',120),PAPER,14,'center')
        label(d,cx,896,v['sup'],font('garamond500',66),GOLD,5,'center')
        label(d,cx,1041,v['sub'],font('sans400',49),PAPER,2,'center')
    else:
        bg=wash(.82,.89,0,0)
        x=120
        dateart(d,x,163,v['sup'])
        title=v['title']
        end=label(d,x,257,title,font('serif650',58),PAPER,3,shadow=137)
        d.line((x,299,x+116,299),width=3,fill=INLAY)
        t=v['sub']
        f=font('sans520',60)
        assert width(t,f,1)<W*.91
        label(d,W/2,1323,t,f,PAPER,1,'center',164)
    return Image.alpha_composite(bg,letters)
def assembly(q):
    ix=q['n']
    letters=Image.new('RGBA',(W,H));d=ImageDraw.Draw(letters)
    if ix in (1,28):
        bg=wash(0,0,.846 if ix==1 else .806,.018)
        x=622
        ornament(d,x,455 if ix==1 else 482,238,GOLD)
        label(d,x,586 if ix==1 else 620,'KÖLNER DOM',font('garamond600',71),GOLD,11,'center')
        label(d,x,782 if ix==1 else 818,q['title'] if ix==1 else '装配完成',font('serif650',133),PAPER,10,'center',120)
        if ix==1:
            label(d,x,914,q['sub'],font('sans520',49),PAPER,3,'center',104)
            label(d,x,1038,'01   —   26',font('garamond500',69),GOLD,3,'center')
        else:
            label(d,x,956,'在 Blender 场景 02 回看全部 26 步',font('sans520',45),PAPER,1,'center',122)
    else:
        step=ix-1;gx=step in (1,2)
        bg=wash(.839 if not gx else .92,.90 if not gx else 0,0,0,2 if gx else 1)
        x=116
        label(d,x-2,165,'%02d'%step,font('garamond600',107),GOLD,.5,shadow=153)
        label(d,x+125,155,'/ 26',font('garamond600',51),GOLD,1,shadow=138)
        d.line([x+241,107,x+241,165],fill=(236,196,126,202),width=2)
        label(d,x+278,159,q['title'],font('serif650',64),PAPER,3,shadow=163)
        for v in range(26):
            xx=x+v*21
            color=GOLD if step>v else (252,248,227,103)
            d.line([(xx,215),(xx+14,215)],fill=(21,15,11,122),width=5 if step==v+1 else 4)
            d.line([(xx,213),(xx+14,213)],fill=color,width=6 if step==v+1 else 3)
        t=q['sub']
        if gx:
            a,b=t.split('，')
            label(d,x,303,a+'，',font('sans520',51),PAPER,2,shadow=174)
            label(d,x,377,b,font('sans520',51),PAPER,2,shadow=174)
        else:
            f=font('sans520',60)
            assert width(t,f,1)<W*.91
            label(d,W/2,1323,t,f,PAPER,1,'center',164)
    return Image.alpha_composite(bg,letters)

def main():
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('--out',type=Path,required=True)
    cmd.add_argument('--only',nargs='+',help='H01 or A15 etc.')
    cmd.add_argument('--force',action='store_true')
    cmd.add_argument('--shots',type=Path,default=DIR.parent/'shots.json')
    args=cmd.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    clips=json.loads(args.shots.read_text(encoding='utf8'))
    count=0
    for r,shots,draw in zip('HA',clips,(history,assembly)):
        for q in shots:
            name=r+str(q['n']).zfill(2)
            if args.only and name not in args.only:continue
            dest=args.out/(name+'.png')
            if dest.exists()and not args.force:raise FileExistsError(dest)
            surface=draw(q)
            surface.save(dest,compress_level=5 if r=='H'else 4)
            count+=1
            if count%10==0:print(count,name,flush=True)
    if count==0:raise ValueError('No matching title')
    print(count,'title graphics')
if __name__=='__main__':main()
