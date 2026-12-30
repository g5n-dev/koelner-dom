"""Mesh vocabulary for the crane maquette. No external models or image textures."""
import numpy as np
from math import sin,cos,pi,tau,sqrt,atan2,hypot,radians
import random
from functools import lru_cache

# label, sRGB, roughness, metallic, material family
PALETTE={
 'oak':('橡木 · 横纹','925632',.68,0,1),'honey':('橡木 · 新材','bb8151',.66,0,1),
 'beam':('橡木 · 耐候','714635',.72,0,1),'sap':('边材','a66b3e',.65,0,1),
 'end':('端木','b67a48',.69,0,1),'pin':('栓钉','5b3826',.64,0,1),
 'split':('木裂','41281e',.84,0,0),'dark':('焦油','28272b',.63,0,1),
 'slate':('板岩 · 灰蓝','46576b',.51,.08,3),'light':('板岩 · 雨痕','59697a',.58,.06,3),
 'blue':('板岩 · 青','344659',.63,.10,3),'lead':('铅皮','7a8690',.51,.32,2),
 'iron':('锻铁','343039',.42,.64,2),'steel':('铁件 · 磨亮','666469',.37,.66,2),
 'brass':('黄铜 · 观察标','d09948',.34,.74,2),'gold':('金箔','ebb850',.26,.64,2),
 'rope':('大麻绳','cab083',.89,0,4),'hemp':('麻绳 · 深捻','946a40',.93,0,4),
 'new':('牵引索','c9773e',.8,0,4),'marker':('绳标 · 茜红','bc4232',.77,0,4),
 'chalk':('石工记号','ecdcae',.91,0,3),'groove':('索槽','35271d',.85,0,4),
 'trachyte':('粗面岩 · 受光','c3b39b',.84,0,3),'ash':('粗面岩 · 旧石','978775',.9,0,3),
 'rubble':('旧石 · 补料','827665',.88,0,3),'grey':('暗缝','514b45',.93,0,3),
 'buff':('新石','e6c895',.83,0,3),'chisel':('凿痕','a88b6a',.81,0,3),
 'bone':('亚麻本色','e0c79c',.92,0,5),'bluecoat':('靛青毛呢','32546a',.87,0,5),
 'btrim':('靛蓝 · 阴褶','1c3648',.88,0,5),'rust':('茜红毛呢','9d4430',.88,0,5),
 'rtrim':('茜红 · 阴褶','662c23',.91,0,5),'green':('灰绿毛呢','4c665b',.87,0,5),
 'gtrim':('灰绿 · 阴褶','243b35',.91,0,5),'wool':('羊毛','bb8e4b',.92,0,5),
 'hide':('皮革','573728',.60,0,5),'shoe':('皮靴','392820',.56,0,5),
 'skin':('人物 · 面部','bb7d57',.71,0,6),'flush':('人物 · 颧部','a96b50',.72,0,6),
 'lips':('唇','8b4940',.7,0,6),'hair':('栗发','472a1c',.78,0,6),
 'greyhair':('灰褐发','726455',.77,0,6),'eye':('眼白','c5ad86',.50,0,6),
 'ink':('眉眼','221916',.53,0,6),'black':('孔隙','171615',.83,0,0),
 'sill':('展台 · 蓝黑','1e3341',.45,.1,0),'edge':('展台 · 包边','60747b',.41,.27,2)
}
COLS=[
 ('01','塔顶与工作台','与原片对应的局部示意。塔面被剖开，便于看到下层。'),
 ('02','斜方木构架','四根近 9.70 米的橡木底梁，两层向上收细的框架。'),
 ('03','石板屋面','遮住上层架和竖轴的部分板岩覆面。'),
 ('04','转轴与铁座','竖轴长逾 15 米。底部的铁件与支承面分件建立。'),
 ('05','固定吊臂','吊臂架在竖轴上，可以随轴转向。这里演示同一方位上的牵引。'),
 ('06','踏轮与卷筒','两位踏轮工推动横轴。踏轮数量、样式、尺寸和位置均为推演。'),
 ('07','主绳与导轮','主绳沿两只定滑轮折转。绳上标记随绳移动。'),
 ('08','石块与吊钳','夹持件、石块、夹孔与石工记号来自演示设定。'),
 ('09','牵引索与支架','附加的绳索将载荷拉向塔内。导轮与卷索装置为演示选取。'),
 ('10','工匠','人物、服饰和动作是为解释尺度与运动制作的模型。')
]
GROUPS=[]
def v(x,y,z):return np.array((x,y,z),dtype=float)
X=v(1,0,0)
Y=v(0,1,0)
Z=v(0,0,1)
O=v(0,0,0)
I=np.eye(4)
def point(x):return np.asarray(x,dtype=float)
def unit(x):
    a=point(x); n=np.sqrt(a@a)
    if n<1e-9:raise ValueError('zero direction')
    return a/n
def cross(a,b):return v(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def T(p=O,x=X,y=Y,z=Z):
    a=np.eye(4)
    a[:3,0]=x;a[:3,1]=y;a[:3,2]=z;a[:3,3]=p
    return a
def turn(a):return T(O,(cos(a),sin(a),0),(-sin(a),cos(a),0),Z)
def roll(a):return T(O,X,(0,cos(a),sin(a)),(0,-sin(a),cos(a)))
def pitch(a):return T(O,(cos(a),0,-sin(a)),Y,(sin(a),0,cos(a)))
def move(p):return T(p)
def apply(m,p):return m[:3,:3]@p+m[:3,3]
def shaft(a,b,ref=None,stretch=False):
    p=point(a);d=point(b)-p
    z=unit(d)
    if ref is None:ref=Y if abs(z[1])<.95 else X
    x=unit(cross(ref,z));y=cross(z,x)
    return T(p,x,y,d if stretch else z)
def frame(p,u,n):
    x=unit(u);z=unit(cross(x,n));y=cross(z,x)
    return T(p,x,y,z)
@lru_cache(maxsize=80)
def circle(n,r=0.):
    return tuple((cos(r+i*tau/n),sin(r+i*tau/n))for i in range(n))
class Shape:
    def __init__(self):
        self.p=[];self.f=[];self.m=[];self.smooth=[];self.uv=[]
    def pts(self,coords,basis=I):
        base=len(self.p)
        data=np.asarray(coords,dtype=float)
        if basis is not I:data=data@basis[:3,:3].T+basis[:3,3]
        self.p.extend(data.tolist())
        return range(base,base+len(data))
    def face(self,ids,material,smooth=False,uv=None):
        ids=tuple(ids)
        self.f.append(ids);self.m.append(material);self.smooth.append(smooth)
        if uv is None:self.uv.extend([(self.p[i][0]+self.p[i][1]*.54,self.p[i][2]+self.p[i][1]*.47)for i in ids])
        else:self.uv.extend(uv)
    def merge(self,other,tr=I):
        base=len(self.p)
        self.pts(other.p,tr)
        self.f.extend([tuple(base+j for j in q)for q in other.f])
        self.smooth.extend(other.smooth);self.m.extend(other.m);self.uv.extend(other.uv)
    def box(self,p,d,m,bevel=.0,tr=I):
        half=np.array(d,dtype=float)*.5
        if min(half)<=0:raise ValueError('size')
        r=min(bevel,.84*min(half))
        M=tr@move(p)
        # Axis-aligned wood texture follows the longest side of each timber.
        primary=int(half.argmax())
        corners=[(i,j,k)for i in (-1,1)for j in (-1,1)for k in (-1,1)]
        if r<=0:
            ix=self.pts([half*np.array(c)for c in corners],M)
            keys=[(c,j)for c in corners for j in range(3)]
            points={(c,j):i for c,i in zip(corners,ix)for j in range(3)}
            local={i:np.array(c)*half for c,i in zip(corners,ix)}
        else:
            keys=[(c,j)for c in corners for j in range(3)]
            pts=[np.array(c)*(half-r+r*np.eye(3)[j])for c,j in keys]
            ix=self.pts(pts,M);points=dict(zip(keys,ix));local=dict(zip(ix,pts))
        def put(face,k):
            u,v=(k+1)%3,(k+2)%3
            if primary==v:u,v=v,u
            self.face(face,m,False,[(local[i][u],local[i][v])for i in face])
        for k in range(3):
            a,b=(k+1)%3,(k+2)%3
            for s in (-1,1):
                ring=[]
                for u,vv in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    c=[0,0,0];c[k]=s;c[a]=u;c[b]=vv
                    ring.append(points[tuple(c),k])
                put(ring if s>0 else ring[::-1],k)
            if r<=0:continue
            for u in (-1,1):
                for vv in (-1,1):
                    c=[0,0,0];c[k]=-1;c[a]=u;c[b]=vv
                    e=tuple(c);c[k]=1;f=tuple(c)
                    face=[points[e,a],points[e,b],points[f,b],points[f,a]]
                    put(face if u*vv>0 else face[::-1],a)
        if r>0:
            for c in corners:
                q=[points[c,k]for k in range(3)]
                put(q if c[0]*c[1]*c[2]>0 else q[::-1],2)
    def beam(self,a,b,w,h,m,bevel=.0,ref=None,tr=I):
        sz=np.linalg.norm(point(b)-a)
        self.box((0,0,sz*.5),(w,h,sz),m,bevel,tr@shaft(a,b,ref))
    def bridge(self,lo,hi,m,v0,v1,smooth=True,cycle=True):
        n=len(lo)
        for j in range(n if cycle else n-1):
            k=(j+1)%n
            self.face((lo[j],lo[k],hi[k],hi[j]),m,smooth,((v0,j/n),(v0,(j+1)/n),(v1,(j+1)/n),(v1,j/n)))
    def loft(self,rows,m,tr=I,smooth=True,caps=True):
        last=None;d=0.
        for j,row in enumerate(rows):
            ring=self.pts(row,tr)
            if j==0:
                if caps:self.face(reversed(ring),m)
            else:
                d1=d+np.linalg.norm(point(row[0])-prev)
                self.bridge(last,ring,m,d,d1,smooth)
                d=d1
            prev=point(row[0]);last=ring
        if caps:self.face(last,m)
    def lathe(self,p,profile,m,n=20,tr=I,smooth=True,offset=0.):
        rows=[[(x*r,y*r,z)for x,y in circle(n,offset)]for z,r in profile]
        self.loft(rows,m,tr@move(p),smooth)
    def rod(self,a,b,r,m,n=12,r2=None,tr=I,smooth=True):
        length=np.linalg.norm(point(b)-a)
        self.lathe(O,[(0,r),(length,r if r2 is None else r2)],m,n,tr@shaft(a,b),smooth)
    def ball(self,p,size,m,n=14,l=9,tr=I):
        rx,ry,rz=(size,)*3 if isinstance(size,(int,float))else size
        rows=[]
        for j in range(l+1):
            a=(j/l-.5)*(pi-.065)
            rows.append([(x*rx*cos(a),y*ry*cos(a),rz*sin(a))for x,y in circle(n)])
        self.loft(rows,m,tr@move(p))
    def tube(self,points,r,m,n=8,closed=False,tr=I,ref=None):
        pts=np.array(points,dtype=float)
        rows=[];prev=None
        for j,p in enumerate(pts):
            t=unit((pts[(j+1)%len(pts)] if j+1<len(pts)or closed else p)-(pts[j-1]if j or closed else p))
            if prev is not None and not closed:
                x=unit(prev-t*(t@prev))
            else:
                ca=ref if ref is not None else (Z if abs(t[2])<.91 else X)
                x=unit(cross(ca,t))
            y=cross(t,x);prev=x
            rad=r[j] if isinstance(r,(tuple,list,np.ndarray)) else r
            rows.append([p+rad*(a*x+b*y)for a,b in circle(n)])
        if not closed:self.loft(rows,m,tr,True)
        else:
            inds=[self.pts(row,tr)for row in rows]
            for i,lo in enumerate(inds):self.bridge(lo,inds[(i+1)%len(inds)],m,i/len(rows),(i+1)/len(rows),True)
    def rim(self,p,r,section,m,n=40,l=8,tr=I):
        self.tube([(a*r,b*r,0) for a,b in circle(n)],section,m,l,True,tr@move(p),Z)
    def plate(self,p,q,m,tr=I):
        # p and q trace the two faces of a thin panel, CCW seen from q.
        a=self.pts(p,tr);b=self.pts(q,tr)
        self.face(reversed(a),m);self.face(b,m);self.bridge(a,b,m,0,1,False)
    def stud(self,p,d,r=.048,tr=I,m='iron'):
        pa=point(p);u=unit(d)
        self.rod(pa-r*.16*u,pa+r*.23*u,r,m,12,tr=tr)
        self.rod(pa+r*.12*u,pa+r*.66*u,r*.66,'steel'if m=='iron'else m,6,r*.49,tr=tr,smooth=False)
    def heft(self,a,b,w,h,m='oak',s=.014,pins=True,ref=None,tr=I):
        sz=np.linalg.norm(point(b)-a)
        orient=tr@shaft(a,b,ref)
        self.box((0,0,sz/2),(w,h,sz),m,s,orient)
        if pins:
            r=min(.049,min(w,h)*.169)
            for z in [min(.19,sz*.2),max(sz-.19,sz*.8)]:
                for side in (-1,1):
                    self.stud((0,side*h/2,z),side*Y,r,orient)
        if sz>1.45:
            rng=random.Random(str(tuple(round(float(x),3)for x in [*a,*b,w,h])))
            for side in (-1,1):
                for j in range(3):
                    x=rng.uniform(-.34,.34)*w
                    y=h*.5006*side
                    z=sz*rng.uniform(.11,.79)
                    path=[(x+f*w*rng.uniform(-.05,.05),y,z+sz*f*.118)for f in (0,.27,.43,.74,1)]
                    self.tube(path,[.0005,.0018,.0023,.0011,.0005],'split',4,tr=orient)
    def freeze(self,name,group,pos=I,role='',key=''):
        assert self.f and len(self.f)==len(self.m)==len(self.smooth)
        assert sum(map(len,self.f))==len(self.uv)
        if not role:role=COLS[group-1][2]
        if not key:key='K%03d'%(len(GROUPS)+1)
        GROUPS.append((key,name,group,self,pos,role))
        return self

