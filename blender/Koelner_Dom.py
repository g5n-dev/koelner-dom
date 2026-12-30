# -*- coding: utf-8 -*-
"""科隆大教堂 | Kölner Dom
历史建筑可视化模型。Blender 5.2 LTS，单位 m，运行说明见随附图册。
请从空白后台会话生成，避免影响未保存项目。
blender -b --factory-startup -t 12 --python-exit-code 1 -P Koelner_Dom.py -- --out "/path/to/Koelner_Dom.blend"
历史时段采用不等时距。细部为独立绘制的复原表达，不具备测绘精度。
"""
import os, sys, math, time, random, json, argparse
from math import pi, sin, cos, sqrt, atan2, hypot, radians as rad, tan, acos, floor, ceil, tau
from contextlib import contextmanager
from collections import Counter, defaultdict
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler
T0=time.perf_counter()
P=argparse.ArgumentParser(description='Kölner Dom | architectural study')
P.add_argument('--out',default=str(Path(__file__).resolve().with_suffix('.blend')))
P.add_argument('--stats',default='')
P.add_argument('--force',action='store_true')
P.add_argument('--no-copy',action='store_true')
opts=P.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background:
    raise RuntimeError('请从命令行以 -b --factory-startup 运行，保护当前工程。')
OUT=Path(opts.out).expanduser().resolve()
if OUT.suffix.lower()!='.blend':raise ValueError('目标文件请使用 .blend 扩展名。')
if OUT.exists() and not opts.force:
    raise FileExistsError('请换用空路径，或明确传入 --force 以覆盖同名文件。')
OUT.parent.mkdir(exist_ok=True,parents=True)
def log(*a):
    print('DOM %6.2fs'%(time.perf_counter()-T0),*a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.edit.use_global_undo=False
S=bpy.context.scene
S.name='01   历史  ·  Baugeschichte'
S.unit_settings.system='METRIC'
S.unit_settings.scale_length=1
S.unit_settings.length_unit='METERS'
rng=random.Random(1248)
SIG=(-1,1)
Z=(0,0,1)
# 平面基线。X 由西向东，Y 由南向北，西立面外缘为 X=0，教堂地坪 Z=0。
X=79.20
M=7.40
B=15.45
W=23.025
CX=120.35
XC=[6.35,15.00,23.9,33.22,40.86,48.50,56.14,63.78,71.80,86.60,94.40,101.72,109.04,116.36]
TX,TY=15.08,15.92
GABLE=61.10
DATES=[
(313,'首位见载的主教'),(550,'洗礼堂遗迹'),(873,'双向祭坛的旧堂'),(970,'盖罗十字架'),(1050,'扩建两条侧廊'),
(1164,'三王圣物抵达'),(1230,'金制圣龛'),(1248,'火灾与奠基'),(1265,'七座放射礼拜堂'),
(1277,'祭衣间祭坛'),(1300,'拱廊与石雕出水兽'),(1322,'高唱诗班祝圣'),(1360,'南塔基础'),(1380,'彼得门'),
(1449,'铸钟与起重机'),(1525,'长期停建'),(1690,'巴洛克龛室与光轮'),(1796,'占领与封闭'),(1804,'圣物归来'),(1816,'两片图纸重聚'),
(1824,'重建营造工坊'),(1842,'复工奠基'),(1848,'侧廊合拢'),(1855,'横厅立面'),
(1860,'铁屋架先行'),(1863,'拆去隔墙'),(1864,'圣龛移入珍宝室'),(1868,'木吊机退场'),(1876,'八角钟楼'),
(1880,'双塔封顶'),(1889,'拆除龛室'),(1906,'长期修护开始'),(1918,'皇帝钟拆解'),(1924,'圣彼得大钟'),(1939,'拆窗与包护'),(1943,'北塔紧急补砖'),(1945,'九跨拱顶毁损'),
(1948,'东部与横厅修复'),(1956,'中殿重新开放'),(1960,'交叉部祭台'),(1971,'八天使与星'),(1973,'恢复圣龛长度'),
(1996,'列为世界遗产'),(1998,'燕巢式管风琴'),(2004,'城市天际线告警'),(2005,'北塔换石'),(2007,'南窗彩色方格'),(2026,'今日的石匠工坊')]
STEP=96
def frame(y):
    if y<=DATES[0][0]: return 1
    for i,(a,b) in enumerate(DATES):
        if a==y:return 1+i*STEP
        if a>y:return 1+(i-1)*STEP+round(STEP*(y-DATES[i-1][0])/(a-DATES[i-1][0]))
    return len(DATES)*STEP+1
FINAL=frame(2026)
INF=9999
# Named component groups. Repeated meshes share vertex data; no external asset path is required.
GROUPS=['底座与铺地','遗址与旧堂','工地与年代构件','基台与柱网','侧廊与环廊','东端礼拜堂','中殿与高窗','肋架与拱壳','双层飞扶壁','南北横厅','屋架与铅屋面','中央交叉塔','西面三门','南北塔下层','方塔与八角层','镂空塔盔','室内陈设','光照与机位']
COL={}
def group(k):
    if k in COL:return COL[k]
    a,*b=k.split('/')
    c=bpy.data.collections.new((f'{int(a):02}   '+GROUPS[int(a)]) if not b else b[-1])
    p=group('/'.join([a]+b[:-1])) if b else S.collection
    p.children.link(c)
    c.color_tag='COLOR_0'+str(1+(int(a)+2)%8)
    COL[k]=c
    return c
def mp(a,b,f):return tuple(x+(y-x)*f for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def v2(xy,z):return (xy[0],xy[1],z)
def off(p,ang,r):return(p[0]+cos(ang)*r,p[1]+sin(ang)*r)
def angle(a,b):return atan2(b[1]-a[1],b[0]-a[0])
def dist(a,b):return hypot(b[0]-a[0],b[1]-a[1])
def circle(n,rot=0):return [(cos(rot+tau*i/n),sin(rot+tau*i/n)) for i in range(n)]
def ang_for_out(a):return a+pi/2
def between(p,q):return (*mp(p,q,.5),angle(p,q))
def rd(x):return round(x,5)
def linepts(a,b,n):return [mp(a,b,i/n) for i in range(n+1)]
def range2(v):return zip(v,v[1:])
def cyc(v):return zip(v,v[1:]+v[:1])
def xyrot(x,y,ang):return (x*cos(ang)-y*sin(ang),x*sin(ang)+y*cos(ang))
def clamp(x,a,b):return max(a,min(b,x))
MAT={}
# Small geometry kernel. Front of a wall points to local -Y; ornaments are swept profiles.
class Geo:
    def __init__(self):
        self.v=[];self.f=[];self.mi=[];self.smooth=[];self.mat={}
        self.tf=None;self.uv={}
    def matid(self,m):
        if m not in self.mat:self.mat[m]=len(self.mat)
        return self.mat[m]
    def vs(self,pts):
        k=len(self.v)
        if self.tf is None:self.v.extend(pts)
        else:
            a,b,c,d,e,f,g,h,i,tx,ty,tz=self.tf
            self.v.extend([(a*x+b*y+c*z+tx,d*x+e*y+f*z+ty,g*x+h*y+i*z+tz) for x,y,z in pts])
        return k
    def faces(self,faces,m,sm=False):
        self.f.extend(faces);self.mi.extend([self.matid(m)]*len(faces));self.smooth.extend([sm]*len(faces))
    def mesh(self,nm):
        me=bpy.data.meshes.new(nm)
        me.from_pydata(self.v,[],self.f)
        for m in self.mat:me.materials.append(MAT[m])
        if self.f:
            me.polygons.foreach_set('material_index',np.asarray(self.mi,dtype=np.int32))
            me.polygons.foreach_set('use_smooth',np.asarray(self.smooth,dtype=np.bool_))
        if self.uv:
            layer=me.uv_layers.new(name='Glass')
            coords=np.zeros((len(self.v),2),dtype=np.float32)
            for j,pt in self.uv.items():coords[j]=pt
            ids=np.empty(len(me.loops),dtype=np.int32);me.loops.foreach_get('vertex_index',ids)
            layer.uv.foreach_set('vector',coords[ids].ravel())
        me.update()
        return me
geo=None
@contextmanager
def local(x=0,y=0,z=0,r=0,s=1,rx=0,ry=0):
    old=geo.tf
    sc=(s,s,s) if isinstance(s,(float,int)) else s
    R=Euler((rx,ry,r),'XYZ').to_matrix() @ Matrix.Diagonal(Vector(sc))
    t=Vector((x,y,z))
    if old:
        Q=Matrix((old[:3],old[3:6],old[6:9]))
        t=Q@t+Vector(old[9:])
        R=Q@R
    geo.tf=tuple(c for row in R for c in row)+tuple(t)
    try:yield
    finally:geo.tf=old
def box(x,y,z,w,d,h,m='ash',bevel=0):
    if min(w,d,h)<.00001:return
    if bevel>0:
        b=min(bevel,.35*min(w,d,h))
        def pts(z,w,d,b):
            a=w*.5;e=d*.5
            return [(x+i,y+j,z) for i,j in [(-a+b,-e),(a-b,-e),(a,-e+b),(a,e-b),(a-b,e),(-a+b,e),(-a,e-b),(-a,-e+b)]]
        stack([pts(z,w-b*2,d-b*2,b*.28),pts(z+b,w,d,b),pts(z+h-b,w,d,b),pts(z+h,w-b*2,d-b*2,b*.28)],m)
        return
    a=x-w/2;b=x+w/2;c=y-d/2;d=y+d/2;e=z+h
    k=geo.vs([(a,c,z),(b,c,z),(b,d,z),(a,d,z),(a,c,e),(b,c,e),(b,d,e),(a,d,e)])
    geo.faces([(k+3,k+2,k+1,k),(k+4,k+5,k+6,k+7),(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7)],m)
def stack(rings,m='ash',sm=False,cap=True,loop=False):
    if len(rings)<2 or not rings[0]:return
    n=len(rings[0])
    k=geo.vs([p for ring in rings for p in ring])
    end=k+n*(len(rings)-1)
    fs=[]
    for off0 in range(k,end+int(loop)*n,n):
        l=off0+n if off0<end else k
        fs.extend([(off0+j,off0+(j+1)%n,l+(j+1)%n,l+j) for j in range(n)])
    geo.faces(fs,m,sm)
    if cap and not loop:geo.faces([tuple(range(k+n-1,k-1,-1)),tuple(range(end,end+n))],m)
def poly3(pts,m='ash',sm=False):
    if len(pts)<3:return
    k=geo.vs(pts)
    geo.faces([tuple(range(k,k+len(pts)))],m,sm)
def ccw(poly):
    return poly if sum(a[0]*b[1]-a[1]*b[0] for a,b in cyc(poly))>0 else poly[::-1]
def poly_z(poly,z,h,m='ash'):
    poly=ccw(poly)
    if h<.00001:poly3([v2(pt,z) for pt in poly],m)
    else:stack([[v2(pt,a) for pt in poly] for a in (z,z+h)],m)
def poly_y(poly,y,d,m='ash'):
    if len(poly)<3:return
    poly=ccw(poly)
    if d<.00001:poly3([(x,y,z) for x,z in poly],m)
    else:stack([[(x,a,z) for x,z in poly] for a in (y+d/2,y-d/2)],m)
def lathe(x,y,profile,m='ash',n=12,r=0,sm=False):
    u=circle(n,r)
    stack([[(x+a*max(.001,t),y+b*max(.001,t),z) for a,b in u] for z,t in profile],m,sm)
def col(x,y,z,r,h,m='ash',n=12,top=None,rot=0,sm=False):
    if h<.0001:return
    lathe(x,y,[(z,r),(z+h,r if top is None else top)],m,n,rot,sm)
def ball(x,y,z,r,m='ash',n=8,rh=None):
    rr=(r,r,r) if isinstance(r,(int,float)) else r
    if rh is None:rh=max(4,n//2)
    u=circle(n)
    stack([[(x+rr[0]*a*max(.015,sin(pi*j/rh)),y+rr[1]*b*max(.015,sin(pi*j/rh)),z-rr[2]*cos(pi*j/rh)) for a,b in u] for j in range(rh+1)],m,True)
def beam(p,q,r,m='ash',n=6,r2=None,sm=False):
    a=Vector(p);d=Vector(q)-a
    if d.length_squared<1e-10:return
    d.normalize()
    u=d.cross(Vector(Z if abs(d.z)<.96 else (1,0,0))).normalized();v=d.cross(u)
    if type(r)==tuple:
        o=[u*(x*r[0]/2)+v*(y*r[1]/2) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
        b=o if r2 is None else [t*r2 for t in o]
    else:
        o=[u*i+v*j for i,j in circle(n)]
        b=[t*(r2 if r2 is not None else r) for t in o]
        o=[t*r for t in o]
    stack([[tuple(a+t) for t in o],[tuple(Vector(q)+t) for t in b]],m,sm)
def sweep(pts,r,m='ash',n=6,closed=False,sm=False,up=(0,1,0)):
    if len(pts)<2:return
    pts=[Vector(p) for p in pts]
    if (pts[0]-pts[-1]).length<1e-6:closed=True;pts.pop()
    if len(pts)<2:return
    shape=([(-r[0]*.5,-r[1]*.5),(r[0]*.5,-r[1]*.5),(r[0]*.5,r[1]*.5),(-r[0]*.5,r[1]*.5)] if isinstance(r,tuple) else [(a*r,b*r) for a,b in circle(n)])
    rings=[];k=len(pts)
    a=Vector(up)
    for i,p in enumerate(pts):
        t=pts[(i+1)%k if closed or i+1<k else i]-pts[i-1 if closed or i else 0]
        if t.length_squared<1e-12:continue
        t.normalize();u=t.cross(a)
        if u.length_squared<1e-9:u=t.orthogonal()
        u.normalize();v=t.cross(u)
        if not closed:a=-v
        rings.append([tuple(p+u*x+v*y) for x,y in shape])
    stack(rings,m,sm,not closed,closed)
def trim(pts,y,r,m='trim',n=6,closed=False,sm=False):
    sweep([(x,y,z) for x,z in pts],r,m,n,closed,sm)
def ring(x,y,z,R,t,m='trim',N=32,n=6,scale=1):
    trim([(x+R*c,z+R*s*scale) for c,s in circle(N)],y,t,m,n,True,True)
def orbit(x,y,z,R,t,m='trim',N=16,n=6):
    sweep([(x+R*c,y+R*s,z) for c,s in circle(N)],t,m,n,True,True,Z)
def slab(a,b,z,w,h,m='ash',bevel=0):
    with local(*mp(a,b,.5),r=angle(a,b)):box(0,0,z,dist(a,b),w,h,m,bevel)
CACHE={}; PARTS=[]; STATS=Counter()
def make(fn,*args):
    global geo
    key=(fn.__name__,args)
    if key in CACHE:return CACHE[key]
    old=geo;geo=Geo()
    fn(*args)
    if not geo.f:raise ValueError(str(key))
    me=geo.mesh(fn.__name__+' · %03d'%len(CACHE))
    geo=old;CACHE[key]=me
    return me
def place(k,name,me,loc=(0,0,0),rot=0,life=1248,stage=None,seq=.5,scale=1):
    o=bpy.data.objects.new(name,me)
    group(k).objects.link(o)
    o.location=loc
    o.rotation_euler=(0,0,rot) if isinstance(rot,(int,float)) else rot
    if scale!=1:o.scale=(scale,scale,scale) if isinstance(scale,(float,int)) else scale
    if isinstance(life,(int,float)):life=((life,INF),)
    elif isinstance(life[0],(int,float)):life=(life,)
    if stage is None:stage=int(k.split('/')[0])
    o['图层']=k
    o['起始年']=int(life[0][0]);o['构件类别']=stage
    o['年代']=' / '.join([str(u)+'–'+(str(v) if v!=INF else '今') for u,v in life])
    PARTS.append((o,tuple(life),stage,seq))
    STATS[k.split('/')[0]]+=len(me.polygons)
    return o
def part(k,name,fn,args=(),xy=(0,0),rot=0,life=1248,stage=None,seq=.5,z=0,scale=1):
    return place(k,name,make(fn,*args),v2(xy,z),rot,life,stage,seq,scale)
def unitsig(a):return '北' if a>0 else '南'
def axispart(k,name,fn,args,a,b,life,stage=None,seq=.5,z=0):
    return part(k,name,fn,(rd(dist(a,b)),)+args,mp(a,b,.5),angle(a,b),life,stage,seq,z)
# 着色。墙面灰缝按世界标高对齐，细部沿构件连续变化。玻璃图案全部由公式生成。
def rgba(css,fac=1):
    col=bytes.fromhex(css)
    return tuple(((v/255+.055)/1.055)**2.4*fac for v in col)+(1,)
def tones(c,f):return tuple(x*f for x in c[:3])+(1,)
class Graph:
    def __init__(self,t):
        self.t=t
        self.t.nodes.clear()
    def nd(self,kind,x,y,ins=None,**kwargs):
        nd=self.t.nodes.new('ShaderNode'+kind);nd.location=(x,y)
        for name,value in kwargs.items():setattr(nd,name,value)
        if ins:
            for k,v in ins.items():self.inp(nd,k,v)
        return nd
    def inp(self,nd,i,v):
        if isinstance(v,bpy.types.NodeSocket):self.t.links.new(v,nd.inputs[i])
        else:nd.inputs[i].default_value=v
    def tex(self,src,x,y,scale,detail=3,rough=.62):
        return self.nd('TexNoise',x,y,{'Scale':scale,'Detail':detail,'Roughness':rough,'Vector':src}).outputs[0]
    def ramp(self,src,x,y,pts):
        nd=self.nd('ValToRGB',x,y,{0:src})
        c=nd.color_ramp
        c.elements.remove(c.elements[1])
        for i,(v,col) in enumerate(pts):
            e=c.elements.new(v) if i else c.elements[0]
            e.position=v;e.color=col
        return nd.outputs[0]
    def mix(self,a,b,x,y,fac=.5,mode='MIX'):
        return self.nd('MixRGB',x,y,{0:fac,1:a,2:b},blend_type=mode).outputs[0]
    def num(self,op,a,b,x,y):
        return self.nd('Math',x,y,{0:a,1:b},operation=op).outputs[0]
def base(key,name,col,metal=0,rough=.7):
    m=MAT[key]=bpy.data.materials.new(name)
    m.diffuse_color=rgba(col);m.roughness=rough;m.metallic=metal
    if not m.use_nodes:m.use_nodes=True
    t=Graph(m.node_tree)
    bs=t.nd('BsdfPrincipled',600,210,{0:rgba(col),'Roughness':rough,'Metallic':metal,'Specular IOR Level':.31})
    out=t.nd('OutputMaterial',1050,200,{0:bs.outputs[0]})
    return m,t,bs,out
def stone(key,name,css,kind=0,tone=.45,rough=.79,metal=0):
    # kind = 1 stone, 2 weathered, 3 floor, 4 lead, 5 timber, 6 brick, 7 neutral grit
    m,g,bs,out=base(key,name,css,metal,rough)
    N=g.nd
    c=rgba(css)
    tone *= .45 if kind==4 else .31 if kind==3 else .54 if kind in (1,2) else .76
    p=N('NewGeometry',-1660,200).outputs['Position']
    xyz=N('SeparateXYZ',-1460,-80,{0:p}).outputs
    if kind==5:
        p=N('VectorMath',-1430,370,{0:p,1:(5,5,.5)},operation='MULTIPLY').outputs[0]
    surface=g.tex(p,-1130,660,.29 if kind in (1,2) else .65,5,.67)
    large=g.ramp(surface,-880,660,[(.28,tones(c,(1-tone)*.874)),(.445,tones(c,.86-tone*.28)),(.54,tones(c,1.06)),(.66,tones(c,1+tone)),(.8,tones(c,1+tone*1.4))])
    grain=g.tex(p,-880,350,6 if kind!=5 else 4.2,4,.61)
    b=g.ramp(grain,-620,370,[(.26,rgba('56534f')),(.52,rgba('ddd9d2')),(.69,rgba('fffdf6',1.52))])
    diffuse=g.mix(large,b,-290,520,tone*.455,'MULTIPLY')
    pore=g.tex(p,-385,-470,46,2)
    if kind in (1,2,3,6):
        if kind!=3:
            x=g.num('ADD',xyz[0],xyz[1],-1240,-30)
            p2=N('CombineXYZ',-1040,-70,{0:x,1:xyz[2]}).outputs[0]
        else:p2=p
        w,h,j=({1:(.99,.43,.008),2:(1.04,.51,.009),3:(1.1,.72,.009),6:(.36,.135,.009)})[kind]
        brick=N('TexBrick',-780,-60,{'Vector':p2,'Color1':rgba('fdfdfd',1.18),'Color2':rgba('c8c3bf'),'Mortar':rgba('585557'),'Scale':1,'Mortar Size':j,'Mortar Smooth':.66,'Brick Width':w,'Row Height':h})
        if kind==3:brick.offset=.0
        diffuse=g.mix(diffuse,brick.outputs[0],-48,440,.42 if kind==3 else .611 if kind in (1,2) else .82,'MULTIPLY')
        bump=N('Bump',90,-130,{'Height':brick.outputs[1],'Distance':j*.86,'Strength':.60},invert=True)
    else:bump=None
    if kind in (1,2):
        # 雨水冲刷与烟垢。避免以单一灰色呈现不同风化面。
        vec=N('VectorMath',-890,-470,{0:p,1:(1.1,1.1,.105)},operation='MULTIPLY').outputs[0]
        weather=g.tex(vec,-671,-490,1.05,4,.59)
        film=g.ramp(weather,-230,-820,[(.28,rgba('292932')),(.47,rgba('b5b5b0')),(.58,rgba('f7f4ec')),(.69,rgba('fffcf5',1.04))])
        diffuse=g.mix(diffuse,film,238,412,.45 if kind==2 else .236,'MULTIPLY')
    normals={'Distance':.011 if kind not in (4,5) else .005,'Strength':.44,'Height':pore}
    if bump:normals['Normal']=bump.outputs[0]
    g.inp(bs,'Normal',N('Bump',368,-178,normals).outputs[0])
    g.inp(bs,'Base Color',diffuse)
    return m
def glass_atlas(variant):
    # Original textures for patterned lancets, grisaille, south pixel grid and heraldic glass.
    # The motif is independently designed. Coordinates increase from bottom to top.
    n=1024 if variant!=2 else 1260
    h=n*2 if variant!=2 else 2124
    yy,xx=np.mgrid[0:h,0:n].astype('f')
    xx=(xx+.5)/n; yy=(yy+.5)/h
    im=np.zeros((h,n,4),dtype='f');im[:,:,3]=1
    rnd=np.random.default_rng(286+variant)
    def paint(mask,col):
        if type(col)==str:col=rgba(col)[:3]
        for j in range(3):
            im[:,:,j][mask]=col[j] if isinstance(col,tuple) else col[:,:,j][mask]
    if variant==2:
        palette=['c7352b','4c79aa','f1d896','a8bc76','76b8ca','91b37c','d98e52','f5e371','e7b4b7','8a255d','73454c','266999','466b8d','233475','f6e7c4','a62624','429e9d','5b7a43','ac725e','5e7080','773e7e','ee8e43','fff9d4','e5e9cf','3573b2','bd5182','516957','e67665','89898f','f9eada','cfdcbb','258686','f4d08f','f5ae60','fffac7','89b1af']
        pal=np.array([rgba(x)[:3] for x in palette],dtype='f')
        pal=np.concatenate((pal,pal**.76*.776),axis=0)
        data=pal[rnd.integers(0,len(pal),(118,35))]
        data=np.concatenate((data,data[:,::-1]),1)
        im[:,:,:3]=data[(yy*118).astype(int),(xx*70).astype(int)]
        im[:,:,:3]*=np.where(((yy*118)%1<.07)|((xx*70)%1<.07),.04,1)[:,:,None]
    else:
        ruby='af1825';blue='2e4dba';azure='69c5ec';bone='f6edc8';gold='ffc646';moss='64b393';ebony='141723';ivory='fffbe9'
        u=xx*4;v=yy*4
        x=(u%1-.5);z=(v%1-.5)*2
        ident=(np.floor(u)+np.floor(v)*2).astype(int)%4
        rr=np.hypot(x,z)
        t=np.arctan2(x,z)
        def on(mask,css):paint(mask,css)
        def stripes(s,w):return np.abs((s+.5)%1-.5)<w
        def ellipse(a,b,w,h,css,ring=.008):
            mask=((x-a)/w)**2+((z-b)/h)**2
            on(mask<=1,ebony)
            on(mask<(1-ring/w)**2,css)
        on(xx>0,'bac8b6' if variant==1 else '3e5aa1')
        on((np.floor((x+z)*6)+np.floor((x-z)*6))%2==1,'e6e8d8' if variant==1 else '5889c4')
        on(stripes((x+z)*6,.023)|stripes((x-z)*6,.023),ebony)
        on(stripes(v,.071),ruby if variant!=1 else 'eae3d2')
        on(stripes(v,.053),gold)
        on(stripes(v,.046),'243e84')
        on(np.hypot((x*8)%1-.5,(z*8)%1-.5)<.2,gold if variant!=1 else 'c8d0c1')
        for a,b,c in ((.393,.015,ebony),(.41,.012,gold),(.453,.029,ruby),(.487,.009,bone)):
            on(np.abs(abs(x)-a)<b,c)
        on((abs(x)>.423)&stripes(z*6,.17),bone)
        if variant==3:
            r=np.hypot(x,(z+.5)%1-.5)
            tt=np.arctan2(x,(z+.5)%1-.5)
            for w,c in ((.38,ebony),(.366,gold),(.345,ruby),(.317,blue),(.302,bone),(.289,'3e6eaa')):
                on(r<w,c)
            for w,c in ((.255,ebony),(.242,gold),(.221,ruby),(.196,blue),(.147,azure)):
                on(r<w*(.82+.18*np.cos(8*tt)),c)
            on((r<.304)&(abs(np.sin(8*tt))<.075),ebony)
            on(r<.079,gold);on(r<.046,ruby)
        elif variant in (0,4):
            on(np.abs(x)<.36,'113176');on((abs(x)<.363)&(ident%2==1),ruby)
            on((np.abs(x)<.374)&(stripes((x+z)*5,.025)|stripes((x-z)*5,.025)),ebony)
            on((abs(x)<.37)&(z<-.76),'404d70')
            for t0,c in ((.005,ebony),(.04,gold),(.055,bone),(.073,ebony)):
                on((z>.89-1.44*abs(x)-t0)&(z<.9-1.44*abs(x)-t0+.038)&(abs(x)<.39),c)
            for w,c in ((.021,ebony),(.016,gold),(.007,ivory)):
                on((abs(abs(x)-.318)<w)&(z<.44)&(z>-.79),c)
            on(stripes(z*12,.14)&(z<.48)&(abs(x)>.29)&(abs(x)<.344),'be943f')
            ellipse(0,.30,.234,.237,ebony);ellipse(0,.3,.225,.225,gold)
            ellipse(0,.30,.20,.209,'db8a25')
            ellipse(0,.30,.136,.182,'805132')
            for j,cc in enumerate(['ad282c','3366c9','328069','a6356e']):
                on((ident==j)&(abs(x)<np.minimum(.232,.165-.11*z))&(z<.12-.42*abs(x))&(z>-.745+.035*np.cos(27*x)),cc)
            on((z<.11)&(z>-.75)&(abs(x)<.222)&(stripes(x*12+.6*np.sin(z*3+3*x),.048)),ebony)
            on((abs(abs(x)-(.03+.145*(.15-z)))<.019)&(z<.16)&(z>-.725),gold)
            ellipse(0,.277,.088,.12,'eec28f')
            ellipse(0,.134,.061,.048,bone)
            ellipse(-.032,.291,.013,.009,ebony);ellipse(.031,.291,.013,.009,ebony)
            on((abs(x)<.062)&(z>.17)&(z<.22+.04*abs(x)*12),'925936')
            on((z>.384)&(z<.436-.043*np.cos(60*x))&(abs(x)<.106),gold)
            ellipse(.094,-.07,.037,.056,'eac69a')
            on((abs(x+.16)<.012)&(z>-.71)&(z<.39),gold)
            on((abs(z-.325)<.013)&(abs(x+.16)<.058),gold)
            on((abs(x)<.32)&(z>-.829)&(z<-.756),gold)
        else:
            on((abs(x)<.31)&(abs(z)<.79)&(np.abs(np.cos(7*np.arctan2(x,z)))<.05),'f2eeda')
        if variant==4:
            # Grisaille fields above the low band of kings.
            high=v>1.029
            on(high,'d4ddcc')
            on(high&((np.floor((x+z)*5)+np.floor((x-z)*5))%2==1),'e2e5d6')
            on(high&(stripes((x+z)*5,.023)|stripes((x-z)*5,.023)),ebony)
            on(high&(abs(x)>.427),'fbf0d8')
            on(high&(abs(x)>.445)&stripes(z*6,.22),'448fc6')
            on(high&(np.abs(abs(x)-.422)<.013),'7c4354')
            on(high&stripes(v*2,.021),'845025')
            on(high&stripes(v*2,.011),'efcf74')
            on(high&(np.hypot(x*5%1-.5,z*5%1-.5)<.16),'c5994f')
            on(high&(np.hypot(x*5%1-.5,z*5%1-.5)<.095),'347496')
        on(stripes(v*3,.012)|stripes(u,.012),ebony)
        im[:,:,:3]*=rnd.uniform(.68,1.12,(h,n,1)).astype('f')
    img=bpy.data.images.new(['列王像 · 新绘','菱格浅色玻璃','南窗 · 独立方格构图','轮花 · 红蓝玻璃','高窗 · 列王与浅色花玻璃'][variant],width=n,height=h,alpha=True)
    img.pixels.foreach_set(im.ravel());img.update();img.pack()
    return img
def glass(key,name,css,img,strength):
    # 玻璃正面接收天空反射，背面显示透光的色层。阴影射线透过玻璃着色。
    m,g,bs,out=base(key,name,css,.18,.21)
    uv=g.nd('TexCoord',-1050,100).outputs['UV']
    tex=g.nd('TexImage',-820,160,{0:uv},image=img)
    albedo=tex.outputs[0]
    geom=g.nd('NewGeometry',-610,-390)
    back=geom.outputs['Backfacing']
    lp=g.nd('LightPath',250,-580)
    g.inp(bs,0,g.mix(albedo,rgba('223148'),-280,210,.82,'MULTIPLY'))
    g.inp(bs,'Emission Color',albedo)
    g.inp(bs,'Emission Strength',g.num('ADD',g.num('MULTIPLY',back,strength,-335,-160),.034,-77,-90))
    ts=g.nd('BsdfTransparent',344,560,{0:g.mix(albedo,rgba('f4f1ee'),-120,628,.06)})
    mix=g.nd('MixShader',865,420,{0:lp.outputs['Is Shadow Ray'],1:bs.outputs[0],2:ts.outputs[0]})
    g.inp(out,0,mix.outputs[0])
    try:m.cycles.emission_sampling='NONE'
    except Exception:pass
def materials():
    stone('ash','01  斑驳粗面岩 · 砌块','81796d',1,.59)
    stone('trim','02  石灰岩 · 切面','b2a18e',1,.47)
    stone('soot','03  砂岩 · 烟黑墙','5b5651',2,.71)
    stone('edge','04  砂岩 · 受雨棱线','8e8375',2,.62)
    stone('dark','05  积垢与基脚','57554f',2,.68)
    stone('clean','06  修换石块','c6b9a2',1,.54)
    stone('in','07  柱束 · 浅色石','b9a78e',1,.34)
    stone('plaster','08  拱间填面','d9cdb7',7,.23)
    stone('lead','09  铅板 · 氧化层','84909a',4,.28,.46,.47)
    stone('lead2','10  铅板 · 深色','5f6b77',4,.37,.53,.42)
    stone('seam','11  立边咬合','a8b1b9',4,.27,.41,.57)
    stone('tile','12  旧堂 · 烧瓦','995339',6,.42)
    stone('brick','13  战时填砖','90432c',6,.71)
    stone('wood','14  栗木','805032',5,.61)
    stone('oak','15  橡木 · 深色','493026',5,.48,.41)
    stone('patina','16  青铜 · 铜绿','48726a',4,.73,.47,.51)
    stone('iron','17  熟铁','363944',4,.26,.46,.75)
    stone('bell','17a  古铜 · 钟身','806248',4,.62,.39,.724)
    base('burnished','17b  钟饰 · 抛光','b0905a',.77,.32)
    stone('floor','18  内堂石灰岩地坪','9d907b',3,.34,.39)
    stone('plaza','19  广场 · 大板','928e86',3,.41,.6)
    stone('terrain','20  碎石与夯土','958369',7,.81)
    stone('old','21  旧堂 · 砖灰','cfb28e',1,.26)
    stone('marble','22  黑色石灰岩','363333',7,.72,.32)
    for k,n,c,metal,rough in [('black','窗洞阴影','15181c',0,.85),('bronze','铜门','39372f',.71,.58),('gold','鎏金','e3ad4f',.84,.27),('cream','白色雕刻','dfd2b7',.01,.65),('red','绛红','75201d',.05,.57),('lapis','青金','233859',.18,.38),('rope','麻缆','998261',.06,.9),('cloth','帆布','c6ab7e',.01,.84),('brass','黄铜','aa7936',.74,.3)]:
        base(k,n,c,metal,rough)
    for i,vs in enumerate([('kings','玻璃 · 高唱诗班','44536e',3.6),('clear','玻璃 · 浅色铅条','697682',2.7),('pixel','玻璃 · 南横厅','6a5670',3.1),('rose','玻璃 · 礼拜堂','384768',3.6),('high','高窗 · 列王与浅色花玻璃','708597',2.65)]):
        glass(*vs[:3],glass_atlas(i),vs[3])
    for k,n,c,pwr in [('light','琥珀光','ffbf65',5),('fire','烛芯','ffb64d',23)]:
        m,g,bs,out=base(k,n,c);g.inp(bs,'Emission Color',rgba(c));g.inp(bs,'Emission Strength',pwr)
        try:m.cycles.emission_sampling='NONE'
        except Exception:pass
    for k,n,c,metal,rough in (
        ('enamel','珐琅蓝','1c5685',.43,.224),('gem_red','红色宝石','a32532',.35,.146),('gem_blue','蓝色宝石','24708e',.42,.167),('gem_gr','绿色宝石','1b6461',.36,.14),
        ('silver','银与锡管','cbcdca',.86,.264),('amber','黄金','efb54d',.77,.214),('relic','鎏金银','f9d787',.71,.244),('filigree','金丝','e5a53e',.851,.321),('aureole','金箔底','cf9a53',.33,.562),
        ('candle','象牙蜡','fff5d9',.05,.728),('wrought','熟铁 · 栅栏','343431',.63,.36),('verdigris','彩绘青绿','527472',.074,.451),('umber','赭石红','a2482a',.036,.599),
        ('skin','雕像 · 膜彩','d7b192',.02,.651),('panel','胡桃木色','572818',.02,.419),('whiteoak','浅橡木','886044',.05,.404),('pale','壁画米白','dbb990',.03,.659),
        ('creamstone','镶嵌地坪 · 浅','e4d6b5',.03,.462),('tealstone','镶嵌地坪 · 深','3c4c50',.02,.446),('terracotta','镶嵌地坪 · 陶','985b3f',.01,.473),('redwood','红褐漆木','5e3020',.05,.354)):
        base(k,n,c,metal,rough)
    log('Materials',len(MAT))
# 双圆心尖拱。a 为半跨，h 为拱矢，rise 从起拱线计算。各道券口共圆心。
def arch(x,z,a,h,n=14,ext=0):
    R=(h*h+a*a)/(2*a)
    u=acos(clamp((R-a)/(R+ext),-1,1))
    L=[(x-a+R-(R+ext)*cos(u*i/n),z+(R+ext)*sin(u*i/n)) for i in range(n+1)]
    return L+[(2*x-t,b) for t,b in L[-2::-1]]
def archpt(z,a,h,u):
    R=(h*h+a*a)/(2*a)
    return z+sqrt(max(0.,R*R-(R-a+abs(u))**2))
def apath(x,z,a,h,base,n=14,ext=0):
    p=arch(x,z,a,h,n,ext)
    if base<z-.0001:return [(x-a-ext,base)]+p+[(x+a+ext,base)]
    return p
def spandrel(x,y,z,a,h,top,d,m='ash',n=14):
    p=arch(x,z,a,h,n)
    if top<z+h:raise ValueError('Insufficient head room')
    poly_y(p+[(x+a,top),(x-a,top)],y,d,m)
def holewall(w,lo,hi,width,b,spring,rise,depth,m='ash',x=0,y=0,n=14):
    a=width/2
    for l in SIG:
        width0=w/2-a-x*l
        box(x+l*(a+width0/2),y,lo,width0,depth,hi-lo,m)
    box(x,y,lo,width,depth,b-lo,m)
    spandrel(x,y,spring,a,rise,hi,depth,m,n)
def mold(x,y,z,a,h,b,sz,m='trim',count=2,n=14,both=False):
    # 模制拱圈；深进的连续槽与圆肋
    for line in range(count):
        t=line*sz*1.85
        p=apath(x,z,a,h,b,n,t+sz*.52)
        trim(p,y-t*.61,(sz*1.58,sz*(2.65 if both else 1.5)),m,4)
        trim(p,y-t*.61-sz*(1.35 if both else .88),sz*.67,m,8,False,True)
        if count>=3:
            trim(apath(x,z,a,h,b,n,t+sz*1.21),y-t*.61-sz*.67,sz*.30,'dark' if m in ('edge','soot') else m,6)
def foils(x,y,z,r,t,k=4,m='trim',angle=pi/2,res=8,outline=False):
    if r<.019:return
    u=pi/k
    d=r/(1+sin(u)*1.07);R=r-d
    a=pi/2+u-acos(clamp(d*sin(u)/R,0,1))
    pts=[]
    for j in range(k):
        f=angle+j*tau/k
        for i in range(res):
            th=f-a+2*a*i/res
            pts.append((x+d*cos(f)+R*cos(th),z+d*sin(f)+R*sin(th)))
    trim(pts,y,t,m,6,True)
    if outline:ring(x,y,z,r+t*1.2,t*1.18,m,max(24,5*k))
def wheel(x,y,z,r,t,m='trim',k=6,mode=1):
    if r<.06:return
    ring(x,y,z,r,t,m,36,8)
    if mode>1:ring(x,y-t*.77,z,r+t*.92,t*.46,m,36)
    if mode==0:
        foils(x,y,z,r-1.1*t,t*.69,k,m);return
    rho=(r-t)/(1+sin(pi/k));rs=rho*sin(pi/k)
    ring(x,y,z,max(t*.4,rho-rs),t*.67,m,24)
    for j in range(k):
        f=tau*j/k+pi/2
        a=x+rho*cos(f);b=z+rho*sin(f)
        ring(a,y,b,rs,t*.65,m,16,5)
        if mode>=2:
            foils(a,y-.1*t,b,rs-t*.77,t*.36,3,m,f+pi,6)
            beam((x+(rho+rs*.3)*cos(f+pi/k),y,z+(rho+rs*.3)*sin(f+pi/k)),(x+r*cos(f+pi/k),y,z+r*sin(f+pi/k)),t*.48,m)
    if mode>=2 and rho-rs>t*1.8:foils(x,y,z,(rho-rs)-.8*t,t*.45,k,m,0,5)
def ogee(x,y,z,w,h,t,m='trim'):
    L=[]
    for i in range(13):
        u=i/12
        L.append((x-w*.5*(1-u),z+h*(.46*u**.54+.54*u**4.7)))
    trim(L+[(2*x-a,b) for a,b in L[-2::-1]],y,t,m)
def pane(x,y,b,spring,a,rise,mat,leaves=4,off=0,n=16):
    if not mat:return
    pts=ccw(apath(x,spring,a+.014,rise,b-.016,n))
    base=len(geo.v)
    poly3([(i,y,j) for i,j in pts],mat)
    u=1/(8*a/max(1,leaves));v=u/2
    if mat=='pixel':u=1/(2*a);v=1/(spring+rise-b)
    if mat=='high':v=.999/(spring+rise-b)
    for k,(i,j) in enumerate(pts):geo.uv[base+k]=((i-x+a)*u+off,(j-b)*v)
def tripoint(x,y,s,a,h,t,m='trim'):
    # central cusp with two small cusps; drawn within a pointed lancet
    pts=[(-.99,0),(-.94,.21),(-.79,.34),(-.56,.43),(-.38,.39),(-.48,.52),(-.48,.62),(-.36,.76),(-.18,.86),(0,.93)]
    pts=pts+[(-u,v) for u,v in pts[-2::-1]]
    trim([(x+i*a,s+j*h) for i,j in pts],y,t,m,5)
def tracery(x,y,b,s,a,h,lights,m='trim',bar=.10,fine=True,crown=0):
    # Large tracery lights break down into arch pairs; the eyes of the resulting spandrels remain open.
    t=bar
    def branch(x0,b0,z0,A,H,num,depth):
        if num<=1:
            tripoint(x0,y-.04,z0-.16*A,A*.99,H+.12*A,t*.48,m)
            return
        if num==3:
            for i in range(3):
                a0=A/3
                X0=x0+2*a0*(i-1);sp=z0+H*(.1 if i==1 else -.13)
                h0=min(1.72*a0,.52*H)
                trim(arch(X0,sp,a0,h0,8),y,t*.77,m)
                tripoint(X0,y-.03,sp,a0,h0,t*.37,m)
                if i<2:box(X0+a0,y,b0,t*1.8,t*2.65,sp-b0+.16,m)
            for l in SIG:foils(x0+l*.40*A,y,z0+H*.395,.219*A,t*.53,4,m,pi/2,7,True)
            foils(x0,y,z0+H*.737,min(.247*A,.189*H),t*.55,5,m,pi/2,7,True)
            return
        T=t*(1 if depth==0 else .76 if depth==1 else .56)
        h0=H*(.495 if num>=4 else .58)
        dz=(.09 if num>=4 else .03)*H
        baseline=z0-dz
        if depth==0 and num>=4 and crown:baseline-=.11*H
        for l in SIG:
            half=A/2
            x1=x0+l*half
            trim(arch(x1,baseline,half,h0,9),y,(T*1.71,T*2.83),m)
            trim(arch(x1,baseline,half,h0,9),y-T*1.30,T*.60,m,6)
            if fine:trim(arch(x1,baseline,half,h0,9),y+T*1.30,T*.46,m,6)
            branch(x1,b0,baseline,half,h0,num//2,depth+1)
        box(x0,y,b0,T*1.63,T*3.1,baseline-b0,m)
        for j in SIG:col(x0,y+j*T*1.48,b0,T*.53,baseline-b0,m,8)
        if num==2:
            foils(x0,y,z0+.59*H,min(.275*A,H*.236),T*.49,4,m,pi/2,7,True)
        else:
            R=min(A*.351,H*(.245 if not crown else .264))
            wheel(x0,y,z0+.596*H,R,T*.70,m,6 if not crown else 8,2 if crown else 0)
            for l in SIG:
                foils(x0+l*.46*A,y,z0+H*.489,min(.110*A,.098*H),T*.39,3,m,pi/2,6,True)
    branch(x,b,s,a,h,lights,0)
def window(x,y,b,s,a,h,lights=4,m='trim',glass='clear',bar=None,fine=True,depth=2,rebar=True,crown=0,inside=False):
    t=bar if bar else clamp((2*a/lights)*.072,.036,.166)
    pane(x,y+.004,b,s,a,h,glass,lights)
    if depth:
        mold(x,y-.21,s,a,h,b,min(.19,t*1.15),m,depth,14)
    if inside:
        mold(x,y+.31,s,a,h,b,t*.95,'in',1)
    if lights>0:tracery(x,y,b,s,a,h,lights,m,t,fine,crown)
    if rebar:
        n=max(3,round((s-b)/min(1.48,3.7*a/lights)))
        for i in range(1,n+1):
            box(x,y-.035,b+(s-b)*i/n,a*2,.073,.047,'iron')
            if inside:box(x,y+.04,b+(s-b)*i/n,a*2,.058,.04,'iron')
        for i in range(lights):
            xx=x-a+(i+.5)*a*2/lights;zz=s+.28*h
            box(xx,y-.045,b,.033,.04,zz-b,'iron')
    box(x,y,b-.10,2*a+.35,.62,.17,m,.022)
def niche(x,y,b,w,h,m='edge',t=None,deep='dark',style=1):
    if h<=0 or w<=0:return
    a=w/2
    rise=min(w*.96,h*.56);s=b+h-rise
    if t is None:t=w*.055
    if deep:poly_y(apath(x,s,a,rise,b,7),y+.012,.045,deep)
    trim(apath(x,s,a,rise,b,8),y-.027,t,m)
    if style>=1:tripoint(x,y-.019,s,a,rise,t*.57,m)
    if style>=2:
        trim(apath(x,s,a,rise,b,8,t*1.46),y-.045,t*.50,m)
        box(x,y,b-.009,w+t*4,t*3,t*1.75,m)
        col(x,y-.06,b,t*.5,s-b+.32*rise,m,6)
def cornice(x,y,z,w,d,h,m='edge',ornate=0):
    box(x,y,z,w,d,h*.66,m)
    box(x,y,z+h*.63,w+.11,d+.14,h*.37,m,min(h*.07,.034))
    if ornate:
        box(x,y,z-.11*h,w-.06,d-.06,h*.25,m)
        box(x,y,z+.27*h,w+.048,d+.07,h*.15,'trim' if m=='edge' else m)
def rail(w,y,z,h=1.04,m='edge',ornate=1,x=0):
    t=h*.063
    box(x,y,z,w,t*4.1,t*1.78,m)
    box(x,y,z+h-t*1.72,w,t*4,t*1.72,m,.019)
    box(x,y,z+h,w,t*4.5,t*.62,m)
    N=max(1,round(w/(h*.85)));a=w/N
    for i in range(N):
        u=x-w/2+(i+.5)*a
        if ornate==1:foils(u,y,z+h*.50,min(h*.355,a*.455),t*.85,4,m,pi/4,5)
        if ornate==2:
            sp=z+.59*h
            trim(apath(u,sp,a/2,h*.333,z+t,6),y,t,m,5)
            tripoint(u,y,sp-.08*h,a/2,h*.40,t*.6,m)
        if ornate==0:box(u,y,z,t*1.45,t*1.9,h,m)
        if i%4==0:box(u-a*.5,y,z,2.43*t,t*3.76,h,m)
def leaf(x,y,z,s,ang=0,m='edge',fancy=False):
    # Stone crockets; curved stalk with folded terminal leaves. Normals sit on the sloping arris.
    c=cos(ang);v=sin(ang)
    def pt(a,b,h):return(x+s*(c*a-v*b),y+s*(v*a+c*b),z+s*h)
    a=pt(0,0,0);b=pt(.44,0,.28);e=pt(.54,0,.61)
    beam(a,b,s*.16,m,5,s*.211)
    beam(b,e,s*.22,m,5,s*.16)
    for l in SIG:beam(b,pt(.46,l*.33,.59),s*.177,m,4,s*.058)
    if fancy:
        ball(*e,(s*.17,s*.171,s*.21),m,6,4)
        for l in SIG:beam(pt(.42,l*.215,.46),pt(.63,l*.285,.65),.156*s,m,5,.027*s)
def flower(x,y,z,h,m='edge',fancy=False):
    R=h*.103
    lathe(x,y,[(z,R*1.17),(z+.11*h,R*1.53),(z+.17*h,R),(z+h*.30,R*.74),(z+.38*h,R*1.11),(z+.46*h,R*.72),(z+h*.66,R*.66),(z+h*.72,R*.94),(z+h*.84,R*.50),(z+h,R*.01)],m,8,pi/8)
    for j in range(4):
        f=j*pi*.5
        leaf(x,y,z+h*.25,h*.341,f,m,fancy)
        if fancy:leaf(x,y,z+h*.611,h*.252,f+pi*.25,m)
def pin(x,y,z,r,h,m='edge',n=4,lux=1,rot=pi/4):
    # profile of a solid subsidiary pinnacle, including gablets and crocket rows
    if r<=0 or h<=0:return
    a=h*.34
    lathe(x,y,[(z,r*1.12),(z+a*.16,r*1.15),(z+a*.23,r*.93),(z+a*.85,r*.91),(z+a*.95,r*1.08),(z+a,r),(z+a*1.15,r*.91),(z+h*.875,r*.111),(z+h*.887,r*.215)],m,n,rot)
    if lux:
        for j in range(n):
            f=j*tau/n+rot
            if lux>=2 or j%(max(1,n//4))==0:
                for i in range(3 if lux==1 else 6):
                    k=(i+.6)/(3 if lux==1 else 6)
                    rr=r*(.927-.786*k)
                    leaf(x+rr*cos(f),y+rr*sin(f),z+h*(.376+.485*k),r*(.43 if lux==1 else .35)*(1-.35*k),f,m)
            if lux>=2:
                ag=f+pi/n;u=off((x,y),ag,r*cos(pi/n)*.925)
                with local(*u,z,ang_for_out(ag)):
                    b=r*sin(pi/n)*.73
                    niche(0,0,.074*h,b*1.73,.231*h,m,r*.06,'dark',1)
                    trim([(-b,-0+.319*h),(0,.47*h),(b,.319*h)],-.032,r*.067,m,5)
        flower(x,y,z+.88*h,.12*h,m)
    else:col(x,y,z+.886*h,r*.23,h*.114,m,6,.003)
def gable(x,y,z,w,h,m='edge',type0=1,cro=True,solid=False):
    # Ornamental triangular Wimperg. The negative spaces are voids, not a texture mask.
    a=w*.5;T=min(.246,w*.031)
    if solid:
        # The triangular backing springs from a curved underside, leaving the entire window head clear.
        under=[(x-a*cos(t*pi/32),z+.422*h*(1-abs(cos(t*pi/32))**1.32)**.612) for t in range(33)]
        for p1,p2 in range2(under):
            u,v=p1[0],p2[0]
            h1=z+h*(1-.92*abs((u-x)/a))
            h2=z+h*(1-.92*abs((v-x)/a))
            poly_y([p1,p2,(v,h2),(u,h1)],y+.292,.411,'soot')
        trim(under,y-.061,(T*.86,T*1.62),'ash',7)
        trim([(u,v+T*.83) for u,v in under],y-.11,T*.364,'trim',7)
        for i in range(2,31,3):
            xx,zz=under[i]
            leaf(xx,y-.169,zz,T*1.323,-pi/2,m)

    for l in SIG:
        p=(x+a*l,y,z);q=(x,y,z+h)
        beam(p,q,(T*2.35,T*1.72),m,4)
        for j in (-1,1):
            beam((x+l*(a+j*1.22*T),y-T,z),(x+j*l*.24*T,y-T,z+h+j*T),T*.50,m,7)
        beam((x+l*(a-.49*T),y-T*1.201,z),(x,y-T*1.201,z+h),T*.35,m,7)
        if cro:
            N=max(4,round(h/(T*4.41)))
            for i in range(1,N):
                t=i/N
                leaf(x+l*(a*(1-t)+T*1.24),y-T*.76,z+t*h,T*2.65,0 if l>0 else pi,m,type0>1)
    if type0:
        R=min(h*.144,w*.132)
        wheel(x,y,z+h*.601,R,T*.44,m,6 if type0>1 else 4,2 if type0>1 else 0)
        for l in SIG:
            foils(x+l*w*.146,y,z+.418*h,R*.62,T*.416,3,m,pi/2,7,True)
            if type0>1 and not solid:
                foils(x+l*w*.29,y,z+.214*h,R*.58,T*.383,4,m,pi/2,7,True)
                trim([(x+l*a*.9,z+h*.08),(x+l*w*.16,z+h*.32),(x,z+.394*h)],y-.075,T*.56,m)
        foils(x,y,z+.832*h,R*.394,T*.3,3,m,pi/2,6,True)
    flower(x,y,z+h-.137,min(w*.25,2.71),m,type0>1)
# 人物群雕以衣褶、头发、手势、书卷等几何来提示尺度。头像与组合不作逐件摹刻。
def effigy(x,y,z,h,m='trim',pose=0,lux=1):
    with local(x,y,z,s=h):
        p=(pose%5-2)*.011;d=1 if pose%2==0 else -1
        for side in SIG:ball(.060*side,.006,-.001,(.045,.085,.028),m,7)
        rings=[]
        n=22 if lux else 11
        for j,(a,r,f) in enumerate([(0,.129,-.01),(.09,.13,0),(.29,.123,-p),(.45,.102,-p),(.51,.107,-p),(.64,.115,0),(.73,.135,p*.7),(.775,.093,p),(.799,.059,p)]):
            pts=[]
            for i in range(n):
                v=tau*i/n
                rr=r*(1+(.116 if j<6 else .05)*sin((9 if lux else 5)*v+a*7+pose))
                pts.append((f+rr*cos(v),rr*sin(v)*.768,a+.012*sin(6*v+pose) if j<2 else a))
            rings.append(pts)
        stack(rings,m,False)
        col(p,0,.762,.045,.087,m,9)
        ball(p,-.008,.876,(.073,.075,.096),m,10)
        ball(p,.016,.906,(.086,.079,.094),m,10)
        if lux:
            ball(p,-.079,.867,(.013,.016,.023),m,6)
            for side in SIG:
                # brows, eyelids and curls
                ball(p+side*.028,-.077,.879,(.014,.008,.005),m,7)
                ball(p+side*.072,-.017,.873,(.014,.023,.028),m,6)
                beam((p+side*.042,-.063,.868),(p+side*.029,-.072,.851),.006,m,5)
                for u in range(4):
                    a=u*.421
                    ball(p+side*(.059*cos(a)+.008),-.039,.928+.033*sin(a),(.024,.032,.022),m,7)
            ball(p,-.081,.843,(.021,.007,.006),m,6)
            for side in SIG:
                for j in range(3):ball(p+side*.067,-.02,.919-j*.041,(.024,.035,.039),m,6)
                beam((p+.05*side,-.068,.893),(p+.009*side,-.078,.885),.008,m,5)
            if pose%3:ball(p,-.051,.805,(.053,.043,.067),m,8)
            else:
                col(p,0,.926,.083,.042,m,10,.096)
                for i,j in circle(6):col(p+.084*i,.084*j,.955,.02,.051,m,5,.004)
            for k in range(4):
                sweep([(-.084*d,-.058,.764-.026*k),(.038*d,-.124,.594-.036*k),(.095*d,-.058,.47-.05*k)],.013,m,5)
            for j in range(5):
                x0=(j-2)*.039
                sweep([(x0-p,-.083,.49),(x0*1.11-1.3*p,-.097,.27),(x0*1.32,-.096+.026*abs(j-2),.035)],.011,m,5)
        for side in SIG:
            k=side*d
            a0=(.113*side,0,.71);e=(.146*side,-.039,.51 if k>0 else .539)
            b0=(side*(.033 if k>0 else .119),-.142,.562 if k>0 else .67+pose%3*.038)
            beam(a0,e,.050,m,8,.061)
            ball(*a0,.051,m,7)
            beam(e,b0,.068,m,8,.041)
            ball(*b0,(.026,.023,.040),m,7)
        if pose%3==1:box(-.088*d,-.139,.584,.107,.048,.161,m,.01)
        if pose%3==2:
            col(-.122*d,-.149,.026,.011,.928,m,6)
            beam((-.122*d-.051,-.149,.903),(-.122*d+.051,-.149,.903),.011,m)
def baldachin(x,y,z,w,h,m='edge',lux=False):
    r=w*.5
    with local(x,y,z):
        lathe(0,0,[(0,.88*r),(.076*h,1.06*r),(.12*h,r),(.27*h,.81*r),(.31*h,.88*r),(.35*h,.71*r),(.75*h,.32*r)],m,8,pi/8)
        for j in range(8):
            f=j*pi/4
            if not lux and j in (1,2,3):continue
            with local(.85*r*cos(f),.85*r*sin(f),0,ang_for_out(f)):
                trim([(-r*.4,.071*h),(0,.347*h),(r*.4,.071*h)],-.025,w*.033,m,5)
                trim(arch(0,.046*h,.31*r,.114*h,5),-.032,w*.027,m,5)
                col(-.38*r,-.024,.084*h,.043*w,.33*h,m,6,.013)
                if lux:flower(-.38*r,-.024,.41*h,.103*h,m)
        pin(0,0,.364*h,.34*r,h*.636,m,4,1 if lux else 0)
def saint_shrine(x,y,z,h,m='trim',j=0,lux=1):
    lathe(x,y,[(z,.078*h),(z+.1*h,.186*h),(z+.137*h,.181*h),(z+.16*h,.212*h),(z+.204*h,.21*h)],m,8,pi/8)
    effigy(x,y,z+.211*h,h,m,j,lux)
    baldachin(x,y,z+1.268*h,.436*h,.675*h,'edge' if m!='in' else m,lux>1)
def archivolt(a,s,h,y,num,t,m,rich):
    pts=arch(0,s,a,h,num)
    for j in range(num*2):
        p,q=pts[j:j+2]
        u=mp(p,q,.5);ang=angle(p,q)
        length=dist(p,q)
        with local(u[0],y,u[1],ry=-ang):
            if rich and j%3!=2:
                with local(-length*.36 if j<num else length*.36,-t*.659,0,ry=(1 if j<num else -1)*pi/2):
                    h0=min(length*.763,t*4.324)
                    effigy(0,0,0,h0,m,j+1,int(j%4==0))
                    lathe(0,0,[(h0,h0*.144),(h0*1.031,h0*.162),(h0*1.175,h0*.102),(h0*1.223,h0*.074)],m,7)
                    for l in SIG:leaf(l*.09*h0,-.094*h0,h0,.227*h0,-pi/2,'trim')
            else:
                ball(0,-.09,0,(length*.28,t*.76,t*.85),m,6)
                for l in SIG:
                    beam((-.17*length,-.13,0),(.16*length,-.233,l*t*.86),t*.47,m,5,t*.10)
            box(.43*length,-.063,-t*.93,.06,t*1.71,t*1.91,m)
def narrative_sculpt(x,y,z,h,j,k,m):
    # figures in groups of three. The seated centre, draped kneelers and standing saints share one carving scale.
    s=1 if x<=0 else -1
    with local(x,y-.046,z,r=s*.112):
        if k==1 and j%5==2:
            with local(s=h):
                box(0,.073,0,.276,.254,.391,'edge',.015)
                lathe(0,-.022,[(0,.121),(.072,.139),(.31,.107),(.36,.131)],m,10)
                for l in SIG:
                    beam((.066*l,-.086,.371),(.064*l,-.167,.353),.068,m,7)
                    beam((.064*l,-.181,.361),(.066*l,-.186,.058),.054,m,7)
                    ball(.066*l,-.223,.042,(.045,.077,.039),m,6)
                with local(0,-.031,.294,s=(1.17,1.11,.843)):
                    effigy(0,0,0,.827,m,j,1)
                ring(0,.008,.901,.112,.017,m,12)
        elif k==2 and j%2:
            with local(0,-.047,.028*h,r=s*.14,ry=s*.144):
                effigy(0,0,0,h*.805,m,j+1,1)
        else:
            effigy(0,0,0,h*(.918+.058*cos(j*2.111)),m,j+2*k,1)
            if j%4==2:
                ring(0,-.023,h*.806,h*.106,h*.013,m,18,5)
        if j%3==0:
            with local(h*.108*s,.013,h*.41):
                col(0,0,0,.019*h,h*.606,m,6)
                trim([(0,.498*h),(.138*s*h,.589*h),(0,.632*h)],-.033,.023*h,m,5)
def portal(w,main=False,style=0):
    # Variable-wedge reveals, trumeau, split bronze leaves, tiered figured tympanum.
    fac=w/(14.8 if main else 8.52)
    with local(s=(fac,1,1)):
        full=(14.8 if main else 8.52)
        A=5.18 if main else 3.05
        rise=7.66 if main else 4.81
        spring=6.0 if main else 5.13
        wall=19.83
        deep=2.65 if main else 2.04
        D=.5*deep
        a=A*(.506 if main else .51)
        H=rise*(.654 if main else .631)
        top=spring+H
        m='edge' if style!=2 else 'ash'
        stone0='soot' if style!=1 else 'ash'
        holewall(full,0,wall,A*2,0,spring,rise,deep,stone0)
        # the masonry of the splays connects the outer reveal to the recessed stone relief
        N=6 if main else 4
        for j in range(N):
            t=j/N;v=(j+1)/N
            x=A-(A-a)*t; x1=A-(A-a)*v
            y=-D+deep*t; y1=-D+deep*v
            h=rise+(H-rise)*t;h1=rise+(H-rise)*v
            pts=apath(0,spring,x,h,0,20)
            pts1=apath(0,spring,x1,h1,0,20)
            for (i1,i2),(j1,j2) in zip(range2(pts),range2(pts1)):
                poly3([(i1[0],y,i1[1]),(i2[0],y,i2[1]),(j2[0],y1,j2[1]),(j1[0],y1,j1[1])],stone0)
            trim(pts,y-.058,(.22,.27),m)
            trim(pts,y-.18,.078,'trim',8)
            if j<N-1:
                archivolt((x+x1)*.5,spring,(h+h1)*.5,(y+y1)*.5-.053,(10 if main else 7)+(2-j//2),.178 if main else .142,m,True)
            for l in SIG:
                col(x*l,y-.1,.16,.158,spring-.09,m,10)
                lathe(x*l,y-.1,[(.02,.30),(.43,.28),(.50,.244),(.63,.193),(1.42,.193),(1.58,.252)],m,8,pi/8)
                if j<N-1:
                    hh=min((spring-1.16)/1.96,(x-x1)*4.46)
                    saint_shrine((x+x1)*.5*l,(y+y1)*.5-.241,1.116,hh,'trim',j+style*3+(l==1),2)
        # Lintel and frieze
        doorheight=spring-.59
        box(0,D+.05,0,2*a+.148,.432,doorheight+.02,'oak')
        for side in SIG:
            x=side*(a*.5+.054)
            box(x,D-.178,.036,a-.181,.11,doorheight-.17,'bronze',.032)
            for jt in range(2):
                for k in range(6):
                    xx=x+(.5-jt)*(a-.23)*.5;zz=.22+(doorheight-.32)*k/6
                    ww=(a-.37)*.499;hh=(doorheight-.34)/6-.069
                    box(xx,D-.24,zz,ww,.09,hh,'oak',.019)
                    box(xx,D-.30,zz+.04,ww-.094,.069,hh-.08,'bronze',.028)
                    for ll in SIG:
                        box(xx+ll*(ww/2-.079),D-.348,zz+.079,.022,.054,hh-.158,'bronze',.004)
                        box(xx,D-.349,zz+hh*.5+ll*(hh*.5-.08),ww-.126,.045,.024,'bronze',.003)
                        for tt in SIG:
                            ball(xx+ll*(ww/2-.085),D-.372,zz+hh*.5+tt*(hh*.5-.085),.032,'brass',6)
                    with local(xx,D-.365,zz+hh*.48,s=(.93,.37,1)):
                        if (k+jt+style)%2:
                            foils(0,0,0,min(hh,ww)*.336,.023,4,'bronze',pi/4,7)
                            ball(0,0,0,(min(hh,ww)*.16,.063,min(hh,ww)*.16),'bronze',9)
                            for i,j in circle(6):beam((.039*i,-.05,.039*j),(.142*i,-.082,.142*j),.037,'bronze',6,.009)
                        else:
                            effigy(0,0,-.286*hh,.63*hh,'bronze',jt+k*3,0)
                            trim(apath(0,.171*hh,.262*ww,.20*hh,-.291*hh,6),.0,.021,'bronze')
            ring(x*.49,D-.43,1.15,.096,.022,'brass',16)
        for x in (-a,0,a):
            box(x,D-.27,0,.247,.44,doorheight+.363,m,.023)
            col(x,D-.50,.07,.124,doorheight,m,8)
        box(0,D-.124,doorheight,a*2+.23,.83,.51,m,.028)
        poly_y(apath(0,spring,a+.044,H,doorheight+.16),D+.008,.496,'dark')
        for j in range(3):
            zz=spring-.041+j*H*.279
            h=H*(.238 if j<2 else .285)
            half=a*sqrt(max(0,1-((zz-spring+h*.8)/H)**1.43))*(1-.15*j)
            count=max(3,int(2*half/(h*.39))|1)
            box(0,D-.29,zz-.048,2*half+.13,.294,.12,m,.014)
            for k in range(count):
                xx=-half+(k+.5)*2*half/count
                narrative_sculpt(xx,D-.383,zz+.062,h,k,j,m)
                if k%3==0:
                    col(xx-.218*h,D-.393,zz+.097,.018*h,h*.618,'ash',6)
                    leaf(xx-.218*h,D-.417,zz+.427*h,.248*h,-pi/2,'edge')
            for l in SIG:
                for j0 in range(5):
                    u=j0/5
                    flower((half+.102*u)*l,D-.427,zz+.029+(h*.771)*u,.19*h,'ash')
            for t0 in range(max(1,round(half/.118))):
                xq=-half+(t0+.5)*2*half/max(1,round(half/.118))
                foils(xq,D-.458,zz+.023,.081,.019,4,'trim',pi/4,4)
        if main:
            saint_shrine(0,D-.734,1.05,2.157,'trim',1,2)
            lathe(0,D-.676,[(.03,.54),(.21,.50),(.285,.392),(1.09,.326)],m,8)
        for ll in SIG:
            for j in range(3):
                w1=A*1.51
                niche(ll*(1.04+j*.977),-D-.062,13.1,.89,5.84,m,.064,'soot',2) if main else None
        # outer order, traceried high hood and spandrel flanks
        mold(0,-D-.023,spring,A,rise,.42,.147 if main else .13,m,3,19)
        w0=A*2+.999
        gable(0,-D-.924,spring+rise*.546,w0,10.88 if main else 7.51,m,2,True)
        for l in SIG:
            a0=full*.5-A-.74
            for j in range(2 if main else 1):
                xx=(A+.57+a0*(j+.5)/(2 if main else 1))*l
                niche(xx,-D-.02,1.04,a0/(2.42 if main else 1.11),wall-1.58,m,.091,'soot',2)
                if main:pin(xx,-D-.211,8.3,.365,7.15,m,4,1)
            xx=(A+.57)*l
            col(xx,-D-.43,.13,.31,11.68 if main else 8.41,m,8)
            pin(xx,-D-.43,11.38 if main else 8.01,.467,7.8 if main else 6.8,m,4,2)
        trim(arch(0,spring,A,rise,20,.694),-D-1.06,.136,'trim',8)
        trim(arch(0,spring,A,rise,20,.921),-D-.96,.087,m,8)
        for l in SIG:
            for j in range(4):
                u=(j+1)*.185
                xx=A-(A-a)*u
                col(l*xx,-D+u*deep-.033,.12,.216,1.341,'edge',10)
            xx=(A+.62)*l
            niche(xx,-D-.798,.79,.76,7.43,m,.061,'soot',2)
            saint_shrine(xx,-D-.859,1.48,1.801,'trim',int(l*3+4),1)
        if not main:
            for i in range(4):
                niche((i-1.5)*1.56,-D-.031,12.78,1.29,6.17,m,.10,'soot',2)
        cornice(0,0,wall-.56,full+.08,deep+.59,.58,'edge',1)
def portal_lintel(w,y,b,h,m='trim',glass='clear'):
    for j in range(4):
        x=(j-1.5)*w/4
        niche(x,y,b,w/4-.084,h,m,w*.009,'dark',2)
# Westwerk. 方形塔基，二联大窗，八面钟廊与镂空石塔冠。
def bottom_bay(w,level,kind,hasglass=True):
    m='soot'
    if level==1:
        a=2.02;spring=13.37;rise=3.78;b=3.97;lo=0;hi=19.83
        cornice(0,0,0,w+.05,2.53,.62,'dark',1)
        cornice(0,0,3.18,w+.05,2.49,.48,'edge',1)
        for j in range(6):
            niche((j-2.5)*.87,-1.052,.85,.71,2.26,'edge',.052,'soot')
    else:
        a=2.02;b=25.67;spring=37.77;rise=4.18;lo=19.83;hi=45.09
        for i in range(4):
            xx=(i-1.5)*1.13
            niche(xx,-1.05,20.18,.93,4.63,'edge',.073,'soot',2)
        cornice(0,0,24.97,w+.08,2.44,.48,'edge',1)
    holewall(w,lo,hi,2*a,b,spring,rise,2.08,m)
    if hasglass:window(0,-.18,b,spring,a,rise,4,'edge',kind,.083,True,0,True,0,True)
    else:
        trim(apath(0,spring,a,rise,b),-.15,.16,'edge')
    mold(0,-1.02,spring,a,rise,b,.196,'ash',4,19)
    cornice(0,0,hi-.56,w+.09,2.59,.56,'edge',1)
    gable(0,-2.19,spring+rise*.473,6.56,6.92 if level==1 else 7.42,'edge',2,True,True)
    for l in SIG:
        xx=l*3.39
        col(xx,-1.268,b-.57,.212,hi-b+.41,'edge',8)
        pin(xx,-1.268,spring-1.31,.381,6.12,'edge',4,1)
        if level==2:pin(xx,-1.245,hi-.13,.371,6.06,'soot',4,1)
    if level==2:rail(w,-1.125,hi,1.49,'edge',2)
    for l in SIG:
        xx=l*(a+.35)
        col(xx,-1.632,b-.288,.169,spring-b+.381,'edge',8)
        col(xx+l*.22,-1.617,b-.301,.087,spring-b+.344,'trim',8)
        lathe(xx,-1.632,[(spring-.46,.17),(spring-.13,.266),(spring,.266),(spring+.091,.17)],'edge',8)
def tower_innerbay(w,level):
    if level==1:
        holewall(w,0,19.83,w-2.42,0,13.02,6.19,2.25,'in')
        for l in SIG:mold(0,l*1.10,13.02,(w-2.42)/2,6.19,.59,.186,'in',2)
    if level==2:
        box(0,0,19.83,w,1.74,25.26,'ash')
        for i in range(3):
            niche((i-1)*1.67,-.91,26.73,1.41,15.36,'in',.106,'soot',2)
            niche((i-1)*1.67,-.91,20.43,1.41,5.31,'in',.106,'soot',2)
        cornice(0,0,44.49,w,2.27,.60)
def pilaster(w,d,z,h,m='soot',level=1,rich=1):
    box(0,0,z,w,d,h,m,.057)
    cornice(0,0,z,w+.17,d+.14,.58,m,1)
    cornice(0,0,z+h-.58,w+.21,d+.22,.59,'edge',1)
    if level==1:
        cornice(0,0,z+.61,w+.06,d+.03,.253,'edge')
        cornice(0,0,z+3.21,w+.09,d+.16,.39,'edge')
    if level==2:cornice(0,0,z+5.13,w+.11,d+.12,.41,'edge')
    rots=[0,pi/2,-pi/2] if rich else [0]
    for a0 in rots:
        with local(r=a0):
            dd=d if a0==0 else w
            ww=w if a0==0 else d
            if a0:ww*=.667
            y=-dd/2
            for l in SIG:
                col(l*(ww/2-.117),y-.022,z+.357,.139,h-.65,'edge',8)
                col(l*(ww/2-.32),y-.024,z+.446,.071,h-.87,'ash',8)
            n=max(1,int(ww/1.12))
            bot=z+(.73 if level==3 else 3.67 if level==1 else .57)
            for j in range(n):
                xx=(j-(n-1)*.5)*(ww-.44)/n
                width=(ww-.49)/n-.211
                if width<.2:continue
                for b,t in [(bot,z+h*.526),(z+h*.534,z+h-.83)]:
                    niche(xx,y-.011,b,width,t-b,'edge',.068,m,2)
            box(0,y-.039,z+h*.53,ww+.02,.25,.168,'edge')
            if a0==0 or rich>=2:
                for l in SIG:
                    xx=l*(ww*.5-.22)
                    col(xx,y-.19,z+.59,.156,h-.999,'ash',9)
                    col(xx+l*.117,y-.259,z+.621,.073,h-1.042,'edge',7)
                    for n0 in (0.22,.51,.887):
                        col(xx,y-.19,z+n0*h,.202,.184,'trim',8)
                    if level>=2:
                        pin(xx,y-.26,z+.523*h,.265,.306*h,'edge',4,1)
                        pin(xx,y-.169,z+.24*h,.216,.227*h,'edge',4,1)
                xx=0
                R=min(.72,ww*.264)
                with local(0,y-.32,z+.018*h,pi/4):
                    box(0,0,.47,R*1.386,R*1.386,h*.434,'soot',.051)
                for l in SIG:col(l*R*.82,y-.35,z+.48,.126,h*.46,'edge',8)
                pin(0,y-.32,z+.40*h,R,h*.559,'edge',4,2 if rich else 1)
                if level==1 and rich>=1:
                    niche(0,y-R-.352,z+2.62,R*1.20,5.42,'edge',.081,'dark',2)
                    saint_shrine(0,y-R-.531,z+2.88,1.68,'trim',int((w+d)*7)%7,1)
                    baldachin(0,y-R-.469,z+6.31,1.09,2.77)
                if level==2 and rich:
                    pin(0,y-.085,z+.86*h,R*.84,h*.513,'edge',4,2)
def cross_pier(level,outward,late=0):
    b,t,w,d={1:(0,19.83,3.72,6.84),2:(19.83,45.09,3.14,6.66),3:(45.09,69.62,2.78,5.68)}[level]
    if not outward:d-=1.1
    # axis origin is the centre of the load-bearing inner core.
    y0=-1.41+(level-1)*.13
    if not outward:y0+=.39
    with local(y=y0):
        if late==1:
            # Plain core behind the patch. Sculptured tracery was destroyed in the blast.
            box(0,0,b,w,d,t-b,'soot',.055)
            cornice(0,0,0,w+.19,d+.24,.621,'ash',1)
            cornice(0,0,19.238,w+.22,d+.18,.592,'edge',1)
            for s in SIG:
                col(s*(w*.5-.118),-d*.5,0,.117,19.51,'edge',8)
                pin(s*(w*.5-.241),-d*.5-.117,13.21,.387,6.277,'edge',4,1)
                niche(s*.594,-d*.5-.068,13.837,1.041,5.072,'ash',.094,None,2)
            # The 1943 brick plug covered a damaged face. It disappears as a separate surface in 2005.
            box(-.318,-d/2-.485,.84,3.765,1.19,10.76,'brick',.037)
            for j in range(7):
                bx=.306-.061*j
                box(bx,-d/2-.39,11.599+j*.297,3.417-j*.232,1.17,.297,'brick',.009)
            for l in SIG:
                for j in range(6):
                    i=j%3
                    box(l*1.698-.303,-d/2-.51,1.279+1.784*j,.818+.227*i,1.108,.703,'brick',.013)

        else:pilaster(w,d,b,t-b,'soot',level,2 if outward else 1)
        if level==3:
            for l in SIG:pin(.87*l,-d/2+.42,65.88,.536,12.79,'edge',4,2)
            pin(0,-d/2+.38,69.25,1.261,17.14,'soot',4,2)
def corner_body(level):
    b,t,w={1:(-.10,19.83,5.23),2:(19.83,45.09,4.69),3:(45.09,69.62,4.04)}[level]
    box(0,0,b,w,w,t-b,'soot',.37)
    for i,j in circle(4,pi/4):
        x=i*w*.66;y=j*w*.66
        col(x,y,b,.561,t-b,'edge',8,.47,pi/8)
        for h in [b+.11,t-.685]:
            col(x,y,h,.611,.33,'ash',8,rot=pi/8)
        if level==3:pin(x,y,t-.87,.654,13.53,'edge',4,2)
    cornice(0,0,t-.58,w+.17,w+.17,.58,'edge',1)
def third_storey(w,kind='louver'):
    z=45.09;top=69.62
    a=2.503;s=61.27;b=48.38;h=5.21
    holewall(w,z,top,2*a,b,s,h,1.78,'soot')
    if kind=='louver':
        for j in range(45):
            with local(0,.206,b+j*.285,rx=.33):
                box(0,0,0,2*a,.57,.152,'dark')
    if kind=='open':
        box(0,.42,b,a*2,.22,s-b,'lead2')
        for j in range(30):box(0,.276,b+.426*j,2*a,.15,.055,'lead')
        poly_y(arch(0,s,a,h),.41,.304,'lead2')
    if kind=='blind':
        poly_y(apath(0,s,a,h,b),.14,.28,'soot')
    window(0,-.18,b,s,a,h,4,'edge',None,.105,True,0,False)
    mold(0,-.895,s,a,h,b,.179,'ash',4,17)
    for l in SIG:
        for j in range(3):
            xx=l*(4.72+j*1.216)
            niche(xx,-.927,z+1.92,1.01,20.78,'edge',.077,'soot',2)
            gable(xx,-1.175,64.31,1.28,2.76,'edge',0,False)
        pin(l*4.27,-1.427,46.07,.49,13.81,'edge',4,1)
        pin(l*6.34,-1.472,61.43,.587,13.71,'edge',4,2)
    gable(0,-2.057,63.376,7.62,10.14,'ash',2,True,True)
    box(0,-.91,47.91,w,.57,.46,'edge')
    rail(w,-.89,69.62,1.17,'edge',2)
    cornice(0,0,68.99,w+.09,2.32,.645,'edge',1)
    for i in range(16):
        x=(i-7.5)*w/16
        niche(x,-.927,45.37,.871,2.231,'edge',.075,'soot',1)
def west_middle():
    w=2*M;s=35.7;a=4.15;b=25.53;rise=7.31
    holewall(w,19.83,45.31,2*a,b,s,rise,2.47,'soot')
    portal_lintel(w*.668,-1.25,20.08,4.79,'edge')
    # central west window is an eight-light pointed arch (no large frontal rose).
    window(0,-.31,b,s,a,rise,8,'edge','rose',.111,True,0,True,1,True)
    mold(0,-1.27,s,a,rise,b,.182,'ash',5,20)
    for l in SIG:
        col(l*5.85,-1.39,20.06,.249,24.4,'edge',10)
        pin(l*5.85,-1.55,35.79,.802,13.68,'edge',4,2)
    for z in [24.98,44.94]:cornice(0,0,z,w,3.008,.534,'edge',1)
    rail(w,-1.286,45.46,1.54,'edge',2)
    gable(0,-2.74,s+rise*.487,11.58,10.82,'edge',2,True,True)
def west_pediment(w=14.8,trans=False):
    b=45.39
    apex=65.15 if trans else 61.18
    h=apex-b;m='edge'
    a=w/2
    poly_y([(-a,b-.31),(0,apex),(a,b-.31)],.052,1.47,'soot')
    for j in range(-5,6):
        xx=j*w/12.6
        hh=(a-abs(xx)-.68)*h/a-.94
        if hh>1:
            niche(xx,-.709,b+.95,w/15,hh,'ash',.087,'dark',2)
            col(xx+.52,-.812,b+.82,.112,hh-.27,'edge',8)
    gable(0,-1.073,b,w+.64,h+1,'ash',0,True)
    for l in SIG:
        beam((l*a,-.86,b+.05),(0,-.86,apex),.219,'edge',8)
        for i in range(1,6):
            f=i/6.0
            foils(l*a*(1-f),-.88,b+h*f-.861,.271,.063,3,'trim',pi/2,6,True)
    flower(0,-1.079,apex+1,3.80 if trans else 3.37,'edge',True)
    if trans:
        col(0,-1.079,apex+4.47,.051,.33,'gold',8)
def bell_deck():
    for z,r,h,m in [(69.58,9.20,.49,'soot'),(69.99,9.34,.28,'edge'),(70.25,9.04,.63,'soot')]:
        col(0,0,z,r,h,m,8,rot=pi/8)
def bell_face():
    w=2*7.89*tan(pi/8)
    m='soot';b=73.96;s=86.86;h=5.52;a=2.094
    holewall(w,70.12,96.78,a*2,b,s,h,1.37,m)
    window(0,-.09,b,s,a,h,4,'edge',None,.094,True,0,False)
    for i in range(1,7):
        box(0,-.206,b+i*1.846,a*2+.021,.125,.096,'iron')
    mold(0,-.751,s,a,h,b,.163,'ash',4,18)
    for l in SIG:
        xx=l*w*.496
        col(xx,-.116,69.97,.643,27.78,m,8,rot=pi/8)
        col(xx,-.632,71.58,.217,22.74,'edge',7)
        for z in [72.87,85.03,93.62]:
            col(xx,-.236,z,.713,.36,'edge',8,rot=pi/8)
        for j in range(2):niche(xx-l*.263*j,-.819,76.2,.391,8.45,'edge',.046,m,1)
        pin(xx,-.411,93.29,.708,12.78,'edge',4,2)
    gable(0,-1.68,89.57,w+1.14,10.04,'edge',2,True,True)
    cornice(0,0,73.29,w+1.12,1.981,.51,'edge',1)
    rail(w,-.85,70.77,1.47,'edge',2)
    rail(w,-.58,96.88,.968,'edge',1)
def belfry_forest():
    # stepped octagonal satellite crowns around the four square corners
    m='soot'
    lathe(0,0,[(69.11,2.61),(70.4,2.45),(71.2,2.04),(82.3,1.81),(83.1,1.95),(85.1,1.73),(89.4,1.489)],m,8,pi/8)
    for i in range(8):
        f=i*pi/4
        with local(*off((0,0),f,1.842),r=ang_for_out(f)):
            col(0,0,69.74,.327,12.76,'edge',8,.28)
            niche(0,-.199,71.16,.676,9.70,'ash',.067,m,2)
            pin(0,-.351,80.418,.509,10.88 if i%2 else 13.68,'edge',4,2)
            pin(-.71,-.273,76.43,.361,9.763,'soot',4,1)
            niche(0,.13,83.27,.782,5.67,'ash',.067,m,2)
    pin(0,0,88.31,1.602,16.36,'edge',8,2)
    for i,j in circle(4,pi/4):
        pin(i*1.62,j*1.62,86.42,.729,11.72,'soot',4,2)
# West spires: all eight faces are open.  Rib centre-lines and the inclined stone infill
# share a taper function. Five progressively smaller wheels carry a bifora and a long slit.
HELMB=97.25
HELMT=149.22
HR=7.43
def helmrad(z):return HR-(z-HELMB)*(HR-.773)/(HELMT-HELMB)
def helmrib():
    c=cos(pi/8)
    def point(z,x=0,y=0):return (x,-helmrad(z)/c-y,z)
    zs=[97.12,98.76,100.62,107.2,113.0,118.15,122.6,126.49,132.68,149.21]
    for i,(z,t) in enumerate(range2(zs)):
        r=.651-(z-97.12)*.0057
        r2=.651-(t-97.12)*.0057
        beam(point(z),point(t),r,'soot',8,r2)
        beam(point(z,0,.83*r),point(t,0,.83*r2),r*.415,'edge',8,r2*.418)
        for l in SIG:
            beam(point(z,l*.741*r,.33*r),point(t,l*.741*r2,.33*r2),r*.419,'ash',8,r2*.426)
            beam(point(z,l*.278*r,.95*r),point(t,l*.278*r2,.95*r2),r*.181,'edge',7,r2*.184)
        if i>0:
            col(0,-helmrad(z)/c,z-.079,r*1.164,.226,'edge',8,rot=pi/8)
    for i in range(26):
        z=99.55+i*1.874
        r=1-(z-98)*.0084
        y=-(helmrad(z)/c+.62*r)
        lathe(0,y,[(z,.409*r),(z+.267*r,.47*r),(z+.47*r,.375*r)],'edge',7)
        for j in range(3):
            f=(-.5+(j-1)*.162)*pi
            leaf((j-1)*.171*r,y-.12*r,z+.166*r,(1.61 if j==1 else 1.15)*r,f,'edge' if j!=1 else 'ash',True)
def helmface():
    zs=[97.53,100.41,106.93,112.67,117.87,122.44,126.49,132.68]
    def xz(z):return helmrad(z)*tan(pi/8)
    for i,z in enumerate(zs):
        w=xz(z)*2
        t=.284-i*.0125
        box(0,-helmrad(z),z-t*.61,w,.818,t*1.41,'soot',.032)
        box(0,-helmrad(z)-.177,z+t*.37,w,.947,t*.461,'edge',.024)
        box(0,-helmrad(z)-.281,z-t*.857,w,.671,t*.408,'ash',.018)
        if i+1<len(zs):
            z1=zs[i+1]
            c=(z1+z)*.5
            r=min(xz(c)-.529+.023*i,(z1-z)*.5-.304)
            with local(0,-helmrad(c),c,rx=-.127):
                if i in range(1,6):
                    k=[0,4,6,4,5,4][i]
                    T=.174-.0061*i
                    sc=(z1-z-.52)/(2*r+.29)
                    with local(s=(1.0,1.0,sc)):
                        ring(0,0,0,r,(T*1.81,T*4.0),'soot',36)
                        ring(0,-.271,0,r+.073,T*.69,'ash',36)
                        ring(0,-.28,0,r-.109,T*.48,'edge',36)
                        foils(0,-.051,0,r-.198,T*.922,k,'edge',pi/4 if k==4 else pi/2,10)
                        for j in range(k):
                            f=(pi/4 if k==4 else pi/2)+j*tau/k+pi/k
                            X0=(r-.16)*cos(f);Z0=(r-.16)*sin(f)
                            beam((X0,.0,Z0),(.39*X0,-.06,.39*Z0),T*.99,'edge',6,T*.61)
                            for s0 in SIG:
                                leaf(.522*X0,-.071,.522*Z0,T*2.41,f+s0*.571,'edge')
                        for j in range(k):
                            f=(pi/4 if k==4 else pi/2)+j*tau/k
                            x0=r*.611*cos(f);z0=r*.611*sin(f)
                            foils(x0,-.119,z0,r*(.231 if k==4 else .179),T*.363,3,'edge',f,6)
                            leaf(x0,-.14,z0,T*2.541,-pi/2,'ash',True)
                        ring(0,-.13,0,r*.259,T*.568,'ash',20)
                        if i in (1,3,5):
                            for f in [0,pi/2]:
                                beam((-cos(f)*r,0,-sin(f)*r),(cos(f)*r,0,sin(f)*r),T*.674,'edge')
                    for s0 in SIG:
                        for s1 in SIG:
                            beam((s0*r*.698,0,s1*r*.653),(s0*(xz(c+s1*1.32)-.25),0,s1*((z1-z)*.5-.15)),.121,'edge')
                elif i==0:rail(w-.26,0,-(z1-z)/2+.23,z1-z-.47,'edge',2)
                else:
                    col(0,0,-(z1-z)*.5,.143,z1-z,'edge',8)
                    for l in SIG:
                        x=l*(xz(c)-.341)*.5
                        trim(arch(x,(z1-z)*.5-1.15,abs(x),.87,7),0,.11,'edge')
                    foils(0,0,-(z1-z)*.5+1,.697,.113,4,'edge',pi/4,7)
    for l in SIG:
        for z,t in range2([97.36,113.07,126.1,132.68,147.52]):
            beam((l*(xz(z)-.57),-helmrad(z)+.075,z),(l*(xz(t)-.39),-helmrad(t)+.075,t),.289,'soot',8,.204)
            beam((l*(xz(z)-.45),-helmrad(z),z),(l*(xz(t)-.33),-helmrad(t),t),.218,'edge',7,.163)
            beam((l*(xz(z)-.39),-helmrad(z)-.19,z),(l*(xz(t)-.31),-helmrad(t)-.19,t),.103,'ash',7,.081)
    with local(0,-helmrad(133.45),133.45,rx=-.127):
        foils(0,0,0,.608,.107,3,'ash',-pi/2,7,True)
        trim([(-.833,-.64),(0,11.04),(.833,-.64)],0,.126,'edge')
def capstone():
    # Kreuzblume. Topmost point = 8.00 m above base.
    lathe(0,0,[(0,.912),(.84,1.101),(1.04,1.044),(1.26,1.217),(1.51,1.231),(1.73,.836),(2.75,.773),(3.14,1.076),(3.39,.799),(4.69,.632),(5.24,.879),(6.24,.528),(6.75,.418),(7.01,.501),(7.21,.316),(7.799,.237),(8,.018)],'edge',8,pi/8)
    for z,r in [(1.312,1.21),(1.624,1.051),(3.11,1.046),(6.84,.387)]:
        orbit(0,0,z,r,.124,'trim',8)
    for i in range(8):
        f=tau*i/8
        with local(r=f):
            w=.98 if i%2==0 else .526
            for j,(b,d,h) in enumerate([(1.86,2.31,1.86),(4.61,1.44,1.66),(6.51,.611,1.066)]):
                d*=w
                beam((0,0,b),(d*.784,0,b+.469*h),.371*w,'ash',7,.446*w)
                beam((d*.784,0,b+.469*h),(d,0,b+.729*h),.446*w,'ash',7,.196*w)
                for l in SIG:
                    leaf(d*.63,l*.237*w,b+h*.413,h*.58,l*.941,'edge',True)
                    leaf(d*.917,l*.081*w,b+h*.597,h*.487,l*1.786,'trim',True)
            col(.714,0,0,.184,2.019,'ash',7,.128)
            niche(0,-.92,.06,.419,1.11,'ash',.061,'soot',1)
def deck_floor(z):
    box(0,0,z-.529,16.36,16.36,.529,'dark')
def belltower(old=False):
    m='oak' if old else 'iron'
    # Timber frame in first storey, iron replacement at the level of the modern ringing floor.
    for j in range(27):
        box(0,(j-13)*.475,52.916,13.94,.467,.104,'wood' if j%4 else 'oak')
    for x in [-6.12,-2.013,2.013,6.12]:
        for y in ([-4.54,0,4.54] if not old else [-4.54,.55]):
            box(x,y,52.853,.361,.371,6.245,m,.037)
            for z in (53.139,55.966,58.57):
                box(x,y,z,.533,.537,.258,'wood' if old else 'lead2',.016)
                for j in SIG:
                    beam((x-.259,y+j*.127,z+.103),(x+.259,y+j*.127,z+.103),.052,m)
        for z in (52.69,56.812,58.759):box(x,0,z,.388,11.651,.337 if z>56 else .381,m,.035)
        for l in (SIG if not old else [-1]):
            beam((x,l*4.54,53.352),(x,0,56.905),(.24,.267),m)
            beam((x,0,53.352),(x,l*4.54,56.905),(.229,.248),m)
            for a in SIG:beam((x,l*(2.26+a*.976),56.869),(x,l*(2.26+a*2.19),55.73),(.221,.199),m)
    for y in (-4.54,0,4.54):
        for z in [52.676,58.759]:box(0,y,z,14.104,.353,.402,m,.029)
    if not old:
        for x in (-3.22,-1.03,1.233,3.363):
            box(x,2.209,53.028,.224,5.173,.276,'iron')
        for j in (-1,1):
            box(j*6.056,0,45.068,.52,.535,7.893,'iron')
            for y in (-4.45,4.45):box(j*2.07,y,45,.455,.452,7.834,'iron')
        for i in range(28):box(-6.622,5.714-i*.386,53.027,.096,.135,1.317,'iron')
        box(-6.622,0,54.224,.111,10.883,.123,'brass')
        for j in range(12):box(-5.374+j*.91,6.181,53.043,.126,.116,1.387,'iron')
        box(0,6.181,54.293,11.773,.135,.121,'iron')
def bell(r,large=0,rail=0):
    # hollow bell, crown, yoke, clapper and raised hoops. The profile is scaled to each lip diameter.
    N=64 if large else 40
    with local(s=r):
        prof=[(.0,1),(.032,.999),(.063,.961),(.089,.92),(.133,.848),(.171,.808),(.311,.725),(.565,.627),(.812,.573),(1.039,.54),(1.096,.54),(1.123,.566),(1.175,.564),(1.238,.528),(1.277,.49),(1.336,.383),(1.36,.209),(1.374,.002),
            (1.24,.002),(1.192,.411),(1.03,.474),(.863,.49),(.566,.544),(.323,.625),(.23,.653),(.123,.727),(.059,.805),(.005,.848),(.0,.919)]
        stack([[(x*rr,y*rr,z) for x,y in circle(N)] for z,rr in prof],'bell',True,False,True)
        for h,rr,rr1 in ((.029,.996,.008),(.073,.954,.014),(.145,.84,.009),(.173,.808,.009),(.247,.766,.015),(.268,.753,.008),(.906,.564,.009),(.929,.562,.012),(1.035,.547,.01),(1.088,.553,.011),(1.178,.561,.013)):
            orbit(0,0,h,rr,rr1,'burnished',N)
        for j in range(6):
            with local(r=tau*j/6):
                sweep([(0,0,1.34),(0,-.015,1.494),(0,-.122,1.625),(0,-.218,1.645),(0,-.299,1.567),(0,-.322,1.321)],.049,'bell',8)
                if large:
                    with local(0,-.61,.426,rx=-.202):
                        ring(0,-.044,.194,.159,.007,'burnished',24,5,1.29)
                        effigy(0,-.05,.045,.309,'burnished',j+1,0)
        for n in range(32):
            with local(r=tau*n/32):
                trim(arch(0,.981,.051,.057,5),-.55,.009,'burnished',5)
                for l in SIG:ball(l*.018,-.565,.97,(.012,.013,.022),'burnished',5)
        if large:
            for n in range(32):
                with local(r=tau*n/32):
                    trim([(0,.322),(.06,.376),(0,.427),(-.06,.376)],-.7,.009,'burnished',5,True)
                    ball(0,-.695,.382,.029,'burnished',6)
        col(0,0,-.106,.052,1.405,'iron',12)
        lathe(0,0,[(-.313,.041),(-.221,.062),(-.176,.059),(-.101,.147),(.004,.158),(.093,.127),(.182,.059)],'iron',16,sm=True)
        box(0,0,1.587,2.04,.261,.283,'oak',.047)
        for l in SIG:
            for a in (.201,.361,.753,.917):box(l*a,0,1.571,.062,.292,.319,'iron',.014)
            beam((l*.89,0,1.713),(l*1.196,0,1.713),.071,'iron',10)
        if rail:
            for j in SIG:
                box(j*.851,0,1.635,.169,.369,.268,'iron',.036)
    if rail:
        box(0,0,r*1.711-.097,rail,.231,.208,'wood' if rail<3 else 'iron',.033)
        for s in SIG:
            x=s*(rail/2-.193)
            box(x,0,r*1.717-.162,.281,.385,.31,'lead2',.034)
            beam((x,0,r*1.707-.032),(x,0,r*1.707+.207),.041,'iron')
def ringers():
    c=(TX,-TY)
    k='02/旧钟架'
    part(k,'中世纪 · 木钟架',belltower,(True,),c,0,(1449,1875),2,.877,z=-28.638)
    for j,(r,x) in enumerate([(1.196,-4.021),(.9725,4.031)]):
        part(k,('Pretiosa · 1448','Speciosa · 1449')[j],bell,(r,1,4.039),add(c,(x,-2.28)),0,(1449,1875),2,.901,z=28.472-1.71*r)
    part(k,'Ursulaglocke · 1862',bell,(.8,0,4.039),add(c,(0,-2.28)),0,(1862,1875),2,.638,z=28.472-1.71*.8)
    part('14/钟架','南塔 · 53 米层铁架',belltower,(),c,0,1875,14,.268)
    for name,r,x,dt in [('Pretiosa',1.196,-4.021,1875),('Speciosa',.9725,4.031,1875),('Petersglocke · 1923 铸',1.61,0,1924),('Kaiserglocke · 1874 铸',1.71,0,(1875,1918))]:
        part('14/钟架' if dt!=(1875,1918) else '02/旧钟架',name,bell,(r,1,4.039),add(c,(x,-2.28)),0,dt,14,.335,z=57.103-1.71*r)
    for i,(name,r,dt) in enumerate([('Dreikönigenglocke',.87,1880),('Ursulaglocke',.8,1875),('Josephglocke',.734,1998),('Kapitelsglocke',.6435,1911),('Aveglocke',.54,1911)]):
        y=2.31
        x=(i-2)*2.234
        part('14/钟架',name,bell,(r,0,2.375),add(c,(x,y)),0,dt,14,.366,z=57.103-1.71*r)
    for j,(nm,r) in enumerate([('Angelusglocke',.5235),('Mettglocke',.394),('Wandlungsglocke',.403),('Klaraglocke',.243)]):
        part('11/交叉塔钟组',nm,bell,(r,0,1.362),(X+(j-1.5)*1.312,0),0,1862 if j<3 else 2023,11,.382,z=64.556-1.71*r)
def stump(full):
    if full:
        box(0,0,44.97,17.04,17.49,.73,'dark')
        for j in range(4):
            with local(r=j*pi/2):
                for l in SIG:
                    box(l*6.08,-7.8,45.39,4.99,2.25,10.75,'soot',.082)
                    box(l*8.46,-9.18,45.23,3.91,5.282,10.91,'soot',.118)
                box(0,-7.98,45.28,7.46,1.71,2.68,'ash')
                for i in range(7):
                    box((i-3)*1.117,-8.0,47.93,.312,1.56,5.25,'edge')
                cornice(0,-7.86,52.81,15.46,2.44,.574,'edge')
                box(0,-7.72,53.55,14.48,1.83,2.32,'soot')
        box(0,0,55.81,16.82,16.78,.318,'wood')
    else:
        for i in range(3):
            with local(r=-pi/2+i*pi/2):
                box(0,-8.5,0,17.36,2.35,5.11,'soot')
                for l in SIG:box(l*8.28,-9.42,0,4.27,5.883,5.23,'ash',.14)
        with local(r=pi/2):
            for j in SIG:
                with local(j*4.25,-8.52,0):tower_innerbay(8.5,1)
            box(0,-8.56,19.65,16.9,2.07,1.451,'ash')
def west():
    log('Westwerk')
    part('12/主门','中央门廊 · 多层拱券',portal,(14.8,True,0),(6.35,0),-pi/2,1868,12,.36)
    part('12/主门','西大窗 · 八联尖拱',west_middle,(),(6.35,0),-pi/2,1868,12,.62)
    part('12/主门','西山墙',west_pediment,(),(6.35,0),-pi/2,1876,12,.86)
    for l in SIG:
        nm=unitsig(l)+'塔'
        c=(TX,l*TY)
        left=l>0
        date=1868 if left else 1380
        date2=1868 if left else 1449
        part('02/中世纪塔体',nm+' · 未完成断面',stump,(not left,),c,0,(1525 if left else 1449,1868),2)
        # medieval St Peter's portal in the southern inner bay; Magi portal to its north
        part('12/'+nm,'三王门' if left else '彼得门 · 南塔下',portal,(8.52,False,1 if left else 2),(6.35,l*11.66),-pi/2,date,12,.09 if not left else .55)
        for idx,(f,d,w) in enumerate([(pi,8.73,17.04),(l*pi/2,8.52,17.46),(0,8.73,17.04),(-l*pi/2,8.52,17.46)]):
            ag=ang_for_out(f)
            pc=off(c,f,d)
            for k in SIG:
                pt=off(pc,ag,k*w/4)
                inner=idx in (2,3)
                for lev,dt in [(1,date),(2,date2)]:
                    if lev==1 and idx==0 and k==l:continue
                    name=nm+(' · 塔厅' if lev==1 else ' · 双联窗')+str(idx)+str(k)
                    if inner:
                        part('13/'+nm,name,tower_innerbay,(w/2,lev),pt,ag,dt,13,.22*lev)
                    else:
                        part('13/'+nm,name,bottom_bay,(w/2,lev,'clear',True),pt,ag,((dt,1945),(1956,INF)),13,.23*lev+(idx+.1*k)*.093)
                        part('02/失窗',name+' · 战损',bottom_bay,(w/2,lev,'clear',False),pt,ag,(1945,1956),2,.3)
            if idx!=3:
                for lev,dt in ((1,date),(2,date2)):
                    p=off(pc,f,1.23 if lev==1 else .94)
                    part('13/'+nm,nm+' · 正中壁柱',pilaster,(2.10 if lev==1 else 1.82,4.12 if lev==1 else 3.83,0 if lev==1 else 19.83,19.83 if lev==1 else 25.26,'soot',lev,1),p,ag,dt,13,.471*lev)
            # The paired exterior corner responds, set formally at ninety degrees.
            for k in SIG:
                if idx==3:continue
                pt=off(off(pc,ag,k*w/2),f,-.205253 if idx==0 else -.225252 if idx==1 else 0)
                for lev,dt in ((1,date),(2,date2),(3,1876)):
                    pr=idx==0 and left and k==-1 and lev==1
                    age=((dt,1943),(2005,INF)) if pr else dt
                    part(('13/' if lev<3 else '14/')+nm,nm+' · 折角扶壁',cross_pier,(lev,idx in (0,1)),pt,ag,age,12+lev//2 if lev==1 else 13 if lev==2 else 14,.29*lev)
                    if pr:part('02/北塔补砖','1943 · Domplombe',cross_pier,(1,True,1),pt,ag,(1943,2005),2,.25)
            part('14/'+nm,nm+' · 第三层',third_storey,(w,'louver' if not left else 'open'),pc,ag,1876,14,.135+.04*idx)
            part('14/'+nm,nm+' · 角隅塔簇',belfry_forest,(),off(off(c,idx*pi/2,7.94),idx*pi/2+pi/2,7.94),ag,1876,14,.62)
        for k in SIG:
            for j in SIG:
                pc=(c[0]+k*8.73,c[1]+j*8.52)
                for lev,dt in ((1,date),(2,date2),(3,1876)):
                    part(('13/' if lev<3 else '14/')+nm,nm+' · 巨柱墩',corner_body,(lev,),pc,0,dt,13 if lev<3 else 14,.1*lev)
        for z,dt in [(20.05,date),(45.11,date2)]:
            part('13/'+nm,nm+' · 层板',deck_floor,(z,),c,0,dt,13,.2)
        part('14/'+nm,nm+' · 八角回廊平台',bell_deck,(),c,0,1876,14,.58)
        for j in range(8):
            ag=j*pi/4
            part('14/'+nm,nm+' · 钟廊透窗 %d'%(j+1),bell_face,(),off(c,ag-pi/2,7.89),ag,1876,14,.52+.039*j)
            part('15/'+nm,nm+' · 塔盔主肋 %d'%(j+1),helmrib,(),c,ag+pi/8,1880,15,.11+.018*j)
            part('15/'+nm,nm+' · 透雕花轮 %d'%(j+1),helmface,(),c,ag,1880,15,.45+.043*j)
        part('15/'+nm,nm+' · 十字花',capstone,(),c,0,1880,15,.965 if left else .92,z=149.18 if left else 149.22)
    ringers()
    log('Westwerk OK',len(PARTS))
# 高唱诗班与回廊。以总图的坐标设定，而非用一条半圆把所有弧段均分。
# central-aisle apse and inner ambulatory.  The first bay on each side is elongated.
# Ordered counterclockwise, south to north, so that -Y of a section faces outward.
C=(CX,0)
FANS=[rad(j) for j in (-75,-45,-15,15,45,75)]
APSE=[(XC[-1],-M)]+[off(C,a,7.39) for a in FANS]+[(XC[-1],M)]
AMB=[(XC[-1],-B)]+[off(C,a,15.64) for a in FANS]+[(XC[-1],B)]
CAPANGLES=[rad(j) for j in range(-90,91,30)]
# seven chapel bays at 30 degrees, outer end faces clipped to the reference centreline
def capplan(i):
    th=CAPANGLES[i]
    a=AMB[i];d=AMB[i+1]
    l=off(C,th-pi/12,20.06);r=off(C,th+pi/12,20.06)
    if i==0:l=(116.36,-19.69)
    if i==6:r=(116.36,19.69)
    p=off(off(C,th,22.78),th-pi/2,1.93);q=off(off(C,th,22.78),th+pi/2,1.93)
    if i==0:
        p=(116.36,-W);l=(116.36,-20.26)
    if i==6:
        q=(116.36,W);r=(116.36,20.26)
    return [a,l,p,q,r,d]
def baseplate(points,m='floor',h=.38):
    poly_z(list(points),-h,h,m)
def paving(w,d,m='floor'):
    box(0,0,-.3,w,d,.30,m)
def pier(R,kind):
    # Compound pier. Four main shafts and intermediate responds around a chamfered core.
    m='in'
    with local(s=(R,R,1)):
        lathe(0,0,[(-.09,1.49),(.23,1.49),(.29,1.41),(.54,1.38),(.72,1.304),(1.34,1.304),(1.436,1.136),(1.56,.946),(12.19,.946),(12.85,1.061),(13.082,1.14)],m,12,pi/12)
        N=16 if kind in ('high','cross') else 12
        for i in range(N):
            f=i*tau/N
            q=i%(N//4)
            r=.319 if q==0 else .195 if q==2 else .127
            layer=.979 if q==0 else .941
            u,v=off((0,0),f,layer)
            lathe(u,v,[(.18,r*1.61),(.318,r*1.61),(.436,r*1.41),(1.28,r*1.41),(1.42,r*1.30),(1.52,r),(1.61,r*1.26),(1.709,r),(12.30,r),(12.39,r*1.18),(12.48,r*1.13),(12.82,r*1.57),(12.891,r*1.38),(13.08,r*1.439)],m,10 if q==0 else 8,sm=True)
            if q==0:
                for a in (-.76,.0,.76):
                    rr=off((u,v),f+a,r)
                    leaf(*rr,12.462,.469,f+a,'in')
            if i%2==0:
                orbit(u,v,1.491,r*1.212,.028,'trim',10,5)
                orbit(u,v,12.89,r*1.525,.042,'in',10,5)
        if kind=='cross':
            col(0,0,12.98,.971,7.48,'in',16)
def respond(r,low):
    # local +Y = inward. continuous vault shafts on the inside
    m='in'
    if low:
        box(0,0,12.875,r*1.73,r*1.711,6.96,m)
    for i in range(-2,3):
        x=i*.263*r
        y=(1.014-.152*abs(i))*r
        a=(.242 if not i else .153 if abs(i)==1 else .149)*r
        if low:
            col(x,y,12.72,a,7.62,m,10,sm=True)
        else:
            lathe(x,y,[(19.76,a),(31.03,a),(31.22,1.25*a),(31.34,1.2*a),(31.73,a*1.69),(31.85,1.8*a),(32.02,a)],m,10,sm=True)
            leaf(x,y+a,31.34,.38,pi/2,'in')
            if abs(i)==2:col(x,y,31.94,a*.91,5.29,m,9)
    if not low:
        box(0,-.147,19.81,.928*r,1.502*r,25.617,'ash')
        for l in SIG:
            col(l*.413*r,-.638,20.22,.171*r,25.71,'edge',8)
def arcade(w,thick=1.01):
    m='in';SP=12.85
    a=w/2-.45
    rise=6.158
    spandrel(0,0,SP,a,rise,20.14,thick,m,18)
    for l in SIG:
        box(l*(w/2-.227),0,SP,.468,thick,20.14-SP,m)
        with local(r=0 if l==1 else pi):
            mold(0,-thick*.49,SP,a,rise,SP,.125,'in',3,16)
            for i in range(6):
                t=(i+1)/7
                xx=-a*(1-t)
                zz=archpt(SP,a,rise,xx)+.59
                for f in SIG:leaf(xx*f,-.701,zz,.236,-pi/2,'trim')
    trim(arch(0,SP,a-.046,rise-.084,17),0,(.164,.461),'trim')
    cornice(0,0,19.67,w+.052,thick+.51,.399,'in',1)
def triforium(w,kind):
    a=w/2-.433
    m='in'
    b=20.144;h=5.81
    glass='clear'
    for l in SIG:
        box(l*(a+.222),0,b-.08,.48,1.427,h+.13,m)
    box(0,0,b-.126,w,1.48,.436,m)
    box(0,0,25.451,w,1.408,.547,m)
    num=4 if w>5.62 else 2
    for j in range(num):
        xx=(j-(num-1)/2)*(2*a)/num
        r=a/num
        sp=24.07
        holex=2*r-.061
        with local(x=xx):
            box(0,-.423,20.38,holex+.098,.254,5.188,'dark') if kind=='blind' else pane(0,-.555,20.361,24.692,r+.036,1.152,glass,1)
            spandrel(0,-.563,24.62,r,1.086,25.79,.29,'edge',8)
            for l in SIG:
                y=.678 if l==1 else -.742
                t=.091 if l==1 else .068
                trim(apath(0,sp,r,1.598,b,9),y,t,m if l>0 else 'edge',7)
                if l>0:trim(apath(0,sp,r,1.598,b,9,.079),y+.052,.048,m,6)
                tracery(0,y,20.38,sp,r,1.598,2,m if l>0 else 'edge',.057,False)
                col(-r,y,b,.1,4.02,m,8)
                lathe(-r,y,[(23.69,.11),(23.954,.161),(24.011,.201),(24.118,.142)],'in',8)
            for j1 in range(4):box(0,-.599,21.01+j1*.826,2*r,.08,.052,'iron')
    cornice(0,0,25.71,w+.04,1.623,.37,'in',1)
    rail(w,-.88,25.829,.959,'edge')
def clere(w,kind,glazed=True):
    a=w/2-.577
    m='ash'
    num=4 if w>4.34 else 2
    b=26.409;h=5.299 if w>4.34 else 3.871
    s=43.04-h
    holewall(w,25.948,45.34,a*2,b,s,h,1.01,m)
    window(0,0,b,s,a,h,num,'in',('high' if kind=='kings' else kind) if glazed else None,.103 if num==4 else .089,True,0,True,0,True)
    mold(0,-.538,s,a,h,b,.118,'edge',3,17)
    with local(r=pi):mold(0,-.504,s,a,h,b,.127,'in',2,17)
    for l in SIG:
        col((a+.354)*l,-.665,26.23,.141,18.61,'edge',9)
    cornice(0,0,45.008,w+.091,1.679,.493,m,1)
    rail(w,-.683,45.50,1.562,'edge',2)
    gable(0,-1.164,40.451,w-.174,7.388 if w>4.34 else 6.931,'edge',1,True,True)
def upper_finial(r):
    box(0,-.663,26,1.136*r,1.534,19.63,'ash',.092)
    for l in SIG:col(l*.422*r,-1.402,26.47,.143,18.721,'edge',7)
    cornice(0,-.67,44.76,1.364,1.774,.841,'edge',1)
    for l in SIG:pin(l*.388,-.606,44.62,.428,6.031,'edge',4,1)
    pin(0,-1.03,45.45,.815,9.037,'edge',4,2)
def lower_window(w,kind,variant=0,glazed=True):
    m='ash'
    a=w/2-(.531 if w>5 else .431)
    b=4.212 if variant==0 else 2.677
    s=13.644 if w>5 else 15.31
    rise=18.814-s
    n=4 if w>5 else 2
    holewall(w,0,20.597,2*a,b,s,rise,.86,m)
    window(0,0,b,s,a,rise,n,'edge',kind if glazed else None,.106 if n==4 else .081,True,0,True,0,True)
    mold(0,-.438,s,a,rise,b,.113,'ash',3,14)
    with local(r=pi):mold(0,-.438,s,a,rise,b,.09,'in',2,14)
    cornice(0,0,.12,w+.032,1.31,.52,'dark',1)
    cornice(0,0,b-.613,w+.12,1.214,.461,'edge',1)
    cornice(0,0,19.85,w+.091,1.297,.756,'edge',1)
    rail(w,-.47,20.571,1.189,'edge',1)
    for i in range(n+1):
        t=w/(n+1)
        u=(i-n*.5)*t
        niche(-u,-.466,1.019,t*.786,b-1.873,'edge',.058,m,1)
        with local(r=pi):
            niche(u,-.464,.588,t*.82,b-.941,'in',.067,'trim',2)
    for l in SIG:
        col(l*(w*.5-.17),.433,.571,.193,18.928,'in',8)
        col(l*(w*.5-.17),-.464,.572,.177,19.21,'edge',8)
def vault(points,high=False,center=None,mat='plaster'):
    # True curved webs over any convex bay. A given diagonal is shared by its adjacent cells.
    # Profiles from the edge arches to the crown are interpolated in height; the raised transverse
    # partitions and the diagonal ribs have their own swept incised profiles.
    pts=list(points)
    c=center if center is not None else tuple(sum(q[k] for q in pts)/len(pts) for k in (0,1))
    H=43.35 if high else 19.80
    spr=31.764 if high else 12.866
    r=.177 if high else .139
    N=16 if high else 12
    def curve(u,a):
        return sqrt(max(0,u*(1+a-a*u)))
    def dia(p,u):
        return v2(mp(p,c,u),spr+(H-spr)*curve(u,.872))
    for a,b in cyc(pts):
        mid=mp(a,b,.5)
        span=dist(a,b)
        eH=H-(.155 if span<11 else .16)
        e0=36.72 if high and span<11 else spr
        # Shape of the narrow longitudinal arch differs from the transverse pointed arch.
        factor=min(.988,(.5*span/(eH-e0))**2)
        edge=[]
        for p,sign in [(a,1),(b,-1)]:
            prev=[]
            seg=[]
            for i in range(N+1):
                u=1-cos(i*pi/2/N)
                p0=mp(p,mid,u)
                p1=mp(p,c,u)
                z0=e0+(eH-e0)*curve(u,factor)
                z1=dia(p,u)[2]
                seg.append(v2(p0,z0-.037))
                row=[]
                for j in range(7):
                    v=j/6
                    xy=mp(p0,p1,v)
                    z=z0+(z1-z0)*v+.168*sin(v*pi)*sin(u*pi)
                    row.append(v2(xy,z))
                if i:
                    for j in range(6):
                        f=[prev[j],prev[j+1],row[j+1],row[j]]
                        if i==1 and abs(e0-spr)<.001:f=f[1:]
                        poly3(f[::sign],mat)
                prev=row
            edge=seg if sign==1 else edge+seg[-2::-1]
        t=angle(a,b)
        up=(sin(t),-cos(t),0)
        sweep(edge,(r*1.72,r*3.041),'in',up=up)
        sweep([(x,y,z-r*.931) for x,y,z in edge],r*.68,'trim',7,False,True,up)
    for p in pts:
        t=angle(p,c);up=(sin(t),-cos(t),0)
        d=[dia(p,1-cos(i*pi/2/N)) for i in range(N+1)]
        d=[(x,y,z-.041) for x,y,z in d]
        sweep(d,(r*1.55,r*2.20),'in',up=up)
        sweep([(x,y,z-r*.84) for x,y,z in d],r*.68,'trim',8,False,True,up)
        for l in SIG:
            sweep([(x+l*r*up[0],y+l*r*up[1],z-r*.47) for x,y,z in d],r*.33,'in',6,up=up)
    k=1 if high else .695
    x0,y0=c
    lathe(x0,y0,[(H-.627*k,.161*k),(H-.524*k,.425*k),(H-.411*k,.498*k),(H-.371*k,.568*k),(H-.186*k,.569*k),(H,.431*k)],'trim',16)
    for x,y in circle(10):
        ball(x0+.311*k*x,y0+.311*k*y,H-.531*k,.117*k,'brass',6)
    ball(x0,y0,H-.571*k,(.205*k,.205*k,.167*k),'gold',8)
def rectbay(w,d,high):
    vault([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],high)
def square(k,name,a,b,c,d,life,high=False,seq=.5):
    part(k,name,rectbay,(rd(b-a),rd(d-c),high),((a+b)/2,(c+d)/2),0,life,7,seq)
# 低区与高区的分期。战损区的网格按段隐去，保持能看见上方的铁屋架。
YEND=38.11
YG=[M,B,W,30.477,YEND]
def chevet_joint():
    col(0,0,0,.748,20.41,'ash',8,rot=pi/8)
    for z in [.08,3.109,19.83]:col(0,0,z,.968,.55,'edge',8,rot=pi/8)
    for j in range(5):
        ang=j*pi/4
        col(.707*cos(ang),.707*sin(ang),.317,.124,19.61,'trim',8)
def chap_spur(major=False):
    w=1.72 if major else 1.041
    d=2.34 if major else 1.641
    box(0,-d*.45,.012,w,d,19.99,'ash',.088)
    for z in (0,2.68,11.72,19.761):
        cornice(0,-d*.459,z,w+.156,d+.23,.471,'edge',1)
    for l in SIG:
        col(l*(w/2-.09),-d*.913,.217,.127,19.679,'edge',8)
    niche(0,-d*.95,3.74,w*.734,7.31,'edge',.071,'ash',2)
    niche(0,-d*.95,12.47,w*.674,6.77,'edge',.061,'ash',1)
    pin(0,-d*.532,20.16,w*.521,6.723,'edge',4,1)
def main_wall(a,b,era,ident,arc=0):
    # -Y points to exterior. The 1848 temporary roof line sits above the triforium.
    choir=era=='chor'
    tower=era=='tower'
    tran=era=='arm'
    age=1300 if choir else 1868 if tower else 1848
    age2=1322 if choir else 1868 if tower else 1860
    area='高唱诗班' if choir else '塔间' if tower else '横厅' if tran else '中殿'
    label=area+' · %02d'%ident
    kind='kings' if choir else 'clear'
    k='06/'+area
    slot=clamp((a[0]-4)/136,.08,.96)
    sq=(.21+.65*slot) if choir else 1-.84*slot
    if not tower:
        axispart(k,label+' · 大拱廊',arcade,(),a,b,age,6,sq*.34)
        axispart(k,label+' · 三拱廊',triforium,(kind,),a,b,age,6,.38+.21*sq)
        loss=1939 if choir else 1943 if tran and a[1]>0 else 1945
        life=((age2,loss),(1948 if tran or choir else 1956,INF))
        axispart(k,label+' · 高侧窗',clere,(kind,),a,b,life,6,.65+.24*sq)
        axispart('02/失窗',label+' · 临时卸窗',clere,(kind,False),a,b,(loss,1948 if tran or choir else 1956),2)
    if arc>=0:
        perp=angle(a,b)
        for j,p in enumerate([a,b]):
            if j==1 and arc!=1:continue
            rad0=.749 if dist(a,b)<5.99 else .99
            part(k,label+' · 束柱上段',respond,(rad0,True),p,perp,age,6,.30)
            part(k,label+' · 高窗承肋',respond,(rad0,False),p,perp,age2,6,.63)
            if not tower:part(k,label+' · 檐口小尖塔',upper_finial,(1,),p,perp,1322 if choir else 1863,8,.932)
def outer_wall(a,b,era,idx,small=False):
    choir=era=='chor'
    tran=era=='arm'
    area='东端' if choir else '横厅侧廊' if tran else '长堂侧廊'
    age=1265 if choir else 1848
    date2=1948 if tran or choir else 1956
    k='05/' if small else '04/'
    label=area+' · %02d'%idx
    glass=('rose' if idx%3!=2 else 'kings') if choir else ('kings' if idx%2 else 'rose')
    loss=1939 if choir else 1943 if tran and a[1]>0 else 1945
    axispart(k+area,label+' · 彩窗及基墙',lower_window,(glass,int(small)),a,b,((age,loss),(date2,INF)),int(k[:2]),.24+.70*(idx%7)/7)
    axispart('02/失窗',label+' · 空窗框',lower_window,(glass,int(small),False),a,b,(loss,date2),2)
def body():
    log('Body, ambulatory & chapels')
    for a,b,db0,t in [(5.32,23.9,25.33,1360),(23.9,XC[7],W,1449),(XC[7],XC[10],YEND,1449),(XC[10],XC[-1],W,1248)]:
        part('03/大堂地坪','殿堂基台',paving,(rd(b-a),rd(db0*2)),((a+b)/2,0),0,t,3,.044)
    # separate eastern building site (1248-1449) and the future crossing
    part('03/大堂地坪','高唱诗班西跨 · 先期地坪',paving,(XC[10]-XC[9],2*W),((XC[10]+XC[9])/2,0),0,(1248,1449),3,.06)
    outerring=[(116.36,-W)]
    for i,ang in enumerate(CAPANGLES):
        pts=capplan(i)
        if i==0:outerring+=pts[3:5]
        elif i==6:outerring+=pts[2:4]
        else:outerring+=pts[2:5]
        k='05/礼拜堂 %02d'%(i+1)
        part(k,'放射礼拜堂 %02d · 六分拱'%(i+1),vault,(tuple(pts),),life=1265,stage=7,seq=i*.071)
        for j in (1,2,3):
            if (i==0 and j==1) or (i==6 and j==3):continue
            a,b=pts[j:j+2]
            outer_wall(a,b,'chor',i*3+j,True)
        for j in (2,3):
            if i==0 and j==2 or i==6 and j==3:continue
            loc=add(pts[j],(-.412313 if i==3 else 0,0))
            f=ang+(-1 if j==2 else 1)*pi/8
            part(k,'翼墙与小尖塔',chap_spur,(),loc,ang_for_out(f),1265,5,.67)
        if i<6:
            a=pts[4]
            part(k,'分隔墩',chevet_joint,(),a,ang,1265,5,.33)
            slabpts=(pts[5],pts[4])
            axispart(k,'礼拜堂侧墙',chapel_partition,(),*slabpts,1265,5,.38)
        a0,b0=APSE[i:i+2]
        main_wall(a0,b0,'chor',30+i,1 if i==6 else 0)
        part('07/东回廊','环廊梯形肋拱 %02d'%(i+1),vault,((a0,AMB[i],AMB[i+1],b0),),life=1265,seq=.38)
    # The two outermost chapels abut the long choir directly; close their west wall slivers.
    for l in SIG:
        part('05/回廊转角','转角楼梯基座',chevet_joint,(),(116.36,l*W),0,1265)
    part('03/大堂地坪','东端折线基台',baseplate,(tuple(outerring),),life=1248,seq=.01)
    for j,pt in enumerate(APSE[1:-1]):
        part('03/东端环柱','东端内环 · 柱束 %d'%(j+1),pier,(.639,'high'),pt,angle(C,pt),1265,3,.191+.07*j)
    for j,pt in enumerate(AMB[1:-1]):
        part('03/东端环柱','东端外环 · 柱束 %d'%(j+1),pier,(.718,'side'),pt,angle(C,pt),1265,3,.138+.076*j)
    part('07/高唱诗班','后殿 · 放射高拱',vault,(tuple(APSE),True,C),life=1322,seq=.967)
    # Two aisle grids, high nave and high choir on each side of the crossing.
    for l in SIG:
        for i,x0 in enumerate(XC[1:],1):
            for j,y in enumerate([M,B]):
                if i<=2 and j==0 or i==2:continue
                point=(x0,l*y)
                corner=i in (8,9) and j==0
                R=1.371 if corner else .929 if j==0 else .768
                age=1265 if i>=9 else (1380 if l<0 else 1868) if i<3 else 1449 if l<0 else 1525
                part('03/'+unitsig(l)+'侧柱列',unitsig(l)+' · '+('交叉墩' if corner else '束柱')+' %02d %d'%(i,j),pier,(R,('cross' if corner else 'high') if j==0 else 'side'),point,0,age,3,.097+.743*i/14)
            if 2<i<8 or i>=10:
                part('03/附墙柱','外墙柱脚 %02d'%i,pier,(.653,'side'),(x0,l*W),0,1265 if i>=10 else 1449 if l<0 else 1525,3,.387)
        for i,(a,b) in enumerate(range2(XC)):
            if i==8:continue
            if i>=2:
                for j,(c,d) in enumerate(range2([M,B,W])):
                    y0,y1=sorted([l*c,l*d])
                    age=1265 if i>=9 else 1525 if l==1 and i in (2,3) else 1848
                    square('07/双重侧廊','侧廊 · 四分拱 %02d.%d'%(i,j),a,b,y0,y1,age,False,.28+.287*(i/13))
            else:
                for j,(c,d) in enumerate(range2([M,TY,24.44])):
                    y0,y1=sorted([l*c,l*d])
                    square('07/塔厅','塔厅肋拱',a,b,y0,y1,1449 if l<0 else 1868)
            a0=(a,l*M);b0=(b,l*M)
            if i>=2:
                main_wall(*( (a0,b0) if l==-1 else (b0,a0) ),'chor' if i>8 else 'nave',i,1 if i in (7,12) and l==-1 or i in (2,9) and l==1 else 0)
            if (2<=i<7) or i>=10:
                a1=(a,l*W);b1=(b,l*W)
                outer_wall(*( (a1,b1) if l==-1 else (b1,a1)), 'chor' if i>=10 else 'nave',i)
        for k in SIG:
            x=XC[7] if k<0 else XC[10]
            ax=XC[8] if k<0 else XC[9]
            for j,y in enumerate(YG[2:]):
                part('03/横厅','横厅 · 柱束',pier,(.954,'high'),(ax,l*y),0,1525 if l>0 else 1449,3,.646)
                if j:part('03/横厅','横厅 · 附墙柱',pier,(.657,'side'),(x,l*y),0,1848,3,.719)
            for j,(c,d) in enumerate(range2(YG)):
                p=(ax,l*c);q=(ax,l*d)
                main_wall(*((p,q) if l*k>0 else (q,p)),'arm',j,1 if (l*k>0 and j==3) or (l*k<0 and j==0) else 0)
                if j>1:
                    x0,x1=sorted((x,ax))
                    y0,y1=sorted((l*c,l*d))
                    square('07/横厅','横厅侧拱',x0,x1,y0,y1,1848)
                    p=(x,l*c);q=(x,l*d)
                    outer_wall(*((p,q) if l*k>0 else (q,p)),'arm',j)
        for j,(c,d) in enumerate(range2(YG)):
            y0,y1=sorted((l*c,l*d))
            life=((1863,1943),(1956,INF)) if l>0 else 1863
            square('07/横厅','横厅主跨 %d'%j,XC[8],XC[9],y0,y1,life,True,.675+j*.04)
    for i,(a,b) in enumerate(range2(XC)):
        age=1322 if i>8 else 1863 if i>=2 else 1868
        life=((age,1945),(1956,INF)) if i in (2,3,4,5,7) else age
        square('07/高唱诗班' if i>8 else '07/中殿','正殿高拱 %02d'%i,a,b,-M,M,life,True,.476+(i*.031))
    log('Body OK',len(PARTS))
def chapel_partition(w):
    box(0,0,.013,w,.794,19.849,'ash')
    for j in SIG:
        with local(r=0 if j==1 else pi):
            for i in range(3):niche((i-1)*w/3.65,-.417,.83,w*.219,8.976,'in',.062,'trim',1)
# Strebewerk. The lower strut enters at springing height, the upper at the window head.
# Each runs over the first aisle, lands on a cross pier, then steps down over the outer aisle.
def flying(w,hi,lo,mode=0):
    dz=hi-lo
    theta=atan2(lo-hi,w)
    l=hypot(w,dz)
    t=.842 if not mode else .718
    # lower concave arch supports a straight coping and a perforated strip of quatrefoils
    x0=-w/2;x1=w/2
    upper=[];lower=[]
    for i in range(25):
        a=(i/24)*pi/2
        k=sin(a)
        h=hi-3.513+(lo-hi-1.831)*(1-cos(a))-1.174*k
        z=hi-dz*k-1.537
        h=min(h,z-.478)
        upper.append((x0+k*w,z))
        lower.append((x0+k*w,h))
    poly_y(upper+lower[::-1],0,t,'ash')
    trim(lower,0,(.511,t+.202),'edge')
    for j in SIG:
        trim(lower,j*(t*.5+.055),.116,'edge',7)
        trim([(x,z+.277) for x,z in lower],j*(t*.5),.091,'trim',6)
        trim(upper,j*t*.5,.118,'edge',6)
    beam((x0,0,hi-1.547),(x1,0,lo-1.547),(t+.12,.231),'ash')
    beam((x0,0,hi-.189),(x1,0,lo-.189),(t+.22,.267),'edge')
    beam((x0,0,hi-.409),(x1,0,lo-.409),(t-.032,.233),'soot')
    for j in SIG:beam((x0,j*(t*.5+.044),hi),(x1,j*(t*.5+.044),lo),.112,'edge',7)
    n=max(4,round(l/1.031))
    for i in range(n):
        u=(i+.5)/n
        x=x0+w*u;z=hi-dz*u
        with local(x,0,z-.985,ry=-theta):
            foils(0,0,0,.446,.098,4,'edge',pi/4,7)
            for j in SIG:foils(0,j*.12,0,.45,.079,4,'edge',pi/4,6)
            box(-l/n*.5,0,-.47,.173,t*.629,.97,'ash')
            if i%2==0:
                leaf(0,0,.871,.594,0,'edge',True)
def gargoyle(x,y,z,rr=1):
    with local(x,y,z,s=rr):
        beam((0,.176,0),(0,-1.3,.014),(.277,.266),'dark')
        beam((0,0,-.46),(0,-1.012,-.079),.132,'edge',6,.169)
        ball(0,-1.23,0,(.224,.34,.216),'edge',8)
        for j in SIG:
            beam((j*.127,-1.12,.13),(j*.183,-1.069,.424),.117,'edge',6,.009)
            ball(j*.119,-1.453,.088,.071,'trim',6)
            beam((j*.117,-.30,-.085),(j*.21,-.798,-.281),.061,'edge',6,.097)
        beam((0,-1.333,-.147),(0,-1.633,-.168),(.213,.123),'edge')
        ball(0,-1.514,-.043,(.102,.049,.071),'black',6)
def abutment(radial=False,end=False):
    # exterior counterfort, including sloping set-offs and drip mouldings
    w=1.967 if not radial else 1.37
    d=4.44 if not radial else 3.144
    m='ash'
    for j,(z,b,rr) in enumerate([(0,3.258,1),(3.258,11.573,.931),(11.573,19.85,.855)]):
        r=w*rr;l=d*rr
        box(0,-l*.433,z,r,l,b-z,m,.069)
        cornice(0,-l*.433,z,r+.244,l+.193,.409,'edge',1)
        if j:
            for k in SIG:
                col(k*(r*.5-.11),-l*.892,z+.44,.122,b-z-.54,'edge',8)
                box(k*(r*.5-.104),-l*.65,z+.342,.194,l*.48,b-z-.371,'ash')
    cornice(0,-d*.35,19.687,w-.038,d*.86,.813,'edge',1)
    if end:gargoyle(0,-d*.763,19.84,.942 if not radial else .804)
    if end:col(0,0,0,1.061,20.756,'ash',10)
def stack_pier(outer=False,radial=False,arm=False):
    m='ash'
    z=20.441 if outer else 19.641
    H=33.442 if outer else 39.282
    if arm:H+=.34
    w=1.726 if outer else 1.497
    d=3.405 if outer else 2.846
    if radial and outer:d=2.779;w=1.43
    cen= -1.128 if outer else 0
    with local(y=cen):
        for j,(z0,z1,r) in enumerate([(z,H-6.317,1),(H-6.317,H,.882)]):
            box(0,0,z0,w*r,d*r,z1-z0,m,.076)
            box(0,0,z0,1.25*w*r,d*r*.52,z1-z0,'ash',.052)
            cornice(0,0,z0,w*r+.119,d*r+.136,.382,'edge',1)
            for l in SIG:
                for a in SIG:col(l*(w*r*.5-.11),a*(d*r*.5-.069),z0+.269,.152,z1-z0-.404,'edge',8)
            for k in range(4):
                a=k*pi/2
                with local(r=a):
                    wf=w*r if not k%2 else d*r*.91
                    df=d*r if not k%2 else w*r*1.25
                    num=1 if not k%2 else 2
                    for i in range(num):
                        if (outer and not k%2) or k%2:
                            niche((i-(num-1)/2)*wf/num,-df*.5-.064,z0+.691,wf/num-.383,z1-z0-1.018,'edge',.081,'soot',2)
                    if j and not k%2:gable(0,-df*.5-.19,z1-1.184,wf+.09,1.893,'edge',1,False)
        cornice(0,0,H-.492,w+.169,d+.121,.491,'edge',1)
        for l in SIG:
            for v in SIG:
                xx=l*w*.463;yy=v*d*.401
                col(xx,yy,H-7.781,.16,5.034,'edge',8)
                pin(xx,yy,H-3.673,.423,7.217 if outer else 7.929,'edge',4,2)
        for k in SIG:
            pin(0,k*d*.354,H-.31,.675,7.096 if outer else 8.611,'edge',4,2)
        pin(0,0,H-.273,1.151 if outer else 1.012,10.911 if outer else 10.593,'edge',4,2)
def flyers():
    log('Double flying buttresses')
    def unit(a,b,c,age,seq,area,radial=False,arm=False,base=True):
        k='08/'+area
        t=angle(b,c)
        # pi/2 rotates the local front (-Y) to the strut axis
        rot=t+pi/2
        if base:
            part(k,area+' · 外扶壁底座',abutment,(radial,),c,rot,1265 if age==1322 else 1848,8,.056+.081*seq)
        if not arm:
            part(k,area+' · 外扶壁塔簇',stack_pier,(True,radial),c,rot,age,8,.349+.23*seq)
        part(k,area+' · 中间十字墩',stack_pier,(False,radial,arm),b,rot,age,8,.157+.217*seq)
        for i,(p,q,hi,lo) in enumerate([(a,b,44.489,38.879),(a,b,36.563,31.293)]+([] if arm else [(b,c,37.416,32.141),(b,c,29.486,25.004)])):
            axispart(k,area+(' · 上飞拱' if i%2==0 else ' · 下飞拱'),flying,(hi,lo,0),p,q,age,8,.648+.25*seq)
    for l in SIG:
        for i in (3,4,5,6,7,10,11,12,13):
            x=XC[i]
            # the angle between transept and nave shares one intermediate pier
            unit((x,l*M),(x,l*B),(x,l*W),1322 if i>=10 else 1863,(i%7)/7,'东部' if i>=10 else '长堂')
        for d in SIG:
            x1=XC[8 if d<0 else 9];x2=XC[7 if d<0 else 10]
            # first transverse strut lands on the corner pier of the long choir
            for j,y in enumerate(YG[1:-1]):
                a=(x1,l*y);b=(x2,l*y);outer=(b[0]+d*4.27,b[1])
                if j==0:
                    for H,L in [(44.489,38.879),(36.563,31.293)]:
                        axispart('08/横厅','横厅隅拱',flying,(H,L,0),a,b,1863)
                else:
                    unit(a,b,outer,1863,.29+.11*j,'横厅',False,True,False)
                    part('08/横厅','横厅 · 侧出水兽',stone_spout,(1,),off(b,0 if d>0 else pi,3.541),ang_for_out(0 if d>0 else pi),1848,8,.756,z=19.884,scale=.94)
                    part('08/横厅','横厅 · 侧扶壁',abutment,(False,),b,ang_for_out(0 if d>0 else pi),1848,8,.191)
    for i,f in enumerate(FANS):
        unit(APSE[i+1],AMB[i+1],off(C,f,20.026),1322,i/6,'放射肋系',True)
    log('Buttresses OK',len(PARTS))
# Querhaus. Large six-light southern field, smaller gallery below, open flying arches at the corners.
def tran_window(kind):
    w=14.8;sp=36.347;a=5.092;rise=7.32
    m='ash';b=26.451
    holewall(w,25.81,45.489,2*a,b,sp,rise,1.657,'soot')
    if kind:
        pane(0,.035,b,sp,a,rise,kind,6)
    for j in range(1,12):
        box(0,-.037,b+j*.774,a*2,.088,.059,'iron')
    # two tripartite lights and a central rose above their intersection
    tracery(0,-.022,b,sp,a,rise,6,'in',.174,True,1)
    for l in SIG:
        with local(r=(l+1)*pi/2):
            mold(0,-.846,sp,a,rise,b,.174,'ash' if l<0 else 'in',4,18)
    gable(0,-1.79,40.62,w-.31,12.06,'edge',2,True,True)
    cornice(0,0,44.883,w+.08,2.133,.589,'edge',1)
    rail(w,-1.169,45.461,1.656,'edge',2)
def tran_bases(w,ext):
    if ext:
        box(0,0,19.83,w,1.327,1.144,'ash')
        for j in range(3):
            xx=(j-1)*w*.228
            with local(x=xx):
                a=w*.112
                spandrel(0,0,24.082,a,1.255,25.974,.988,'edge')
                window(0,-.236,21.024,24.052,a,1.37,2,'edge','clear',.065,False,1,False)
        for j in SIG:box(j*w*.427,0,20.345,w*.176,1.115,5.624,'ash')
        cornice(0,0,25.738,w,1.86,.454,'edge')
        rail(w,-.93,26.065,1.133,'edge',1)
    else:
        for i in SIG:
            with local(x=w*.25*i):
                triforium(w/2,'clear')
    rail(w,-1.203,19.77,1.097,'edge',1)
def tranframe(outer=False):
    m='edge'
    w=2.22 if outer else 3.271
    d=4.182 if outer else 4.434
    h=34.06 if outer else 45.463
    pilaster(w,d,0,19.83,'ash',1,2)
    pilaster(w-.244,d-.42,19.83,h-19.83,'soot',2,1)
    for l in SIG:
        if not outer:pin(l*.93,-1.285,31.782,.619,14.822,'edge',4,2)
        col(l*(w*.5-.039),-1.741,20.12,.141,h-20.18,'edge',8)
        if outer:pin(l*.823,0,31.83,.398,7.261,'edge',4,1)
    if outer:
        pin(0,-.371,h-.493,1.07,11.164,'edge',4,2)
    else:
        lathe(0,-.357,[(h-.831,1.491),(h,1.661),(53.433,1.292),(53.906,1.492),(54.18,1.487)],'soot',8,pi/8)
        for j in range(8):
            u=j*pi/4
            with local(*off((0,-.357),u,1.376),r=ang_for_out(u)):
                col(-.471,-.144,h-.203,.151,8.138,m,7)
                niche(0,-.191,h+.318,.654,7.317,'edge',.078,'soot',2)
                pin(-.427,-.106,51.068,.493,9.76,'edge',4,2)
                gable(0,-.263,51.863,1.167,2.241,'edge',1,True)
        pin(0,-.329,53.662,1.442,11.963,'edge',8,2)
def tran_corner():
    m='ash'
    lathe(0,0,[(0,1.673),(.84,1.636),(.988,1.441),(19.331,1.412),(19.672,1.596),(20.28,1.596),(20.73,1.311),(31.315,1.261),(31.894,1.438)],m,8,pi/8)
    for i in range(8):
        f=i*pi/4
        with local(*off((0,0),f,1.31),r=ang_for_out(f)):
            col(-.538,.033,.43,.126,31.287,'edge',8)
            for j in (3,12,21):
                niche(0,-.097,j,.728,7.69,'edge',.06,'ash',2)
                box(0,-.149,j+.473,.147,.092,1.21,'black')
            pin(-.493,0,29.673,.368,6.733,'edge',4,1)
    pin(0,0,31.375,1.319,10.625,'edge',8,2)
def tran_crest():
    # crest of the two fronts, at the 69.95 m line
    west_pediment(14.8,True)
    with local(0,-1.141,52.625):
        niche(0,0,.148,3.411,7.438,'edge',.146,'dark',2)
        saint_shrine(0,-.233,.24,3.211,'trim',0,2)
        for j in SIG:
            niche(j*2.581,0,-1.636,1.464,5.703,'edge',.129,'dark',1)
            saint_shrine(j*2.581,-.195,-1.389,2.406,'trim',3+j,1)
def tran_wing(w):
    # pierced spandrels arranged vertically on a single-aisle transept
    for z0,z1 in [(35.51,28.321),(43.108,36.29)]:
        flying(w,z0,z1,1)
        for l in SIG:
            col(w*.382*l,-.17,z1-1.791,.17,3.77,'edge',7)
def tran_plain(hi):
    w=30.596
    for j in SIG:
        box(j*11.122,0,0,7.69,.712,hi,'ash')
        box(j*6.368,0,0,2.44,.86,hi,'ash')
    box(0,0,0,10.331,.774,hi,'wood')
    for j in range(18):box((j-8.5)*.54,-.382,0,.061,.118,hi,'oak')
def transepts():
    log('Transepts')
    for l in SIG:
        name=unitsig(l)+'横厅'
        k='09/'+name
        q=(X,l*YEND)
        r=0 if l<0 else pi
        part('02/中世纪临时墙',name+' · 临时封墙',tran_plain,(15.184,),q,r,(1525 if l>0 else 1449,1848),2)
        part(k,name+' · 中央门廊',portal,(14.8,True,1 if l<0 else 2),q,r,1848,9,.159)
        part(k,name+' · 三拱廊',tran_bases,(14.8,False),q,r,1848,9,.411)
        # wartime loss, postwar clear glazing and the 2007 abstract colour field are distinct meshes
        part(k,name+' · 旧窗',tran_window,('kings',),q,r,(1855,1945) if l<0 else ((1855,1943),(1948,INF)),9,.631)
        part('02/失窗',name+' · 暂失玻璃',tran_window,(None,),q,r,(1945 if l<0 else 1943,1948),2)
        if l<0:
            part(k,'南横厅 · 战后浅色窗',tran_window,('clear',),q,r,(1948,2007),9,.626)
            part(k,'南横厅 · 方格彩窗 2007',tran_window,('pixel',),q,r,2007,9,.627)
        part(k,name+' · 透花山墙',tran_crest,(),q,r,((1863,1945),(1948,INF)) if l>0 else 1863,9,.88)
        for j in SIG:
            x0=XC[8 if j<0 else 9]
            x1=XC[7 if j<0 else 10]
            pc=((x0+x1)/2,q[1])
            w=abs(x1-x0)
            part(k,name+' · 侧门雕群',portal,(rd(w),False,1 if j==1 else 2),pc,r,1848,9,.205)
            part(k,name+' · 侧廊透窗',tran_bases,(rd(w),True),pc,r,1848,9,.414)
            part(k,name+' · 侧翼露明拱',tran_wing,(rd(w),),pc,pi if j<0 else 0,1855,9,.753)
            part(k,name+' · 中门塔柱',tranframe,(False,),(x0,l*(YEND+1.072747)),r,1855,9,.767)
            part(k,name+' · 隅塔柱',tranframe,(True,),(x1,l*(YEND+1.17)),r,1855,9,.732)
            part(k,name+' · 梯塔',tran_corner,(),(x1+j*.837,l*(YEND-.381)),r,1855,9,.621)
            pp=(x1+j*1.49,l*37.92)
            part(k,name+' · 侧向承墩',abutment,(False,True),(x1+(.37505 if j<0 else -.15505),l*(YEND-.414)),ang_for_out(0 if j>0 else pi),1848,9,.263)
    log('Transepts OK',len(PARTS))
# Roofs. Iron and timber frames are independent of both the stone vault and the lead skin.
def truss(m='iron'):
    h=45.247;r=7.235;v=15.461
    box(0,0,h-.143,.519,2*r+.111,.324,m)
    box(0,0,h+v-.35,.263,.296,.358,m)
    for j in SIG:
        beam((0,j*r,h),(0,0,h+v),(.263,.255),m)
        beam((0,j*r,h+.35),(0,j*(r-.74),h+.006),(.181,.299),m)
        for i in range(1,6):
            y0=j*r*(1-i/6)
            z0=h+v*i/6
            beam((0,y0,h),(0,y0,z0),(.146,.164),m)
            if i<=4:
                beam((0,y0+j*r/6,h),(0,y0,z0),(.132,.133),m)
                beam((0,y0+j*r/6,z0-v/6),(0,y0,h),(.116,.121),m)
            box(0,y0,z0-.177,.283,.37,.355,m,.029)
        beam((0,r*j*.65,h+v*.35),(0,r*j*.11,h+v*.35),(.144,.155),m)
    for k in (2,4):
        box(0,0,h+v*k/6,.235,2*r*(1-k/6),.172,m)
    box(0,0,h,.228,.24,v,m)
def framing(w,m):
    N=round(w/4.5)
    for i in range(N+1):
        with local(-w/2+w*i/N,0):truss(m)
    for j in SIG:
        for k in range(6):
            y=j*7.113*(1-k/6)
            z=45.33+15.48*k/6
            box(0,y,z,w,.188,.137,m)
        for i in range(N):
            x=-w/2+w*i/N
            for k in (0,2,4):
                a=(x,j*7.113*(1-k/6),45.31+15.47*k/6)
                b=(x+w/N,j*7.113*(1-(k+2)/6),45.31+15.47*(k+2)/6)
                beam(a,b,(.108,.088),m)
                beam((x,b[1],b[2]),(b[0],a[1],a[2]),(.105,.081),m)
    box(0,0,60.638,w,.245,.22,m)
def rooflight(x,y,z,r,style=0):
    # shallow eyelid dormer
    with local(x,y,z):
        if style==0:
            p=arch(0,.12,r,r,9)
            poly_y([(-r,-.036)]+p+[(r,-.036)],-.21,.234,'black')
            trim(p,-.327,.051,'seam')
            for a,b in range2(p):
                poly3([(a[0],-.289,a[1]),(b[0],-.289,b[1]),(b[0],.42,b[1]*.38),(a[0],.42,a[1]*.38)],'lead2')
            box(0,-.217,-.079,r*2+.19,.587,.106,'lead2')
        else:
            poly_y([(-r,0),(-r,r),(0,2.42*r),(r,r),(r,0)],-.076,.26,'lead2')
            box(0,-.237,.066,1.3*r,.073,1.027*r,'black')
            for l in SIG:
                beam((l*r,-.24,r),(0,-.24,2.42*r),.088,'seam',6)
                poly3([(l*r,-.24,r),(0,-.24,2.42*r),(0,r*1.42,r*2.28),(l*r,r*1.42,.7*r)],'lead')
def crest(w):
    z=GABLE
    for j,(r,d,m) in enumerate([(.154,0,'lead2'),(.073,.285,'patina')]):
        beam((-w/2,0,z+d),(w/2,0,z+d),r,m,8)
    n=round(w/.942)
    for j in range(n):
        x=-w/2+(j+.5)*w/n
        col(x,0,z,.053,1.247,'patina',7,.033)
        ball(x,0,z+1.12,.083,'gold',7)
        beam((x-.177,0,z+.912),(x+.177,0,z+.912),.04,'patina',6)
        for l in SIG:
            beam((x,0,z+.744),(x+l*w/n*.45,0,z+.209),.053,'patina',5)
            leaf(x+l*.172,0,z+.51,.209,0 if l>0 else pi,'patina')
        if j%2==0:col(x,0,z+1.141,.058,.227,'gold',6,.005)
def roof_main(w,det=True):
    a=w/2
    b=7.373
    h=45.322
    dz=GABLE-h
    n=max(1,round(w/.926))
    for l in SIG:
        with local(r=pi if l>0 else 0):
            # skin over the purlins
            stack([[(-a,-b,h-.127),(a,-b,h-.127),(a,0,GABLE-.127),(-a,0,GABLE-.127)],
                   [(-a,-b,h),(a,-b,h),(a,0,GABLE),(-a,0,GABLE)]],'lead')
            for i in range(n):
                xx=-a+w*i/n
                beam((xx,-b-.01,h),(xx,-.01,GABLE),(.052,.088),'seam')
                for j in range(8):
                    v=(j+.5*(i%2))/8
                    box(xx+w/n*.5,-b*(1-v)-.012,h+v*dz-.027,w/n,.055,.054,'lead2')
            box(0,-b,h-.06,w,.143,.15,'lead2')
            if det:
                n0=max(1,round(w/4.68))
                for j in range(3):
                    for i in range(n0):
                        x=-a+w*(i+.31+(j%2)*.45)/n0
                        f=(.12,.417,.721)[j]
                        rooflight(x,-b*(1-f)+.08,h+f*dz,.287 if j==0 else .228)
    if det:crest(w)
def roof_triangle(a,b,c,m='lead',detail=True):
    p=[a,b,c]
    normal=(Vector(b)-Vector(a)).cross(Vector(c)-Vector(a))
    if normal.z<0:p=p[::-1]
    stack([[(x,y,z-.161) for x,y,z in p],p],m)
    if detail:
        n=max(2,round(dist(a,b)/.892))
        for i in range(n):
            pt=mp(a,b,i/n)
            beam(pt,c,.039 if i>0 else .077,'seam',5)
        for j in range(1,8):
            p1=mp(a,c,j/8);p2=mp(b,c,j/8)
            beam(p1,p2,.023,'lead2',4)
def roof_apse():
    center=(CX+.536,0,GABLE)
    for a,b in range2(APSE):
        roof_triangle(v2(a,45.326),v2(b,45.326),center)
        rr=mp(v2(mp(a,b,.5),45.326),center,.368)
        with local(*rr,angle(a,b)):rooflight(0,.093,0,.238)
    for i in SIG:roof_triangle(v2((XC[-1],0),GABLE),center,v2((XC[-1],M*i),45.326))
    with local((center[0]+XC[-1])*.5,0):crest(center[0]-XC[-1])
    col(*center,.177,5.131,'patina',10,.05)
    ball(center[0],0,GABLE+2.441,.358,'gold',12)
    for f in SIG:beam((center[0],0,GABLE+4.077),(center[0],1.11*f,GABLE+4.077),.068,'gold',8)
    col(center[0],0,GABLE+3.251,.09,2.184,'gold',8,.052)
def crossing_roof():
    # Roof planes meet a polygonal opening around the octagonal drum.
    for i in range(4):
        with local(r=i*pi/2):
            for s in SIG:
                def pair(f):
                    u=mp((7.4,0,GABLE),(7.4,7.4*s,45.317),f)
                    limit=min(3.862,5.452/(1+f))
                    v=mp((0.,0.,GABLE),u,limit/7.4)
                    return u,v
                for a,b in [(0.,.411704),(.411704,1.)]:
                    p,u=pair(a);q,v=pair(b)
                    roof_triangle(p,q,u,'lead',False)
                    roof_triangle(q,v,u,'lead',False)
                    beam(u,v,.119,'lead2',8)
                for j in range(9):
                    a,b=pair(j/8)
                    beam(a,b,.111 if j in (0,8) else .039,'lead2' if j in (0,8) else 'seam',6)
                    if j>0:
                        c,d=pair((j-1)/8)
                        for k in [1,2,3]:beam(mp(a,b,k/4),mp(c,d,k/4),.024,'lead2',5)
def lowroof(w,d,wide=True):
    # local front is the low eave
    lo=20.507;hi=24.966 if wide else 24.019
    if wide:
        rows=[(0,lo),(3.372,24.566),(d-2.22,hi),(d,24.572)]
    else:rows=[(0,lo),(d-.73,hi),(d,hi-.17)]
    for (a,h),(b,k) in range2(rows):
        u,v=a-d/2,b-d/2
        pts=[(-w/2,u,h),(w/2,u,h),(w/2,v,k),(-w/2,v,k)]
        stack([[(x,y,z-.139) for x,y,z in pts],pts],'lead')
        n=max(2,round(w/.826))
        for j in range(n):
            x=-w/2+w*j/n
            beam((x,u,h),(x,v,k),(.063,.084),'seam')
        beam((-w/2,u,h),(w/2,u,h),.047,'lead2')
    if w>4:
        for j in range(round(w/7.56)):
            rooflight(-w/2+w*(j+.5)/round(w/7.56),-d/2+1.817,22.451 if wide else 21.37,.48,1)
    for j in SIG:
        poly3([(j*w/2,-d/2,20.198),(j*w/2,d/2,20.198)]+[(j*w/2,u-d/2,z) for u,z in rows[::-1]],'lead2')
def lowchevet():
    for i,th in enumerate(CAPANGLES):
        a,b=APSE[i:i+2];c,d=AMB[i:i+2]
        p,q=v2(a,24.52),v2(b,24.52)
        r,s=v2(c,24.71),v2(d,24.71)
        roof_triangle(p,q,r);roof_triangle(q,r,s)
        pts=capplan(i)
        c0=v2(off(C,th,17.212),25.149)
        for j,(pt1,pt2) in enumerate(range2(pts)):
            def cv(f):
                return v2(pts[f],24.71 if f in (0,5) else 20.572)
            roof_triangle(cv(j),cv(j+1),c0)
        roof_triangle(c0,r,s)
        with local(*off(C,th,20.76),22.156,ang_for_out(th)):
            rooflight(0,0,0,.356,1)
def roofs():
    log('Roofs')
    for j,(a,b,age) in enumerate([(6.3,23.9,1868),(23.9,XC[8],1860),(XC[9],XC[-1],1322)]):
        w=rd(b-a)
        p=((a+b)/2,0)
        if age==1322:east_frames(w,p)
        else:part('10/高区屋架','中殿 · 铁屋架',framing,(w,'iron'),p,0,age,10,.124+j*.06)
        part('10/高区铅瓦','纵向双坡 · 铅板',roof_main,(w,),p,0,age,10,.65+j*.057)
    part('10/高区铅瓦','东端 · 折扇屋顶',roof_apse,(),life=1322,seq=.871)
    part('10/高区铅瓦','交叉部 · 四向天沟',crossing_roof,(),(X,0),0,1860,10,.818)
    part('10/侧廊铅瓦','回廊与礼拜堂 · 折面屋顶',lowchevet,(),life=1265,seq=.328)
    for l in SIG:
        q=(X,l*(M+YEND)*.5)
        part('10/高区屋架','横厅 · 铁屋架',framing,(YEND-M,'iron'),q,pi/2,1860,10,.119)
        part('10/高区铅瓦','横厅 · 铅板',roof_main,(YEND-M,),q,pi/2,1860,10,.736)
        for a,b,age in [(XC[2],XC[7],1848),(XC[10],XC[-1],1265)]:
            part('10/侧廊铅瓦','双侧廊屋顶',lowroof,(rd(b-a),rd(W-M)),((a+b)*.5,l*(M+W)*.5),pi if l>0 else 0,age,10,.45)
        for k in SIG:
            a,b=(XC[7],XC[8]) if k<0 else (XC[9],XC[10])
            p=((a+b)*.5,l*(M+YEND)*.5)
            part('10/侧廊铅瓦','横厅 · 单侧廊',lowroof,(YEND-M,rd(b-a),False),p,pi/2 if k>0 else -pi/2,1848,10,.421)
    roof_history()
    log('Roofs OK',len(PARTS))
# Choir carpentry in three states. The 1820s work and the 1883 replacement are distinct.
# The geometry represents the structural systems, not individual timbers from an inventory.
def carpentry(w,refit=False):
    m='fir' if refit else 'oak'
    n=15 if refit else 17
    dx=w/n
    for i in range(n+1):
        x=-w/2+i*dx
        ismajor=(i%3==0 or i==n)
        side=.27 if ismajor else .198
        with local(x):
            box(0,0,45.134,side,14.732,.284,m)
            for a in SIG:
                beam((0,a*7.246,45.24),(0,0,60.654),(side,.251),m)
                if ismajor:
                    beam((0,a*5.766,45.342),(0,a*2.035,51.29),(.193,.177),m)
                    beam((0,a*3.304,45.292),(0,a*3.304,53.267),(.228,.216),m)
                    beam((0,a*3.304,48.7),(0,0,52.691),(.196,.202),m)
                    beam((0,a*2.773,52.735),(0,0,56.721),(.186,.183),m)
                    for q,z in ((5.799,45.395),(3.304,53.124),(2.793,52.801),(1.807,56.773)):
                        beam((-.169,a*q,z),(.169,a*q,z),.044,'wood',6)
            for r,z in ((9.79,50.198),(6.97,53.227),(3.55,56.841)):
                box(0,0,z,.179,r,.193,m)
            if ismajor:box(0,0,45.165,.231,.246,15.55,m)
            if i<n:
                for a in SIG:
                    if i%3==1:
                        beam((0,a*4.48,50.16),(dx,a*3.136,53.224),(.151,.166),m)
                    if i%3==2:
                        beam((0,a*3.136,53.224),(dx,a*4.48,50.16),(.151,.166),m)
                if refit and ismajor:
                    for a in SIG:box(.143,4.7*a,45.176,.061,.081,.454,'iron')
    for l in SIG:
        for r,z in ((7.276,45.242),(4.847,50.175),(3.318,53.233),(1.782,56.79)):
            box(0,r*l,z,w,.187,.215,m)
    box(0,0,60.59,w,.207,.261,m)
def east_fan(m):
    # Seven facets above the apsidal vaults and the short ridge beyond the last straight bay.
    center=(CX+.536,0)
    c=v2(center,60.616)
    base=v2(center,45.269)
    beam(base,c,(.196,.196),m)
    for p in APSE:
        dx,dy=mp(center,p,.978)
        q=(dx,dy,45.269)
        beam(q,c,(.199,.212),m)
        beam(q,base,(.171,.221),m)
        for f in (.26,.57):
            p1=mp(q,base,f);p2=mp(q,c,f)
            beam(p1,p2,(.119,.141),m)
            if m=='iron':beam(p1,mp(q,c,f+.22),(.098,.081),m)
    for a,b in range2(APSE):
        for f in (.0,.26,.57,.83):
            p,q=[mp(v2(mp(center,k,.978),45.269),c,f) for k in (a,b)]
            beam(p,q,(.138,.163),m)
    for z,t in [(45.27,60.616),(60.616,45.27),(60.616,60.616),(45.27,45.27)]:
        beam((XC[-1],0,z),v2(center,t),(.162,.19),m)
def east_frames(w,p):
    stone('fir','木料 · 19 世纪冷杉','a67343',5,.48,.618)
    k='10/高区屋架'
    for i,(label,years,mat) in enumerate([('中世纪 · 橡木', (1322,1824),'oak'),('十九世纪初 · 冷杉',(1824,1883),'fir'),('1883 · 铁',1883,'iron')]):
        name=label+'屋架 · 高唱诗班'
        part(k,name,carpentry if i<2 else framing,(w,bool(i)) if i<2 else (w,mat),p,0,years,10,.30 if i!=2 else .177)
        part(k,label+'屋架 · 后殿折扇',east_fan,(mat,),life=years,stage=10,seq=.30 if i!=2 else .25)
def early_rider(kind):
    # Small tower on the western end of the choir roof; separate from the later iron crossing.
    n=6 if kind else 8
    a=1.725 if kind else 1.357
    g='lead2' if kind else 'patina'
    ring0=59.12
    lathe(0,0,[(57.39,a+.26),(59.73,a+.3),(60.94,a+.11),(62.412,a+.11),(62.525,a+.281),(62.74,a+.251)],g,n,pi/n)
    for j in range(n):
        t=tau*j/n
        with local(r=t):
            h=a*cos(pi/n)
            for s in SIG:
                beam((.47*s,-h-.164,58.911),(.47*s,-h-.164,62.517),.061,'seam',6)
    if kind==2:
        lathe(0,0,[(62.687,a+.286),(63.28,.716),(63.612,.14)],'lead',n,pi/n)
        return
    H=67.13 if kind else 65.879
    for j in range(n):
        t=tau*j/n+pi/n;p=off((0,0),t,a)
        with local(*p,r=t):
            col(0,0,62.38,.151,H-62.38,'oak',8)
            for z in (62.711,63.01,H-.429,H-.161):
                col(0,0,z,.234,.158,'lead',8)
            if not kind:
                col(.146,0,H-.316,.148,1.783,'patina',6,.016)
                ball(.146,0,H+1.626,.118,'gold')
        q=off((0,0),t+tau/n,a)
        beam(v2(p,H),v2(q,H),(.222,.167),'oak')
        beam(v2(p,H-1.181),v2(mp(p,q,.47),H),.077,'wood')
        beam(v2(q,H-1.181),v2(mp(p,q,.53),H),.077,'wood')
        if not kind:
            beam(v2(p,H-.135),v2(mp(p,q,.5),H+.896),.086,g,6)
            beam(v2(q,H-.135),v2(mp(p,q,.5),H+.896),.086,g,6)
    # The two smaller medieval bells stand for the older choir peal.
    beam((-a,0,H-.394),(a,0,H-.394),(.21,.217),'oak')
    for (r,x) in [(.5235,-.544),(.403,.544)]:
        with local(x,0,H-.383-1.71*r):bell(r,0,1.062)
    if kind:
        prof=[(H-.031,a+.233),(H+.214,a+.4),(H+.453,a+.13),(H+1.03,1.46),(H+1.676,1.343),
              (H+2.065,1.263),(H+2.412,.974),(H+2.78,.489),(H+2.95,.474),(H+3.104,.612),(H+3.22,.571),
              (H+3.28,.447),(H+3.939,.66),(H+4.271,.584),(H+4.786,.34),(H+6.264,.113)]
    else:prof=[(H-.037,a+.164),(H+.126,a+.282),(H+.573,a+.078),(H+6.657,.071)]
    lathe(0,0,prof,g,n,pi/n)
    for j in range(n):
        t=tau*j/n+pi/n
        for (z0,r0),(z1,r1) in range2(prof):
            beam(v2(off((0,0),t,r0),z0),v2(off((0,0),t,r1),z1),.038,'seam',6)
    h=prof[-1][0]
    ball(0,0,h+.176,.267,'gold',12)
    col(0,0,h,.046,1.585,'gold')
    beam((0,-.414,h+1.079),(0,.414,h+1.079),.05,'gold')
def old_guidestar():
    for i in range(8):
        a=tau*i/8
        tip=off((0,54.27),a,1.441 if i%2==0 else 1.24)
        p=off((0,54.27),a+pi/8,.535);q=off((0,54.27),a-pi/8,.535)
        poly_y([q,tip,p,(0,54.27)],-.09,.088,'gold')
        beam((0,-.175,54.27),(tip[0],-.132,tip[1]),.052,'amber',6,.012)
    ball(0,-.134,54.27,.179,'gold')
def roof_history():
    # In the absence of a precise construction date, the small early rider is shown by 1449.
    for kind,years,label in [(0,(1449,1744),'中世纪'),(1,(1744,1812),'1744 · 巴洛克'),(2,(1812,1824),'1812 · 截短的')]:
        part('02/唱诗班脊塔',label+'屋脊小塔',early_rider,(kind,),(90.36,0),0,years,2,.3 if kind==2 else .871)
    part('02/唱诗班脊塔','山墙星 · 东端临时高墙',old_guidestar,(),(85.773,0),-pi/2,(1449,1860),2,.3)
    part('02/唱诗班脊塔','山墙星 · 西段临时墙',old_guidestar,(),(23.408,0),-pi/2,(1860,1868),2,.3)
def gallery_floor():
    # Open stairwell is centred over the drum's spiral. Fan triangles meet all eight outer corners.
    c=(0.,2.719);R=4.654
    dirs=sorted([atan2(q[1]-c[1],q[0])%tau for q in circle(8,pi/8) for q in [(q[0]*R,q[1]*R)]]+[i*tau/28 for i in range(28)])
    def seg(a):
        d=(cos(a),sin(a));dl=[]
        for x,y in circle(8):
            v=x*d[0]+y*d[1]
            if v>.000001:dl.append((R*cos(pi/8)-c[1]*y)/v)
        return [off(c,a,1.022),off(c,a,min(dl))]
    for a,b in cyc(dirs):
        p,q=seg(a);r,t=seg(b)
        poly_z([p,q,t,r],65.837,.116,'lead2')
        if b-a>.011:beam(v2(p,65.954),v2(q,65.954),.01,'lead2',5)
    orbit(*c,65.955,1.04,.055,'iron',36)
    for j in range(18):
        a=tau*(j+4)/22
        p=off(c,a,1.04);q=off(c,a+tau/22,1.04)
        if j%3==0:beam(v2(p,65.949),v2(p,67.018),.023,'iron',6)
        for z in (66.455,67.018):beam(v2(p,z),v2(q,z),.032,'iron',7)
# Vierungsturm 1860/61 and the post-war interpretation. The star caps both visualisations.
def fl_base():
    gallery_floor()
    axial_skin([(52.17,4.37),(58.765,4.27),(61.408,4.361),(65.583,4.581),(65.851,4.833),(66.047,4.846),(66.233,4.332)],'lead2',8,pi/8,.095)
    ap=4.024
    for i in range(8):
        f=i*pi/4
        with local(r=f):
            for x in (-1.527,-.651,.651,1.527):
                box(x,-ap-.14,56.026,.135,.212,9.821,'seam')
            for h in (60.27,61.453,65.119):box(0,-ap-.134,h,3.54,.241,.167,'lead')
            for j in range(3):
                x=(j-1)*.91
                box(x,-ap-.169,61.762,.722,.167,2.99,'black',.04)
                for v in range(16):box(x,-ap-.263,61.828+v*.182,.71,.14,.065,'lead2')
            a=4.154*tan(pi/8)
            # octagonal open lantern
            col(a,-4.154,65.846,.361,12.213,'lead',8,rot=pi/8)
            col(a,-4.34,66.095,.204,10.453,'lead2',8,rot=pi/8)
            spandrel(0,-4.097,73.901,a,3.258,78.092,.437,'lead2')
            trim(apath(0,73.901,a,3.271,66.249),-4.308,.146,'lead',7)
            for z in (66.751,68.018,69.237,70.514,71.782,73.056,74.29):
                col(a,-4.175,z,.391,.088,'lead2',8,rot=pi/8)
            rail(3.24,-4.169,66.122,1.122,'lead',1)
            for s in SIG:
                box(s*1.527,-4.191,66.125,.168,.287,1.184,'lead')
    frame_ring(77.81,4.354,3.79,.372,'lead2')
    frame_ring(78.19,4.009,3.46,.235,'lead')
def crossing_face():
    # Planar features, a separate folded metal hairline and the narrow gilded edge of the nimbus.
    Q='lead';D='lead2';E='seam'
    # Head seen frontally. Front is negative Y. Chin slightly raised.
    section=[(-.92,-.46),(-.69,-.775),(-.415,-.975),(.415,-.975),(.69,-.775),(.92,-.46),(.995,.18),(.56,.77),(0,.94),(-.56,.77),(-.995,.18)]
    segs=[(3.413,.111,.137,-.198),(3.476,.156,.181,-.169),(3.588,.211,.211,-.118),(3.772,.222,.228,-.119),(3.899,.171,.181,-.121),(3.964,.097,.121,-.091)]
    stack([[(x*r,y*d+off0,z)for x,y in section]for z,r,d,off0 in segs],Q)
    # Folded narrow nose with sloping bridge.
    stack([[(-w,y,z),(w,y,z),(w*1.59,-.293,z),(-w*1.59,-.293,z)] for w,y,z in ((.019,-.376,3.566),(.027,-.421,3.593),(.018,-.379,3.697),(.032,-.331,3.737))],E)
    for d in SIG:
        # Eyes and incised curves.
        def lid(ps,mat,r0,y0):
            sweep([(d*u,y0+max(0,u-.084)*.84,h)for u,h in ps],r0,mat,6)
        lid([(.027,3.691),(.075,3.728),(.114,3.735),(.183,3.701)],D,.016,-.352)
        lid([(.025,3.698),(.076,3.735),(.122,3.742),(.178,3.712)],Q,.013,-.369)
        lid([(.034,3.663),(.074,3.685),(.113,3.687),(.148,3.664),(.1,3.65),(.058,3.651),(.034,3.663)],D,.009,-.356)
        ball(d*.085,-.35,3.665,(.037,.018,.013),E,8)
        lid([(.045,3.64),(.092,3.624),(.132,3.636)],Q,.006,-.347)
        lid([(.118,3.616),(.184,3.651),(.179,3.571),(.138,3.51)],Q,.009,-.34)
        ball(d*.209,-.068,3.614,(.046,.047,.097),Q,9)
        sweep([(d*.223,-.095,3.697),(d*.243,-.118,3.65),(d*.225,-.104,3.56)],.012,E)
    ball(0,-.36,3.519,(.075,.024,.025),'iron',8)
    sweep([(-.079,-.358,3.521),(-.037,-.382,3.54),(0,-.382,3.534),(.038,-.382,3.54),(.079,-.358,3.521)],.009,Q)
    sweep([(-.064,-.367,3.503),(0,-.389,3.493),(.064,-.367,3.503)],.012,E)
    ball(0,-.059,3.793,(.278,.273,.208),D,14)
    for j in range(12):
        f=tau*j/12
        def uv(a,r,z):return (r*sin(a),-.098-r*cos(a),z)
        sweep([uv(f-.15,.124,3.968),uv(f,.248,3.883),uv(f+.09,.276,3.799),uv(f+.214,.265,3.781)],.041,Q,7)
        sweep([uv(f-.09,.16,3.979),uv(f+.05,.263,3.88),uv(f+.15,.311,3.798)],.013,E,6)
    for d in SIG:
        for i in range(4):
            al=pi*(.278+i*.084)
            sweep([(d*(.302-.038*i)*sin(al),-.089-.303*cos(al),3.82),(d*.263,-.234+i*.105,3.735),
                   (d*(.285-i*.018),-.191+.112*i,3.641),(d*.218,-.082+i*.075,3.562-i*.056)],.036,Q,5)
    for a in range(-2,3):
        sweep([(a*.086,.057,3.82),(a*.119,.126,3.611),(a*.094,.169,3.352),(a*.071,.163,3.275)],.063,D,5)
    beam((0,.028,3.708),(0,.174,3.708),.391,D,40)
    ring(0,.021,3.708,.377,.028,Q,48)
    ring(0,-.001,3.708,.359,.0191,'gold',48)
def tower_wing(d):
    # The flutes move from almost horizontal at the bottom to a fan at the leading edge.
    start=[(.431,1.115),(.456,1.325),(.473,1.526),(.491,1.727),(.507,1.927),(.52,2.121),(.538,2.315),(.551,2.504),(.572,2.686),(.60,2.864),(.664,3.02),(.766,3.146),(.898,3.282)]
    end=[(.907,1.48),(.902,1.633),(.901,1.785),(.916,1.938),(.945,2.09),(.978,2.243),(1.04,2.399),(1.116,2.552),(1.212,2.707),(1.338,2.874),(1.502,3.044),(1.671,3.218),(1.878,3.429)]
    def wp(p,dy=0):
        x,z=p
        return (d*x,.3+.16*(3.43-z)/2.31-.128*x+dy,z)
    for j in range(len(start)-1):
        a,b=start[j:j+2];p,q=end[j:j+2]
        def path(x,y,u,v):
            return [mp(x,u,.025),mp(x,u,.912),mp(y,v,.917),mp(y,v,.19),mp(mp(y,v,.045),mp(x,u,.045),.158),mp(mp(y,v,.029),mp(x,u,.029),.76)]
        path0=[a,p,q,b] if d>0 else [a,b,q,p]
        stack([[wp(r,t)for r in path0]for t in [.135,-.052]],'lead2')
        r=path(a,b,p,q)
        if d<0:r=r[::-1]
        stack([[wp(x,t) for x in r]for t in [-.05,-.15]],'lead')
        sweep([wp(t,-.153) for t in [mp(a,p,.922),mp(a,p,.181),mp(mp(a,p,.094),mp(b,q,.103),.119),mp(mp(a,p,.041),mp(b,q,.037),.51),mp(b,q,.099)] ],.0234,'seam',5)
        if j%4==2:sweep([wp(mp(a,b,.812),-.048),wp(mp(p,q,.812),-.056)],.014,'iron',5)
    for pts in (start,end):sweep([wp(x,-.056) for x in pts],(.086,.14),'lead',up=(0,1,0))
    sweep([wp(p,-.106) for p in [(.546,2.977),(.884,3.402),(1.44,3.478),(1.853,3.495)]],.057,'seam',7)
    poly3([wp(p,-.015) for p in [(.55,2.993),(.863,3.386),(1.838,3.452),(.8,3.072)]],'lead')
def angel():
    # Broad, angular silhouettes on the 1960s cladding. Pleats are raised facets.
    Q='lead';D='lead2';E='seam'
    ps=[(.588,.309,.272),(.667,.319,.274),(1.968,.412,.345),(2.374,.443,.374),(2.829,.541,.363),(3.029,.551,.357),(3.123,.446,.296),(3.169,.241,.245)]
    def robe(j,z,rx,ry,o=0):
        a=tau*j/18.
        return ((rx+o)*sin(a),-.157-(ry+o)*cos(a),z)
    stack([[robe(j,z,r,h) for j in range(18)]for z,r,h in ps],D)
    for j in range(18):
        stack([[robe(j+dj,z,r,h,o)for dj,o in [(-.411,.0),(-.344,.042),(.322,.042),(.427,0)]]for z,r,h in ps[:5]],Q)
        sweep([robe(j-.337,z,r,h,.042) for z,r,h in ps[:5]],.009,E,5)
    for j in range(2):
        z=3.044+j*.061
        sweep([robe(i,z,.517-.064*j,.378-.041*j,.028)for i in range(18)],.039,Q,6,True,up=(0,0,1))
    col(0,-.13,3.092,.152,.463,Q,10,.133)
    orbit(0,-.13,3.235,.144,.013,D,16)
    with local(0,-.061):crossing_face()
    for d in SIG:
        # Tunic to the calf, a projecting bare foot.
        with local(d*.124,-.125,0,r=d*.062):
            stack([[ (rx*cos(a),ry*sin(a)+dy,z+.051*sin(a) if z<.15 else z) for a in [tau*j/10 for j in range(10)]] for z,rx,ry,dy in [(.087,.109,.22,-.172),(.227,.106,.185,-.126),(.336,.103,.132,-.076),(.633,.126,.137,-.027)]],Q)
            for j in range(5):
                x=(j-2)*.04
                beam((x,-.298,.153),(x,-.438+.009*j,.094),.027,Q,6)
                ball(x,-.422+.009*j,.101,(.023,.038,.065),Q,6)
            orbit(0,-.062,.313,.117,.012,D,10)
        # Folded sleeves and joined hands.
        p=(d*.483,-.199,2.94);q=(d*.517,-.503,2.537);r=(d*.134,-.979,2.92)
        beam(p,q,.211,Q,8,.193)
        beam(q,r,.195,Q,8,.16)
        beam(mp(q,r,.803),mp(q,r,.915),.177,E,8,.172)
        beam(mp(q,r,.855),mp(q,r,.904),.179,D,8)
        sweep([(d*.603,-.251,3.076),(d*.669,-.544,2.555),(d*.232,-1.003,2.992)],.024,E,6)
        sweep([(d*.458,-.289,2.593),(d*.509,-.491,2.382),(d*.12,-.985,2.775)],.019,D,6)
        beam((d*.122,-.978,2.863),(d*.042,-1.111,3.101),.097,Q,7,.079)
        for j in range(4):
            l=(d*.044,-1.029-j*.048,3.075)
            u=(d*.029,-1.01-j*.048,3.298+.066*sin(.83*j))
            beam(l,u,.032,Q,6,.027)
            ball(*u,.026,Q,6)
        beam((d*.108,-.98,3.003),(d*.073,-.982,3.19),.048,E,7,.032)
        beam((d*.276,-.044,2.813),(d*.664,.222,2.914),(.209,.358),D)
        beam((d*.172,.023,2.346),(d*.59,.254,2.433),(.189,.331),Q)
        sweep([(d*.364,-.038,2.708),(d*.595,-.019,2.845),(d*.689,.105,3.105)],.078,Q,8)
        tower_wing(d)
def new_spire():
    # Eight bays of sheet lead. A projecting hood and recessed pointed mouth at each dormer.
    z0=78.214
    zs=[z0,80.78,83.518,86.13,88.298,90.317,92.166,93.76,95.238,96.582,97.706,98.724,99.649,100.466,101.196,101.892,102.493,103.855]
    def r(z):return 3.046-(3.046-.369)*(z-z0)/(103.855-z0)
    def ap(z):return r(z)*cos(pi/8)
    axial_skin([(z,r(z))for z in zs],'lead',8,pi/8,.064)
    # Recessed ogee arch against each face, with the undersides visible.
    for i in range(8):
        with local(r=i*pi/4):
            for j,(b,t) in enumerate(range2(zs)):
                u=r(b)*sin(pi/8);v=r(t)*sin(pi/8)
                h=t-b
                k=min(.034,.032*u+.007)
                beam((u,-ap(b),b),(v,-ap(t),t),k*1.48,'lead2',6)
                for zh in (b,b+.494*h):
                    w=r(zh)*sin(pi/8)
                    beam((-w,-ap(zh),zh),(w,-ap(zh),zh),k*.584,'lead2',5)
                for index in (-.5,0,.5) if j<10 else (0,):
                    beam((index*u,-ap(b),b),(index*v,-ap(t),t),k*.475,'seam',5)
                if j==len(zs)-2:continue
                # The diagonals meet at the ridge of a folded zinc hood.
                w=u*.713
                rise=.954*w
                over=.734*w
                p0=(0,-ap(b)-over,b+rise)
                p1=(0,-ap(b+h*.775),b+h*.775)
                for d in SIG:
                    a0=(w*d,-ap(b)-over,b)
                    a1=(w*d,-ap(b)+.024,b)
                    m0=(w*.681*d,-ap(b)-over,b+.532*rise)
                    m1=(w*.681*d,-ap(b+.313*h)+.019,b+.313*h)
                    poly3([a0,m0,m1,a1],'lead')
                    poly3([m0,p0,p1,m1],'seam' if d>0 else 'lead')
                    poly3([a0,a1,(0,-ap(b)+.014,b),(0,-ap(b)-over,b)],'lead2')
                    for a,b1 in [(a0,m0),(m0,p0)]:beam(a,b1,k*.88,'seam',5)
                    beam(a0,a1,k*.75,'lead2',5)
                beam(p0,p1,k*.9,'seam',6)
                # Inner throat is set back from the eave and aligned with the sloping cover.
                poly3([(x,-ap(z)-over*.196,z)for x,z in [(-w*.91,b),(-w*.584,b+rise*.485),(0,b+rise*.94),(w*.584,b+rise*.485),(w*.91,b)]],'black')
    frame_ring(78.142,3.904,.876,.198,'lead')
def old_spire():
    axial_skin([(78.181,3.548),(103.868,.345)],'lead',8,pi/8,.068)
    for i in range(8):
        with local(r=i*pi/4):
            beam((1.372,-3.24,78.317),(.139,-.312,103.774),.109,'seam',7)
            for j in range(9):
                leaf(0,-(3.278-j*.314),78.741+j*2.614,.551,-pi/2,'lead2')
            gable(0,-4.21,75.682,3.462,4.289,'lead2',1,True,True)
            pin(1.625,-4.031,75.814,.541,7.98,'lead',4,2)
            gargoyle(1.59,-4.09,76.241,.81)
def star_cross():
    lathe(0,0,[(103.746,.472),(103.976,.64),(104.056,.711),(104.311,.366),(105.793,.163),(107.837,.078)],'patina',12)
    for i in range(4):
        f=i*pi/2
        leaf(0,0,105.637,1.37,f,'patina',True)
        beam((0,0,106.132),(1.026*cos(f),1.026*sin(f),106.132),.084,'patina',7)
    stellated_star()
def stellated_star():
    # Each face of the regular icosahedron supports a triangular point except the lower socket.
    from itertools import combinations
    phi=(1+sqrt(5))/2
    pts=[Vector(p) for i in SIG for j in SIG for p in [(0,i,j*phi),(i,j*phi,0),(j*phi,0,i)]]
    faces=[]
    for a,b,c in combinations(range(12),3):
        x,y,z=pts[a],pts[b],pts[c]
        if max((x-y).length,(y-z).length,(z-x).length)>2.001:continue
        if (y-x).cross(z-x).dot(x)<0:b,c=c,b
        faces.append((a,b,c))
    assert len(faces)==20
    w=(sum((pts[j] for j in faces[0]),Vector())).normalized()
    rot=w.rotation_difference(Vector((0,0,-1)))
    pts=[(rot@p).normalized()*.281 for p in pts]
    center=Vector((0,0,108.390))
    verts=[tuple(center+p)for p in pts]
    tris=[faces[0]]
    ridges=[]
    for a,b,c in faces[1:]:
        apex=(pts[a]+pts[b]+pts[c]).normalized()*.730
        q=len(verts)
        verts.append(tuple(center+apex))
        for i,j in [(a,b),(b,c),(c,a)]:
            tris.append((i,j,q))
            ridges.append((verts[i],verts[q]))
    k=geo.vs(verts)
    geo.faces([tuple(k+v for v in t) for t in tris],'gold',False)
    for a,b in ridges:beam(a,b,.0027,'gold',5,.001)
    lathe(0,0,[(107.788,.083),(107.846,.087),(107.895,.113),(107.943,.112),(107.96,.075),
               (108.114,.078),(108.151,.123),(108.179,.124)],'gold',18)
    for j in range(6):
        x,y=off((0,0),tau*j/6,.111)
        beam((x,y,107.911),(x*1.1,y*1.1,107.911),.012,'brass',6)
def crossing():
    q=(X,0)
    crossed_iron()
    part('11/铁构灯笼','交叉塔 · 通风百叶与八拱',fl_base,(),q,0,1862,11,.195)
    part('11/屋冠','新哥特式装饰 · 示意',old_spire,(),q,0,(1862,1961),11,.46)
    part('11/屋冠','战后 · 铅皮层檐',new_spire,(),q,0,1966,11,.532)
    for j in range(8):
        f=j*pi/4+pi/8
        part('11/八天使','铅覆天使 %02d'%(j+1),angel,(),off(q,f,4.757),ang_for_out(f),1967,11,.61+j*.032,z=74.442)
    part('11/屋冠','伯利恒之星',star_cross,(),q,0,((1860,1965),(1966,INF)),11,.924)
# 1860 crossing-tower frame. Reference: Richard Voigtel, Zeitschrift für Bauwesen 12 (1862),
# plates 40–42. Sections, node details and connection spacings are interpretive.
def axial_skin(profile,mat,n,r,thick):
    for j in range(n):
        angles=(r+tau*j/n,r+tau*(j+1)/n)
        for (z,a),(t,b) in range2(profile):
            def path(angle0):
                return [(u*cos(angle0),u*sin(angle0),v) for u,v in [(a,z),(b,t),(b-thick,t),(a-thick,z)]]
            edge0=path(angles[0]);edge1=path(angles[1])
            stack([edge0[::-1],edge1[::-1]],mat)
def frame_ring(z,R,r,h,mat='iron'):
    axial_skin([(z,R),(z+h,R)],mat,8,pi/8,r)
def pv8(i,r,z):
    t=pi/8+i*pi/4
    return (cos(t)*r,sin(t)*r,z)
def iron_foundation():
    # Eight inward-raking cast-iron legs. A turnbuckle and tie rod at each of the eight feet.
    root=45.699;top=53.265
    R=6.929;r=4.177
    shoe='iron'
    for j in range(8):
        f=pi/8+j*pi/4
        with local(r=f):
            box(R,0,root-.702,1.211,1.305,.612,'dark',.056)
            box(R,0,root-.092,1.10,1.208,.126,'iron',.044)
            box(R,0,root+.034,1.064,1.174,.075,'lead2',.044)
            for s in SIG:
                for d in SIG:
                    col(R+s*.413,d*.414,root+.091,.057,.086,'lead2',6)
                    col(R+s*.413,d*.414,root+.142,.036,.078,'iron',10)
            a=(R,0.,root+.083);b=(r,0.,top)
            beam(a,b,.27,'iron',20)
            for e,g,q in ((.0,.068,.342),(.062,.081,.388),(.12,.125,.289),(.32,.337,.316),(.665,.682,.316),(.875,.882,.291),(.918,.984,.346),(.97,1,.394)):
                beam(mp(a,b,e),mp(a,b,g),q,'lead2' if q>.335 else 'iron',16)
            for s in SIG:
                u=[(R-.462,root+.115),(R+.442,root+.116),(R-.131,root+.586)]
                poly_y(u,s*.312,.086,'iron')
                box(r,s*.351,top-.265,.437,.107,.282,'iron')
            box(r,0,top-.066,1.12,.93,.126,'lead2',.029)
            for s in SIG:col(r,s*.329,top-.192,.057,.372,'iron',6)
            # Eight radial rods. The screw lies outside the shoe.
            z=root+.206
            beam((.701,0,z),(R+.654,0,z),.0403,'iron',10)
            for x in [.784,1.14,3.308,R+.354,R+.492]:
                beam((x-.069,0,z),(x+.069,0,z),.091,'lead2',6)
            for i in range(9):
                x=R+.488+i*.017
                beam((x,0,z),(x+.008,0,z),.054,'iron',12)
            box(.795,0,z-.09,.167,.245,.181,'iron',.017)
        # Cross-brace each face using two intermediate collars.
        def colp(j,k):return mp(pv8(j,R,root+.124),pv8(j,r,top),k)
        for v,t in [(0.,.33),(.33,.67),(.67,1.)]:
            for h in SIG:
                p=colp(j,v if h==1 else t);q=colp(j+1,t if h==1 else v)
                beam(p,q,.034,'iron',8)
                c=mp(p,q,.774)
                beam(mp(p,q,.74),mp(p,q,.807),.063,'lead2',10)
            beam(colp(j,t),colp(j+1,t),(.092,.114),'iron')
    for z,r0 in ((root+.127,.812),(root+.263,.812)):
        orbit(0,0,z,r0,.073,'iron',48,8)
    for j in range(4):
        a=tau*j/4
        p=v2(off((0,0),a,.768),root+.249)
        b=v2(off((0,0),a,3.687),top-.078)
        beam(p,b,.046,'iron',8)
        ball(*p,.139,'lead2',8)
        beam(mp(p,b,.52),mp(p,b,.613),.077,'lead2',8)
    frame_ring(top,4.582,.956,.117)
    frame_ring(top+.117,4.49,.851,.067,'lead2')
def drum_frame():
    r=4.016
    levels=[53.414,55.591,57.614,59.866,61.078,65.889]
    for i in range(8):
        p=pv8(i,r,levels[0])
        f=pi/8+i*pi/4
        with local(*p[:2],r=f):
            box(0,0,53.332,.289,.302,12.618,'iron',.014)
            for s in SIG:
                box(.136*s,0,53.365,.047,.351,12.61,'lead2')
            for z in levels:
                box(0,0,z-.036,.397,.413,.132,'iron')
                for dx in [-.12,.12]:
                    for dh in (.237,.36):
                        beam((.135,dx,z+dh),(.188,dx,z+dh),.023,'seam',8)
        for k,(a,b) in enumerate(range2(levels)):
            for sign in SIG:
                p=pv8(i,r,a if sign==1 else b)
                q=pv8(i+1,r,b if sign==1 else a)
                if k<4 or i in [0,2,4,6]:beam(p,q,(.074,.084),'iron')
    for z in levels:
        frame_ring(z,4.09,.261,.126)
    # Open gallery posts above the wood choir-bell frame.
    for j in range(8):
        at=pv8(j,4.209,65.84)
        col(*at,.227,11.967,'iron',5,rot=j*pi/4+pi/8)
        p=pv8(j,4.209,76.947)
        q=pv8(j,.677,78.036)
        for i in range(8):
            s0=i/8;s1=(i+1)/8
            def topbrace(u):return pv8(j,4.209-3.527*(1-cos(u*pi/2)),76.947+1.089*sin(u*pi/2))
            beam(topbrace(s0),topbrace(s1),(.172,.195),'iron')
    for h in [65.818,66.067,77.707,78.06]:frame_ring(h,4.298,.441,.147,'iron')
def tower_lattice():
    b=78.13;t=103.81
    def rad0(z):return 2.886-(z-b)/(t-b)*2.624
    def arm(j,z,inside=False):
        r=rad0(z)*(.867 if inside else 1.)
        return pv8(j,r,z)
    for j in range(8):
        for i in range(8):
            z=b+(t-b)*i/8;u=b+(t-b)*(i+1)/8
            r=.05*(1-i*.064)
            for num in (0,1):
                a=arm(j,z,num);q=arm(j,u,num)
                beam(a,q,(r*2.33,r*2.74),'iron')
            for k in range(6):
                za=z+(u-z)*k/6;zb=z+(u-z)*(k+1)/6
                beam(arm(j,za,bool(k%2)),arm(j,zb,not bool(k%2)),(.047,.051),'lead2')
            for h in SIG:
                a=arm(j,z if h>0 else u);q=arm(j+1,u if h>0 else z)
                beam(a,q,(.047,.054),'iron')
            p=arm(j,z);q=arm(j+1,z)
            beam(p,q,(.123,.137),'lead2')
            with local(*p,r=pi/8+j*pi/4):
                box(-.021,0,-.112,.158,.203,.225,'iron')
                for dy in SIG:
                    for dz in SIG:beam((.049,.054*dy,.057*dz),(.078,.054*dy,.057*dz),.017,'seam',6)
    frame_ring(78.119,3.23,.612,.158)
    frame_ring(t-.087,.355,.186,.139)
    col(0.,0.,t-.09,.398,.228,'iron',12)
def choir_bell_support():
    # Timber frame behind the exterior louvres. Beam sizes and bell placement are schematic.
    for x in (-2.624,-1.312,0.,1.312,2.624):
        for s in SIG:
            box(x,s*.863,61.317,.17,.19,3.206,'oak',.016)
            beam((x,0.,64.165),(x,.815*s,63.256),(.104,.145),'wood')
        box(x,0,64.377,.183,2.026,.247,'oak',.014)
        box(x,0,61.346,.197,2.045,.233,'oak')
        for j in SIG:
            box(x+.09*j,0,64.303,.069,.323,.249,'iron',.008)
            beam((x-.143,.094*j,64.42),(x+.143,.094*j,64.42),.036,'lead2',6)
    for s in SIG:
        box(0,s*.862,61.204,5.493,.253,.218,'oak',.022)
        box(0,s*.862,64.269,5.493,.253,.184,'oak')
        for j in range(4):
            x=-2.624+j*1.312
            beam((x,s*.908,61.464),(x+1.312,s*.908,64.208),(.139,.121),'wood')
        beam((-3.52,s*1.91,61.124),(3.52,s*1.91,61.124),(.229,.263),'iron')
    for x in (-2.424,2.424):box(x,0,61.026,.24,4.044,.183,'iron')
def drum_access():
    # Interpretation of the small spiral stair in the drum and of the internal access ladder.
    c=(0.,2.719)
    col(*c,53.32,.084,12.772,'iron',12)
    for k in range(68):
        a=k*tau/17;z=53.363+12.584*(k+1)/68
        rail0=[]
        for s in (a,a+pi/17,a+tau/17):rail0.append(off(c,s,.918))
        poly_z(rail0+[off(c,a+tau/17,.073),off(c,a,.073)],z-.063,.061,'iron')
        beam(v2(rail0[0],z+.93),v2(rail0[-1],z+1.1151),.032,'lead2',8)
        if k%2:beam(v2(rail0[0],z),v2(rail0[0],z+.93),.023,'iron',6)
def retracting_ladder():
    for s in SIG:
        col(s*.22,0,78.043,.037,11.867,'silver',10)
        beam((s*.212,0,89.853),(s*.201,.259,90.801),.013,'iron',5)
    for j in range(40):beam((-.212,0,78.19+.292*j),(.212,0,78.19+.292*j),.0178,'silver',8)
    col(0,0,78.036,.526,.036,'silver',24)
    box(0,.193,90.71,1.131,.247,.3,'iron',.034)
def crossed_iron():
    q=(X,0);k='11/交叉塔铁架'
    for seq,fn,name in ((.043,iron_foundation,'八只铁鞋、斜柱与拉环'),(.105,drum_frame,'鼓座与通廊立柱'),(.154,tower_lattice,'八片格构梁与环带'),(.163,drum_access,'鼓座内的螺旋梯')):
        part(k,'交叉塔 · '+name,fn,(),q,0,1860,11,seq)
    part('11/交叉塔钟组','唱诗钟 · 木钟架',choir_bell_support,(),q,0,1862,11,.348)
    part('11/交叉塔铁架','塔冠内的伸缩梯',retracting_ladder,(),q,0,2005,11,.59)
# 中世纪唱诗班临时隔墙。按 1863 年拆墙前的摄影、色稿及工坊对描图的解说新绘。
# 色层均为程序生成的几何色面。局部尺寸、纹章、人物、起始年为示意。
def pigment_set():
    for code,col0 in [
        ('墨','282233'),('靛','24336a'),('群青','344a8a'),('花青','537ab2'),('青白','8eadd3'),
        ('绿土','377979'),('红土','ad4838'),('胭脂','6b2831'),('朱红','d4704f'),('赭','805234'),
        ('黄土','c39856'),('金箔','ebc96f'),('亮金','f8e3a4'),('肉','ecc095'),('石灰','f0e1c1')]:
        m,g,bs,out=base('壁'+code,'隔墙壁画 · '+code,col0,.137 if code=='金箔' else .015,.748)
        coord=g.nd('TexCoord',-980,78)
        n=g.tex(coord.outputs['Object'],-770,80,4.6,4,.697)
        raw=rgba(col0)
        light=g.ramp(n,-489,110,[(.227,tuple(v*.579 for v in raw[:3])+(1,)),(.766,tuple(v*1.188 for v in raw[:3])+(1,))])
        g.inp(bs,'Base Color',light)
        g.inp(bs,'Emission Color',raw)
        g.inp(bs,'Emission Strength',.171)
def mural():
    # Coordinates run from the lower centre to the tip of the painted field in metres.
    def paint(pigment,layer,pts):
        poly_y(pts,-.0022*layer,0,'壁'+pigment)
    def circlepaint(c,k,x,z,a,b=None,n=22):
        paint(c,k,[(x+u*a,z+v*(b or a)) for u,v in circle(n)])
    def strip(c,k,x,z,w,h):
        paint(c,k,[(x-w/2,z),(x+w/2,z),(x+w/2,z+h),(x-w/2,z+h)])
    def trace(c,k,pts,w):
        for (x1,z1),(x2,z2) in range2(pts):
            a=atan2(z2-z1,x2-x1);xp=-sin(a)*w/2;zp=cos(a)*w/2
            paint(c,k,[(x1+xp,z1+zp),(x1-xp,z1-zp),(x2-xp,z2-zp),(x2+xp,z2+zp)])
    def floweret(x,z,size,col='青白',k=8):
        paint(col,k,[(x+size*(1 if j%2==0 else .32)*a,z+size*(1 if j%2==0 else .32)*b)for j,(a,b)in enumerate(circle(8))])
    a=6.191;h=8.328;spring=6.27
    for i,(c,w) in enumerate((('墨',.434),('黄土',.317),('靛',.26),('绿土',.186),('亮金',.072),('群青',0))):
        paint(c,i,apath(0,spring,a,h,-w,36,w))
    # Diamond tiles, with a star field over the throne.
    for row in range(38):
        z=.244+row*.374
        for j in range(-9,10):
            x=.744*(j+row%2/2)
            if abs(x)>5.938 or z>archpt(spring,a,h,min(a,abs(x)+.301))-.265:continue
            if z>9.766+1.16*(x/a)**2:continue
            paint('花青',6,[(x-.355,z),(x,z+.351),(x+.355,z),(x,z-.351)])
            floweret(x,z,.135)
            for u,v in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                circlepaint('群青',7,x+u*.098,z+v*.096,.054,n=6)
    sky=arch(0,spring,a,h,72)
    def horizon(x):return 9.773+1.267*(x/a)**2
    hi=[p for p in sky if p[1]>horizon(p[0])]
    lower=[(x,horizon(x)) for x in np.linspace(hi[-1][0],hi[0][0],41)]
    paint('靛',9,hi+lower)
    trace('金箔',10,lower,.164)
    for i in range(-16,17):
        for j in range(18):
            x=.289*(i+.5*(j%2));z=9.952+j*.268
            if horizon(x)+.124<z<archpt(spring,a,h,x)-.082:floweret(x,z,.065,'亮金',11)
    for l in SIG:
        for i in range(4):circlepaint('石灰' if i%2 else '青白',13,l*(4.056+i*.228),10.586+i*.127,.218+i*.021,.241,n=14)
    # Blind niche at the centre, a set of very shallow painted profiles.
    for i,(c,w) in enumerate([('墨',.513),('黄土',.479),('石灰',.396),('赭',.2),('亮金',.144),('墨',.064)]):
        paint(c,12+i,apath(0,7.1,1.124,2.067,.042,21,w))
    for key,w,c in [(18,.079,'黄土'),(19,.032,'亮金')]:
        for j in range(2):trace(c,key,apath((j-.5)*1.118,6.343,.559,.923,.127),w)
        trace(c,key,[(.594*u,7.821+.594*v) for u,v in circle(32)]+[(.594,7.821)],w)
        trace(c,key,[(.145*(3.23+.727*cos(4*f))*cos(f),7.821+.145*(3.23+.727*cos(4*f))*sin(f)) for f in np.linspace(0,tau,57)],w*.7)
    # Apostle figures with nimbuses, small faces, falling mantle folds and attributes.
    def saint(side):
        l=side
        x=l*3.692;z=2.188
        def localpts(a):return [(x+t*l,z+b)for t,b in a]
        def pg(c,k,a):paint(c,k,localpts(a))
        def ln(c,k,a,w):trace(c,k,localpts(a),w)
        cloak='黄土' if l<0 else '红土'
        shade='赭' if l<0 else '胭脂'
        lining='绿土' if l<0 else '群青'
        halo(x,6.947,.618,l)
        pg('墨',20,[(-.663,-.013),(-.774,.177),(-.571,1.626),(-1.091,2.561),(-.659,3.925),(-.232,4.57),(.43,4.514),(.952,3.505),(.789,2.835),(.857,2.316),(.763,.494),(.998,.069),(.669,-.124)])
        pg(lining,21,[(-.591,.041),(-.368,2.33),(.526,3.022),(.686,1.082),(.835,.161),(.692,-.004),(.323,.142),(-.19,.071)])
        pg(cloak,22,[(-.703,.164),(-.509,1.692),(-1,2.62),(-.655,3.918),(-.247,4.547),(.332,4.487),(.899,3.527),(.727,2.827),(.768,2.427),(.701,.918),(.794,.381),(.326,1.725),(.286,2.796),(-.11,1.33)])
        pg(shade,23,[(-.645,.262),(-.497,1.578),(-.893,2.701),(-.621,3.235),(-.283,2.702),(.216,2.872),(-.318,2.516),(-.161,1.617)])
        pg(lining,24,[(-.642,3.893),(-.312,4.44),(.316,4.43),(.313,3.921),(.167,3.591),(-.15,3.206),(-.379,3.545)])
        for xx in (-.382,-.146,.217,.462):
            ln('亮金',25,[(xx+.023,.218),(xx-.076,.838),(xx+.181,1.837)],.026)
        ln('金箔',25,[(-.766,3.237),(-.404,2.923),(.055,2.806),(.572,2.846),(.711,3.054)],.044)
        ln('石灰',25,[(-.673,3.901),(-.327,3.417),(-.105,3.232),(.308,3.941)],.046)
        pg(shade,25,[(.829,3.516),(.43,3.775),(.112,2.948),(-.422,3.202),(-.579,2.944),(-.017,2.453),(.399,2.727)])
        ln('亮金',26,[(-.537,2.82),(.047,2.563),(.396,2.811)],.036)
        circlepaint('肉',27,x-l*.439,z+3.085,.197,.134)
        circlepaint('肉',27,x+l*.487,z+2.616,.171,.158)
        if l<0:
            # Peter's key
            ln('金箔',28,[(-.773,2.476),(-.776,4.323)],.092)
            ln('亮金',29,[(-.732,2.716),(-.754,4.32)],.024)
            for a0 in [-.178,-.064,.03]:
                ln('亮金',29,[(-.948,4.223+a0),(-.751,4.223+a0)],.059)
            circlepaint('金箔',29,x-l*.771,z+2.552,.177)
            circlepaint('胭脂',30,x-l*.771,z+2.552,.089)
        else:
            # Paul's sword
            pg('石灰',27,[(.368,2.457),(.591,2.457),(.46,.526)])
            ln('黄土',28,[(.469,.861),(.473,2.968)],.066);ln('金箔',29,[(.116,2.465),(.8,2.465)],.115)
            circlepaint('金箔',29,x+.477,z+2.954,.103)
        ln('墨',24,[(-.497,-.171),(.523,-.172)],.228)
        pg('绿土',25,[(-.947,-.124),(.825,-.124),(.662,-.363),(-.733,-.371)])
        strip('亮金',26,x,z-.263,1.633,.034)
    def halo(x,z,r,l,chief=False):
        for i,(c,s) in enumerate([('墨',1.054),('金箔',1),('亮金',.89),('黄土',.85),('金箔',.776)]):
            circlepaint(c,12+i,x,z,r*s)
        for xx,zz in circle(16):
            circlepaint('亮金',17,x+xx*r*.923,z+zz*r*.923,r*.029,n=6)
        if chief:
            strip('红土',17,x,z-.45,2*r,.086)
            strip('红土',17,x,z,.09,r)
        hair='赭' if l<0 else '墨'
        # A field of small nested arcs gives each lock a contour at oblique incidence.
        def face(c,k,pts,w):
            trace(c,k,[(x+a*r,z+b*r) for a,b in pts],r*w)
        def dot(c,k,a,b,w,h=0):
            circlepaint(c,k,x+a*r,z+b*r,w*r,(h or w)*r,n=14)
        dot('墨',31,0,-.107,.65,.813)
        dot(hair,32,0,-.127,.619,.765)
        for side in SIG:
            dot('黄土' if l<0 else '赭',33,side*.487,-.114,.127,.274)
            dot('肉',34,side*.446,-.138,.084,.156)
        dot('墨',33,-l*.143,-.47,.48,.56 if l<0 else .67)
        dot(hair,34,-l*.143,-.471,.443,.517 if l<0 else .623)
        dot('朱红',35,-l*.12,-.112,.463,.528)
        dot('肉',36,-l*.12,-.084,.442,.495)
        dot('石灰',37,-l*.087,.178,.268,.12)
        for j in range(-3,4):
            a=j*.138-l*.125
            face('黄土' if l<0 else '赭',36,[(a*.87,-.488),(a*.932,-.665),(a*.714,-.794-.049*abs(j)),(a*.839,-.898-.098*(l>=0)+.024*abs(j))],.025)
        for j in range(13):
            a=(j/12-.5)*pi*1.133
            u,v=.476*sin(a)-.049*l,.49*cos(a)
            dot(hair,38,u,v,.141,.137)
            face('黄土' if l<0 else '赭',39,[(u-.09,v-.032),(u+.016,v+.063),(u+.105,v-.046)],.031)
        for e in SIG:
            a=-l*.156+e*.197
            face('赭',40,[(a-e*.141,.061),(a,.123),(a+e*.153,.061)],.039)
            dot('赭',40,a,-.047,.148,.062)
            dot('石灰',41,a,-.054,.119,.043)
            dot('墨',42,a-l*.026,-.039,.052,.065)
            dot('亮金',43,a-l*.033,-.012,.016)
            dot('朱红',40,a+e*.068,-.204,.083,.042)
            face(hair,40,[(-l*.141+e*.019,-.282),(-l*.141+e*.171,-.318),(-l*.141+e*.246,-.438)],.045)
        face('赭',40,[(-l*.134,.078),(-l*.224,-.209),(-l*.101,-.244)],.034)
        dot('胭脂',41,-l*.141,-.389,.114,.043)
        face('红土',42,[(-l*.14-.091,-.379),(-l*.141,-.356),(-l*.14+.079,-.383)],.025)
    for side in SIG:saint(side)
    # Enthroned central figure and the two heraldic groups at the base.
    strip('黄土',12,0,10.104,2.517,2.911)
    strip('胭脂',13,0,10.251,2.31,2.485)
    for l in SIG:
        strip('亮金',14,l*1.12,10.153,.116,3.117)
        floweret(l*1.12,13.295,.182,'金箔',15)
        for i in range(4):
            strip('黄土',14,l*.233,10.05+i*.078,2.116,.049)
    halo(0,13.142,.592,0,True)
    paint('石灰',21,[(-1.108,11.999),(-.832,12.532),(-.152,12.711),(.426,12.576),(.841,12.146),(.943,11.994),(.551,10.736),(-.718,10.618)])
    paint('红土',22,[(-.956,10.235),(-.638,10.647),(-.714,11.434),(-.309,11.836),(-.102,12.388),(.323,12.732),(.718,12.439),(.792,11.754),(.371,11.629),(.809,11.348),(.613,10.237),(.15,10.328),(-.11,11.129),(-.36,10.387)])
    for l in SIG:
        trace('亮金',24,[(l*.84,10.394),(l*.511,10.822),(l*.388,11.073),(l*.128,11.353)],.041)
        circlepaint('肉',25,l*.765,12.117,.148,.234)
    strip('绿土',26,.762,11.754,.489,.643);strip('金箔',27,.74,11.848,.033,.461);strip('金箔',27,.74,12.161,.258,.044)
    # Bright and shaded seams follow the two sides of the red mantle.
    def fold(c,k,a,b,d,w):
        trace(c,k,[(a[0]*(1-t)**2+2*b[0]*t*(1-t)+d[0]*t*t,a[1]*(1-t)**2+2*b[1]*t*(1-t)+d[1]*t*t)for t in np.linspace(0.,1.,13)],w)
    paint('胭脂',24,[(-.824,10.23),(-.634,10.729),(-.701,11.387),(-.34,11.686),(-.472,11.124),(-.371,10.649),(-.699,10.342)])
    paint('胭脂',24,[(.625,10.282),(.493,11.182),(.322,11.598),(.702,11.476),(.781,11.35)])
    for i in range(4):
        fold('朱红',25,(-.679,11.343+i*.079),(.301,11.338+i*.122),(.469,12.337+i*.082),.051)
        fold('金箔',26,(-.679,11.378+i*.079),(.301,11.371+i*.122),(.469,12.364+i*.082),.016)
        fold('黄土',26,(-.611+i*.097,12.518),(-.793+i*.171,12.087),(-.551+i*.076,11.918),.028)
    fold('亮金',27,(-.892,10.374),(-.626,10.916),(-.614,11.35),.049)
    fold('亮金',27,(.783,10.362),(.578,10.987),(.366,11.463),.039)
    for i in range(4):
        trace('肉',28,[(-.868+i*.064,12.266),(-.962+i*.097,12.393+.14*(i in (1,2)))],.049)
    for l in SIG:
        circlepaint('肉',29,l*.551,10.262,.202,.074)
        trace('胭脂',30,[(l*.456,10.229),(l*.751,10.264)],.038)
        for j in range(10):
            circlepaint('石灰',29,l*1.118,10.448+j*.253,.041,n=9)
    for j in range(8):floweret((j-3.5)*.261,10.127,.063,'靛',31)
    # Celestial signs above the stars, two ribbons with simplified Latin names.
    for l in SIG:
        x=l*3.916;z=10.913
        if l<0:
            paint('黄土',14,[(x+(.551 if j%2 else .388)*u,z+(.573 if j%2 else .388)*v)for j,(u,v)in enumerate(circle(24))])
            circlepaint('亮金',15,x,z,.319)
        else:
            circlepaint('黄土',14,x,z,.446)
            circlepaint('金箔',15,x,z,.4)
            circlepaint('靛',16,x+.17,z+.026,.376)
        def ribbon(a,b):return (3.754*l+a,8.49+.093*sin(2.33*a+l*.873)+b)
        for i,c in enumerate(('墨','黄土','石灰')):
            w=1.149-i*.063;d=.281-i*.038
            paint(c,18+i,[ribbon(a,d) for a in np.linspace(-w,w,25)]+[ribbon(w-.107,0)]+[ribbon(a,-d) for a in np.linspace(w,-w,25)]+[ribbon(-w+.107,0)])
        script={'S':'8635210','P':'06853','E':'8602 34','R':'06853 42','V':'618','T':'68 71','A':'072 35','L':'602','·':'35'}
        text='S·PETRVS' if l<0 else 'S·PAVLVS'
        for j,symbol in enumerate(text):
            for stroke in script[symbol].split():
                trace('墨',21,[ribbon((j-3.5)*.208+(int(v)%3-1)*.071,(int(v)//3-1)*.128) for v in stroke],.029)
    # Fold highlights, cuffs, Peter's cross and Paul’s mantle border.
    for l in SIG:
        x=l*3.692
        def pl(c,k,points,w=.027):
            trace(c,k,[(x+l*a,2.188+b)for a,b in points],w)
        def smooth_fold(c,k,a,b,d,w=.027):
            pl(c,k,[(a[0]*(1-t)**2+2*b[0]*t*(1-t)+d[0]*t*t,a[1]*(1-t)**2+2*b[1]*t*(1-t)+d[1]*t*t)for t in np.linspace(0.,1.,12)],w)
        for j in range(4):
            smooth_fold('胭脂' if l>0 else '赭',28,(-.574-j*.027,3.867-j*.103),(-.18,2.641-j*.263),(.568,3.731-j*.182),.047)
            smooth_fold('金箔',29,(-.574-j*.027,3.881-j*.103),(-.18,2.655-j*.263),(.568,3.745-j*.182),.019)
        for j in range(4):
            smooth_fold('黄土' if l<0 else '朱红',29,(-.402-j*.028,2.694-j*.15),(.301,2.138-j*.233),(.65,2.713-j*.267),.041)
        smooth_fold('石灰',28,(-.772,2.786),(-.351,.789),(-.712,.314),.031)
        smooth_fold('石灰',28,(.673,2.893),(.423,1.845),(.796,.432),.032)
        for j in range(4):
            pl('赭',31,[(-.516+j*.042,3.163),(-.531+j*.042,3.008)],.013)
            pl('赭',31,[(.379+j*.048,2.705),(.399+j*.048,2.566)],.013)
        if l<0:
            pl('金箔',32,[(.558,2.654),(.902,4.683)],.071)
            pl('金箔',32,[(.569,4.315),(1.108,4.209)],.074)
        for j in range(5):floweret(x+(j-2)*.292,1.961,.062,'靛',30)
    # Narrow merlons and a small canopy above the two painted lancets.
    for l in SIG:
        for i in range(3):
            trace('石灰' if i==0 else '黄土',23,[(l*(1.18+i*.132),.083),(l*(1.18+i*.132),7.076)],.071)
        for j in range(3):
            trace('黄土' if j else '亮金',25,[(l*(.031+j*.043),.086),(l*(.031+j*.043),6.306)],.037)
        for j in (0,1):
            trace('青白' if j else '亮金',24,apath(l*.559,6.289,.42+j*.055,.717+j*.078,6.21,13),.029)
        strip('黄土',24,l*.99,6.165,.242,.079)
        strip('亮金',25,l*.99,6.267,.268,.045)
    # The donor kneels at the lower left. The heraldry gives the disposition, not an attribution.
    def donor(c,k,pts):paint(c,k,[(x-5.664,z+.08)for x,z in pts])
    donor('墨',27,[(-.435,0),(-.413,1.36),(-.111,2.039),(.155,1.974),(.555,1.37),(1.669,.879),(1.992,.881),(2.103,.316),(2.269,.008)])
    donor('赭',28,[(-.325,.037),(-.285,1.33),(.033,1.813),(.528,1.295),(1.658,.788),(1.915,.81),(2.024,.35),(2.131,.071)])
    donor('黄土',29,[(.233,.152),(.833,.797),(1.352,.847),(1.84,.73),(1.943,.427),(2.048,.232),(1.649,.746),(1.359,.537)])
    donor('群青',30,[(-.359,.155),(-.329,1.405),(-.139,1.859),(.047,1.912),(.385,1.37),(.831,1.131),(.18,1.245),(.032,.417)])
    donor('花青',31,[(-.264,.615),(-.128,1.722),(.113,1.346),(-.052,1.318),(-.158,.772)])
    trace('金箔',32,[(-6.006,.205),(-5.598,.571),(-5.532,1.284),(-4.888,1.14)],.069)
    circlepaint('赭',31,-5.584,2.067,.283,.337)
    circlepaint('肉',32,-5.519,2.079,.21,.239)
    circlepaint('墨',33,-5.42,2.11,.032)
    trace('胭脂',33,[(-5.468,1.965),(-5.379,1.96)],.036)
    donor('墨',34,[(-.29,2.167),(-.438,2.673),(-.179,2.945),(.249,2.376),(.288,2.214)])
    donor('石灰',35,[(-.237,2.211),(-.382,2.628),(-.167,2.841),(.185,2.354),(.195,2.247)])
    trace('金箔',36,[(-5.852,2.865),(-5.674,2.314),(-5.414,2.361),(-5.889,2.3)],.073)
    for i in range(4):
        trace('肉',36,[(-4.959+i*.026,1.221),(-4.728+i*.023,1.579)],.058)
    trace('金箔',37,[(-5.925,1.881),(-4.218,.216)],.072)
    # Shields, crests and two helms under the consoles.
    for j,x in enumerate((-2.263,2.263,3.818,5.409)):
        def coat(c,k,r):
            paint(c,k,[(x-r,1.313),(x+r,1.373),(x+r*.91,.758),(x+r*.55,.36),(x,.155),(x-r*.55,.36),(x-r,.78)])
        coat('墨',13,.647);coat('石灰' if j!=2 else '靛',14,.557)
        if j!=2:
            strip('胭脂',15,x,.276,.172,1.011)
            strip('胭脂',15,x,.772,1.026,.177)
            circlepaint('黄土',16,x,.813,.187,.207)
            floweret(x,.811,.138,'金箔',17)
        else:
            for px,pz in ((-.261,1.067),(.239,1.033),(0,.586)):floweret(x+px,pz,.213,'石灰',15)
        if j==2:continue
        for c1,k1,r1 in [('墨',19,.433),('青白',20,.36)]:
            paint(c1,k1,[(x-r1,1.442),(x+r1,1.419),(x+r1,1.955),(x,2.069),(x-r1,1.884)])
        strip('墨',21,x,1.694,.696,.083)
        for i in range(4):strip('群青',22,x+(i-1.5)*.094,1.478,.034,.18)
        for i,(c,s) in enumerate([('墨',.319),('红土',.283),('绿土',.215),('黄土',.128)]):circlepaint(c,23+i,x,2.267,s)
        floweret(x,2.276,.122,'金箔',27)
# I     城市考古与卡洛林旧堂
# 313 是文献节点，不设想一座已知形态的主教座堂。罗马街区、洗礼堂均按遗址展示手法处理。
def road_fragment():
    for i in range(2):
        for j in SIG:
            x0=38+i*67
            box(x0,-7*j,.02,49,1.77,.19,'old',.061)
            for k in range(8):
                x=x0+(k-3.5)*6.024
                lathe(x,7*j,[(.21,.681),(.394,.681),(.553,.561),(.729,.533),(.832,.421),(4.615,.367),(4.81,.535),(5.043,.591)],'old',12)
                box(x,7*j,5.04,1.36,1.36,.32,'old',.065)
            box(x0,j*7,5.34,45.207,.888,.83,'trim',.051)
            box(x0,j*7,6.171,45.504,1.12,.253,'old')
    box(72,0,-.091,145,11,.171,'plaza',.03)
    for j in SIG:
        for k in range(59):
            box(1.234+k*2.441,j*5.48,.002,2.398,.487,.222,'ash',.08)
def scenery_roman():
    R=random.Random(313)
    for x0,y0 in ((41,23),(68,-24),(111,22),(123,-22)):
        with local(x0,y0):
            box(0,0,-.064,26,25,.19,'floor')
            for j in SIG:
                for a in [0,pi/2]:
                    with local(r=a):
                        for t in range(6):
                            z=R.uniform(1.72,3.44)
                            box(-10.35+t*4.164,j*12.027,.012,4.162,.87,z,'old',.073)
                            for z1 in (.714,1.529,2.437):
                                if z1<z:box(-10.35+t*4.164,j*12.027,z1,4.157,.93,.174,'brick')
                        box(0,j*6.52,.03,23.48,.726,.861,'ash')
            for x in range(-10,11,2):
                for y in range(-4,5,2):
                    for k in range(3):box(x,y,.134+k*.276,.691,.691,.259,'brick',.022)
                    if x<4:box(x,y,.978,1.995,1.996,.208,'old')
            for j in range(4):
                box(-10+j*4,8,.249,1.72,5.17,.175,'red')
    # fragments of northern town wall
    for j in range(18):
        x=3+8.37*j;h=1.71+1.06*sin(j*.23)**2
        box(x,43.01,0,8.376,2.625,h,'ash',.15)
        box(x,43.01,h,8.213,2.652,.231,'brick')
def baptistery():
    mar='old'
    points=[(-8.84,-3.85),(-4.13,-3.85),(-4.13,-8.67),(4.13,-8.67),(4.13,-3.85),(8.84,-3.85),(8.84,3.85),(4.13,3.85),(4.13,8.67),(-4.13,8.67),(-4.13,3.85),(-8.84,3.85)]
    poly_z(points,-.15,.24,'floor')
    for i,(a,b) in enumerate(cyc(points)):
        if i in (5,11):
            for u,v in [(0,.32),(.68,1)]:slab(mp(a,b,u),mp(a,b,v),.09,.609,.793,mar,.055)
        else:
            slab(a,b,.069,.636,.779 if i<7 else 1.475,mar,.063)
            slab(a,b,.782 if i<7 else 1.484,.715,.127,'brick',.026)
    for j in range(8):
        a=pi/8+j*pi/4
        b=a+pi/4
        c=mp(off((0,0),a,2.658),off((0,0),b,2.658),.5)
        for i in range(9):
            t0=i/9;t1=(i+1)/9
            def arc(t):return off(mp(off((0,0),a,2.658),off((0,0),b,2.658),t),a+pi/8,-.327*sin(pi*t))
            def edge(t):return mp(off((0,0),a,1.793),off((0,0),b,1.793),t)
            p=[arc(t0),arc(t1),edge(t1),edge(t0)]
            poly_z(p,.038,1.09,'ash')
            poly_z(p,1.126,.139,'old')
            poly_z(p,.934,.069,'brick')
        x,y=off((0,0),a,2.22)
        col(x,y,1.266,.304,.17,'trim',8,rot=pi/8)
        col(x,y,1.436,.179,1.46+.67*sin(j*3.381),'old',12)
    col(0,0,.134,1.816,.091,'patina',8,rot=pi/8)
    for k in SIG:
        for j in range(3):box(k*(1.566-.309*j),0,.227,.393,1.227,.772-.247*j,'old',.035)
def merovingian():
    # only a footprint and truncated walls, not an assertion of the vanished superstructure
    for y in (-13,-6.1,6.1,13):
        box(102,y,-.094,56,1.03,1.28,'ash',.09)
        for x in range(76,131,6):
            box(x,y,1.118,1.21,1.21,.35,'trim',.041)
            col(x,y,1.47,.48,.96+sin(x+y)*.757,'old',10)
    box(102,0,-.085,57,26,.125,'floor')
    box(74.29,0,0,1.04,26,1.321,'ash')
    for j in SIG:box(130.04,j*9.64,0,1.031,7.09,1.317,'ash')
    pts=[off((130,0),pi*(i/14-.5),6.14) for i in range(15)]
    for a,b in range2(pts):slab(a,b,0,1.116,1.34,'ash')
    poly_z(pts,-.04,.442,'in')
def roman_cross(x,y,z,h=2.6):
    col(x,y,z,.074,h,'brass',8)
    for a in SIG:
        beam((x,y,z+h*.651),(x,y+a*h*.272,z+h*.651),.068,'gold',7)
        ball(x,y+a*h*.272,z+h*.651,.104,'gold',7)
    ball(x,y,z,.29,'brass',9)
def old_slope(x1,x2,a,y1,h1,y2,h2,m='tile'):
    p=[(x1,y1,h1),(x2,y1,h1),(x2,y2,h2),(x1,y2,h2)]
    if y2<y1:p=p[::-1]
    stack([[(i,j,k-.22) for i,j,k in p],p],m)
    for x in np.linspace(x1,x2,int(abs(x2-x1)/.746)+1):
        beam((x,y1,h1),(x,y2,h2),.043,'wood',5)
    box((x1+x2)/2,y1,h1-.252,x2-x1,.35,.254,'wood',.019)
def old_gable(w,d,b,h,m='tile'):
    for l in SIG:old_slope(-w/2-.31,w/2+.31,0,(d/2+.341)*l,b,0,b+h,m)
    for l in SIG:
        with local(r=pi/2):
            poly_y([(-d/2,b-.21),(0,b+h-.23),(d/2,b-.21)],w/2*l,.326,'old')
            ring(0,w/2*l+.213*l,b+.38*h,.476,.094,'brick',20)
    beam((-w/2-.43,0,b+h),(w/2+.43,0,b+h),.161,'brick',7)
def roma_window(x,y,b,w,h,m='old'):
    a=w*.5;s=b+h-a
    poly_y(apath(x,s,a,a,b,9),y,.062,'black')
    trim(apath(x,s,a+.061,a+.061,b,9),y-.033,.106,m,7)
    box(x,y-.035,b-.18,w+.371,.281,.184,'trim',.024)
    box(x,y-.081,b,w*.113,.094,h,'wood')
    for u in (.355,.691):box(x,y-.081,b+u*h,w,.093,.082,'wood')
def basilica_body(x1,x2):
    # Round-arched bays, altar processional aisle and open roof trusses
    w=x2-x1
    n=max(1,round(w/4.242))
    dx=w/n
    with local(x=(x1+x2)*.5):
        box(0,0,-.18,w,25.64,.372,'floor')
        for l in SIG:
            box(0,l*12.508,0,w,.797,10.641,'old')
            box(0,l*3.971,.192,w,.255,.01,'brick')
            box(0,l*4.244,.193,w,.132,.01,'trim')
            with local(r=pi if l>0 else 0):
                for a1 in (9.533,16.877,18.1):
                    box(0,-6.827,a1,w,1.011,.253,'brick')
                for i in range(n):
                    x=(i+.5)*dx-w/2
                    with local(x,-6.727,0):
                        a=dx*.417
                        for k in SIG:
                            p=k*dx*.5
                            if k>0 and i<n-1:continue
                            lathe(p,0,[(.195,.631),(.361,.617),(.408,.512),(.607,.52),(.778,.421),(6.972,.386),(7.062,.447),(7.416,.583),(7.462,.642)],'in',14,sm=True)
                            box(p,0,7.414,1.26,1.21,.236,'trim',.067)
                        for side in SIG:box(side*(dx*.25+a*.5),0,7.638,dx*.5-a,.856,2.446,'old')
                        spandrel(0,0,7.652,a,a,10.055,.861,'old',12)
                        for j in SIG:
                            trim(arch(0,7.644,a+.085,a+.085,13),j*.431,.108,'brick',7)
                            trim(arch(0,7.644,a+.211,a+.211,13),j*.436,.066,'trim',7)
                        holewall(dx,10.052,18.572,1.45,12.645,15.432,.74,.865,'old')
                        pane(0,0,12.647,15.44,.748,.753,'clear',1)
                        for j in SIG:
                            trim(apath(0,15.432,.789,.789,12.64,10),j*.44,.094,'trim',8)
                        for z in (13.337,14.16,14.977):box(0,-.217,z,1.514,.088,.084,'wood')
                        box(0,-.215,12.65,.098,.085,3.518,'wood')
                        box(-dx*.386,-.491,10.797,.325,.28,6.381,'trim')
                        with local(y=.462):
                            ring(0,0,11.324,.743,.063,'brick',18)
                            ring(0,0,11.324,.447,.052,'brass',18)
                            box(0,0,10.831,.066,.106,1.03,'brass')
                            box(0,0,11.387,.729,.091,.067,'brass')
                    roma_window(x,-12.968,5.851,1.173,2.93,'old')
                    box(x-dx*.437,-12.924,.342,.425,.321,10.25,'trim')
                old_slope(-w*.5,w*.5,0,-13.25,10.553,-6.88,13.062)
        for i in range(n):
            x=i*dx-w/2
            box(x,0,18.119,.302,13.659,.368,'oak')
            box(x,0,18.383,.261,.331,5.797,'wood')
            for k in SIG:
                beam((x,6.8*k,18.33),(x,0,24.19),(.304,.263),'oak')
                beam((x,4.311*k,18.298),(x,0,21.872),(.211,.196),'wood')
        old_gable(w,14.324,18.497,5.967)
def basilica_outer(x1,x2):
    w=x2-x1
    with local(x=(x1+x2)*.5):
        for l in SIG:
            with local(r=pi if l>0 else 0):
                box(0,-15.32,.026,w,6.002,7.09,'old')
                n=max(1,round(w/4.13))
                for i in range(n):
                    x=(i+.5)*w/n-w/2
                    roma_window(x,-18.378,3.14,1.454,2.68,'old')
                    box(x-w*.49/n,-18.373,.28,.497,.471,6.913,'trim')
                old_slope(-w*.5,w*.5,0,-18.946,7.133,-12.643,9.904)
                for z in [.399,6.311]:
                    box(0,-18.272,z,w,.477,.18,'brick')
def basilica_end(east):
    # orientation: apse towards local east
    m='old'
    with local(r=pi/2):
        box(0,0,-.14,36.831,11.967,18.669,m)
        old_gable(36.822,12.078,18.532,5.838)
        for j in SIG:
            for i in range(-4,5):
                roma_window(i*3.86,-6.024,12.111,1.227,3.26,'old')
                box(i*3.86+1.62,-6.062,1,.48,.421,16.883,'trim')
            for y in(-5.761,5.761):box(0,y,17.465,36.89,.993,.419,'brick')
            with local(j*18.511,0,r=j*pi/2):
                for i in (-1,0,1):
                    roma_window(3.026*i,0,11.972,1.235,3.765,'old')
                trim(apath(0,4.013,1.918,1.918,0),-.064,.317,'trim',8)
                poly_y(apath(0,4.013,1.815,1.815,0),-.019,.11,'oak')
    # the semicircular apse and radial conch
    vs=[off((5.811,0),-pi/2+i*pi/14,6.698) for i in range(15)]
    poly_z(vs,-.144,11.928,m)
    for i,(a,b) in enumerate(range2(vs)):
        with local(*mp(a,b,.5),r=angle(a,b)):
            if i%2==1:roma_window(0,-.027,6.478,1.015,3.801,'trim')
            box((dist(a,b))/2,0,.131,.213,.24,11.476,'trim')
            box(0,0,10.917,dist(a,b)+.03,.454,.213,'brick')
        roof_triangle(v2(off(a,angle((5.811,0),a),.329),11.861),v2(off(b,angle((5.811,0),b),.329),11.861),(5.811,0,15.76),'tile',False)
    box(0,0,18.44,9.87,11.976,5.969,'old')
    col(0,0,23.51,2.512,3.296,'old',8,rot=pi/8)
    for j in range(8):
        with local(r=pi/4*j):
            roma_window(0,-2.354,24.673,.695,1.644,'trim')
    col(0,0,26.78,2.82,3.447,'lead2',8,.07,pi/8)
    roman_cross(0,0,30.18,2.067)
    if not east:
        for j in SIG:
            with local(5.96,j*9.88):
                box(0,0,0,4.137,4.137,19.412,m)
                col(0,0,19.3,2.621,6.526,m,8,rot=pi/8)
                for z in [14.118,19.633,25.528]:
                    col(0,0,z,2.79,.317,'brick',8,rot=pi/8)
                for k in range(8):
                    with local(r=k*pi/4):
                        roma_window(0,-2.452,21.155,.957,3.562,'trim')
                lathe(0,0,[(25.81,2.92),(26.379,2.825),(28.237,1.722),(29.429,.876),(29.964,.106)],'lead2',8,pi/8)
                roman_cross(0,0,30,2.416)
def atrium():
    box(0,0,-.136,31.45,33.54,.233,'plaza')
    for l in SIG:
        with local(r=pi if l>0 else 0):
            box(0,-16.44,0,31.927,.548,5.93,'old')
            old_slope(-16.078,16.078,0,-16.832,6.07,-12.312,5.299)
            for j in range(9):
                x=(j-4)*3.889
                col(x,-12.964,0,.357,4.952,'trim',9)
                box(x,-12.964,4.619,.838,.838,.417,'old')
                if j<8:trim(arch(x+1.945,3.197,1.942,1.852,8),-12.964,(.244,.506),'old')
            box(-15.81,-8.87,0,.822,14.728,6.09,'old')
    with local(-15.65,0,r=pi/2):
        holewall(7.63,0,9.716,4.772,0,4.717,2.386,4.641,'old')
        for l in SIG:mold(0,l*2.332,4.717,2.386,2.386,.218,.209,'trim',2)
        old_gable(7.631,4.641,9.713,2.774)
def olds():
    k='01/罗马时期'
    part(k,'市墙与地暖 · 环境示意',scenery_roman,life=(313,550))
    part(k,'柱廊街 · 环境示意',road_fragment,life=(313,550))
    part('01/墨洛温时期','十字形洗礼堂 · 八角洗礼池',baptistery,(),(149.486,0),0,(550,873))
    part('01/墨洛温时期','早期遗存 · 平面示意',merovingian,life=(550,873))
    k='01/旧主教座堂'
    w=33.15;e=103.644;split=78.774
    for i,j,end in [(w,split,1360),(split,e,1248)]:
        part(k,'旧堂 · 三廊核心',basilica_body,(i,j),life=(873,end))
        part(k,'旧堂 · 增筑外侧廊',basilica_outer,(i,j),life=(1050,end))
    part(k,'旧堂 · 西后殿与双钟塔',basilica_end,(False,),(w,0),pi,(873,1360))
    part(k,'旧堂 · 东后殿',basilica_end,(True,),(e,0),0,(873,1248))
    part(k,'旧堂 · 西庭柱廊',atrium,(),(9.545,0),0,(873,1360))
    part(k,'旧堂 · 东庭柱廊',atrium,(),(128.006,0),pi,(1050,1248))
    part(k,'火灾后 · 西段临时封墙',oldclosure,(),(split,0),pi/2,(1248,1360))
def oldclosure():
    box(0,0,0,36.728,.53,7.319,'wood')
    box(0,0,7.113,24.941,.53,3.637,'old')
    box(0,0,10.666,13.913,.53,7.802,'old')
    for i in range(-7,8):box(i*2.374,-.281,0,.174,.169,7.287,'oak')
    poly_y([(-7.163,18.415),(7.163,18.415),(0,24.323)],0,.63,'old')
# 北横厅。四跨拱顶在 1943 年 6 月 29 日空袭后毁损。
# 存留的横拱、墙上圆孔与三拱廊层临时天花按历史照片及管风琴工坊记载推演。
# 横拱的轮廓采用与四分拱内侧相同的起拱点、曲率与最高点。
def wartime_transverse():
    spr=31.764
    delta=43.19-spr
    f=(M/delta)**2
    def z(x):
        u=1-abs(x)/M
        return spr+delta*sqrt(max(0.,u*(1.+f-f*u)))
    # Both upper flanks are pierced independently, with a sandstone surround.
    dx=5.704;r=1.008;zc=42.57;H=45.106
    for sign in SIG:
        xs=sorted(set([M*(1-cos(i*pi/2/48)) for i in range(49)]+[M,M-.02,M-.005,0,dx-r,dx+r]+[dx+r*cos(i*pi/26) for i in range(27)]))
        xs=[x for i,x in enumerate(xs) if not i or x-xs[i-1]>.00025]
        for a,b in range2(xs):
            if abs(.5*(a+b)-dx)<r:
                va=sqrt(max(0.,r*r-(a-dx)**2));vb=sqrt(max(0.,r*r-(b-dx)**2))
                ranges=[(z(a),z(b),zc-va,zc-vb),(zc+va,zc+vb,H,H)]
            else:ranges=[(z(a),z(b),H,H)]
            for x0,x1,x2,x3 in ranges:
                poly_y([(sign*a,x0),(sign*b,x1),(sign*b,x3),(sign*a,x2)],0,.694,'ash')
        for q in SIG:
            ring(dx*sign,q*.346,zc,r+.076,.086,'in',32,5)
        a=[(sign*x,0,z(x)-.037) for x in xs]
        sweep(a,(.325,.55),'in',8,up=(0,1,0))
        sweep([(x,y,h-.211) for x,y,h in a],.148,'trim',7,up=(0,1,0))
        # Sawn-off fragments are small; the diagonal ribs are absent.
        for j in range(4,19,3):
            t=.5*(1+sin(j*3.747));x=M-j*.116
            for s0 in SIG:
                beam((sign*x,0,z(x)),(sign*(x-.219),s0*(.513+.488*t),z(x)+.24+.318*t),(.298,.22),'in')
def wartime_ceiling():
    w=2*M;d=YG[-1]-M
    # Triforium, above the gallery organ rather than the roof pitch.
    top=25.82
    # Long panels and cross bracing represent temporary construction, not a surveyed joinery schedule.
    box(0,d*.5,top-.106,w+.12,d,.106,'in')
    n=40
    for i in range(n):
        x=(i+.5-n/2)*w/n
        box(x,d*.5,top-.186,w/n-.009,d,.088,'wood' if i%6==2 else 'old')
    for j,(a,b) in enumerate(range2(YG)):
        for k in range(4):
            y=a-M+(b-a)*k/4.
            box(0,y,top-.345,w+.113,.14 if k else .32,.199,'oak')
            if not k:
                box(0,y,top-.571,w+.05,.302,.285,'wood')
                for l in SIG:
                    box(l*(M-.931),y,top-.626,.341,.362,.164,'oak')
    box(0,d-.13,top-.527,w,.257,.427,'oak')
    for i in range(-3,4):
        box(i*1.96,d/2,top-.228,.083,d,.063,'oak')
def wartime_layers(k):
    for j,y in enumerate(YG[1:-1]):
        part(k,'1943 · 北横厅幸存横拱 %02d'%(j+1),wartime_transverse,(),(X,y),0,(1943,1956),2)
    part(k,'1948 · 北横厅临时天花',wartime_ceiling,(),(X,M),0,(1948,1956),2)
    for j,y in enumerate((10.494,18.774,26.178,32.718)):
        part(k,'1943 · 北横厅落石 %02d'%(j+1),rubble,(10,6,1.644+.377*sin(j),83+j),(X+.774*sin(2*j),y),.06*j,(1943,1948),2)
def wartime_cameras():
    # History-only views. No animation, external handler or viewport selection is required.
    camera('K1  ·  向北对照 1939 至 1956',(78.647,-4.861,2.328),(79.115,22.529,16.726),18.922,.036)
    camera('K2  ·  1943 北横厅幸存横拱',(77.62,12.643,17.536),(79.083,27.776,39.627),19.515,.018)
    camera('K3  ·  1948 临时顶与管风琴',(75.473,-.381,10.736),(84.138,19.182,18.916),25.174)
    camera('K4  ·  1322 至 1863 回望临时隔墙',(102.278,.096,3.007),(86.599,.144,17.788),14.619,.081)
    camera('K5  ·  1322 至 1889 轴线小堂',(131.826,-1.416,2.693),(139.416,0,2.443),24.177)
    camera('K6  ·  1380 至 1863 隔墙上部壁画',(104.687,.831,32.143),(87.055,0,34.887),26.461,.004)
# 建造现场。对可见的历史差别单独建模。脚手、工棚和临时顶的构造为解释性复原。
def scaffold(w,h,modern=False,d=1.61,floor0=0,wide=False):
    a='seam' if modern else 'wood'
    b='iron' if modern else 'oak'
    t=.057 if modern else .098
    n=ceil(w/(2.665 if modern else 3.224));l=ceil(h/(2.162 if modern else 3.126))
    dx=w/n;dz=h/l
    for j in range(n+1):
        x=-.5*w+j*dx
        for y in (-d/2,d/2):
            box(x,y,-.12,.363,.435,.19,'iron' if modern else 'oak',.018)
            col(x,y,.025,t,h+.77,a,6)
        for i in range(1,l+1):
            z=i*dz
            box(x,0,z-.207,1.5*t,d+.47,t*1.44,b)
            if not modern:
                for y in (-d*.5,d*.5):col(x,y,z-.209,.153,.148,'rope',7)
            if j<n and (j%3==0 or j==n-1 or wide):
                for s in (SIG if wide else [-1]):
                    beam((x,s*(d*.5+t),z-(dz if (i+j)%2==0 else 0)),(x+dx,s*(d*.5+t),z-(dz if (i+j)%2==1 else 0)),.71*t,a,5)
    for i in range(1,l+1):
        z=i*dz
        for s in SIG:
            box(0,s*d*.5,z-.118,w+.29,t*1.24,t*1.2,a)
        if modern or i==l or i>floor0 and i%3==0:
            for j in range(4):box(0,(j-1.5)*d/4,z-.052,w+.243,d*.242,.068,'wood' if not modern else 'lead2')
            for q in [.436,.837]:box(0,-d*.5,z+q,w+.34,t,t,a)
            if modern:box(0,-d*.52,z+.02,w,.07,.18,'red' if i%2 else 'cream')
        else:
            box(0,0,z-.078,w+.231,.674,.079,'wood')
    for i in range(0,l):
        x=-w*.5+dx*(n-.5 if i%2 else .5)
        for side in SIG:beam((x+side*.246,-d*.43,i*dz),(x+side*.246,d*.43,(i+1)*dz),.056,b,6)
        for j in range(1,10):
            box(x,d*.86*(j*.1-.5),i*dz+j*dz/10,.582,.08,.071,'seam' if modern else 'trim')
def beamframe(w,d,h,span=3.3):
    for j in SIG:
        for x in np.linspace(-w/2,w/2,ceil(w/span)+1):box(x,d*.5*j,0,.189,.163,h,'oak')
        box(0,d*.5*j,h-.17,w,.23,.21,'oak')
        box(0,d*.5*j,.033,w,.23,.18,'oak')
        for x in np.linspace(-w/2,w/2,ceil(w/span)+1):
            for l in SIG:
                if abs(x+l*1.15)<w/2:beam((x,d*.5*j,h-1.15),(x+l*1.15,d*.5*j,h-.16),(.111,.128),'wood')
    for j in SIG:
        box(j*w*.5,0,h-.179,.23,d,.2,'oak')
def stone_yard(w,style=0):
    # Tools, timber, workbenches, stone banks
    rand=random.Random(417)
    if style!=2:
        with local(-w*.5+5.036,0,0):
            beamframe(9.185,4.15,3.655,3.21)
            for l in SIG:old_slope(-4.973,4.966,0,2.687*l,3.628,0,5.31,'tile' if style else 'wood')
            for i in range(21):
                box(-4.373+i*.436,2.122,.12,.397,.088,3.51,'wood')
            for i in range(3):
                with local((i-1)*2.97,-.54,0):
                    for s in SIG:
                        for k in SIG:box(s*.68,k*.383,.06,.13,.13,.856,'oak')
                    box(0,0,.883,2.023,1.05,.163,'wood')
                    col(0,0,1.046,.464,.333,'clean',8)
                    col(0,0,1.38,.363,.191,'trim',8)
                    beam((.65,-.29,1.083),(.936,.184,1.089),.047,'oak')
                    beam((.796,.265,1.119),(1.052,.122,1.119),(.117,.153),'iron')
    for i in range(3):
        y=-2.3+1.791*i
        count=round((w-(10 if style!=2 else 0))/1.71)
        for x in range(count):
            dx=w*.5-.953-x*1.664
            k=rand.randint(1,4)
            for j in range(k):
                with local(dx,y,.473*j,rand.uniform(-.04,.04)):
                    box(0,0,0,1.504,1.234,.472,rand.choice(['clean','trim','ash']),.029)
            if rand.random()<.38:
                col(dx,y,k*.473,.463,.345,'trim',8)
                col(dx,y,k*.473+.345,.529,.094,'clean',8)
    for i in range(11):box(1.825,3.587+i%4*.256,i//4*.193,7.773,.223,.192,'wood' if i%2 else 'oak')
def pilefoundation(w,d,height):
    for j in range(4):
        box(0,0,-.269+j*height*.25,w-j*.49,d-j*.49,height*.255,'ash' if j%2 else 'dark',.072)
    for i in SIG:
        for j in SIG:
            col(i*(w/2-3.1),j*(d/2-3.1),height-.28,2.978,.657,'trim',8,rot=.3927)
            col(i*(w/2-3.1),j*(d/2-3.1),height+.362,2.47,.563,'ash',8,rot=.3927)
def early_choir():
    for row,r in ((APSE,1.541),(AMB,1.895)):
        for p in row:col(*p,0,r,.833,'ash',10,rot=.1)
        for a,b in range2(row):slab(a,b,.018,1.846,.597,'trim')
        for l in SIG:
            y=l*abs(row[0][1])
            slab((XC[9],y),(XC[-1],y),0,1.962,.687,'ash')
            for x in XC[9:-1]:
                col(x,y,.66,1.446,.529,'trim',8)
                col(x,y,1.176,1.242,.582,'ash',8)
    for i in range(7):
        p=capplan(i)
        for a,b in range2(p):slab(a,b,.073,1.182,.506,'ash')
        for a in p[1:4]:col(*a,.494,1.137,.934,'trim',8)
    for l in SIG:slab((XC[9],l*W),(XC[-1],l*W),0,1.265,.83,'ash')
def shelter(w,d,b,h,kind='wood',slope=False):
    # open temporary roof on timber principals
    for l in SIG:
        old_slope(-w/2-.065,w/2+.065,0,l*d*.5,b,0,b+h,kind)
    box(0,0,b+h-.23,w,.327,.27,'oak')
    n=ceil(w/4.24)
    for i in range(n+1):
        x=(i/n-.5)*w
        box(x,0,b-.314,.216,d,.225,'wood')
        box(x,0,b-.257,.228,.261,h-.063,'wood')
        for l in SIG:
            beam((x,l*d*.483,b-.143),(x,0,b+h-.218),(.223,.235),'oak')
            beam((x,l*d*.321,b-.241),(x,0,b+h*.627),(.141,.157),'wood')
            if slope:box(x,l*(d*.5-.189),b-2.013,.256,.256,1.739,'oak')
def tympanum(d,b,h,kind='wood'):
    poly_y([(-d/2,b-.354),(d*.5,b-.354),(0,b+h-.169)],0,.285,kind)
    for x in np.linspace(-d*.49,d*.49,13):
        box(x,-.198,b-.363,.121,.13,h*(1-abs(2*x/d))+.174,'oak')
def close_choir(upper):
    if upper:
        box(0,0,20.029,14.97,.896,25.383,'old')
        for j in SIG:
            box(6.461*j,-.515,20.01,.627,.54,25.382,'ash')
            with local(3.38*j,-.472,0):
                niche(0,0,25.987,3.043,13.99,'ash',.071,'dark')
                for i in range(6):box(0,-.107,26.92+i*1.66,3.151,.119,.128,'wood')
        tympanum(14.802,45.26,15.83)
        box(0,-.565,44.98,14.99,.264,.446,'wood')
    else:
        box(0,0,0,14.953,.884,20.073,'old')
        for l in SIG:box(l*6.38,-.518,.03,.696,.533,19.98,'ash')
        with local(y=-.522):
            niche(0,0,.143,5.167,7.436,'trim',.118,'oak',2)
            for k in range(2):
                box((k-.5)*2.082,-.122,0,1.942,.196,4.822,'wood')
                for h in [.836,3.973]:box((k-.5)*2.082,-.228,h,1.87,.174,.147,'iron')
def tempwall(w,h,plank=False,lites=1):
    box(0,0,.017,w,.636,h,'wood' if plank else 'old')
    groups=max(1,round(w/4))
    for i in range(groups+1):
        xx=(i/groups-.5)*w
        box(xx,-.333,0,.174,.15,h,'oak' if plank else 'ash')
        if i<groups and lites:
            x=xx+w/groups*.5
            if plank:box(x,-.388,.66*h,1.034,.128,1.617,'dark')
            else:
                niche(x,-.359,.357*h,min(2.414,w/groups*.619),.564*h,'ash',.074,'dark')
                box(x,-.466,.363*h,.151,.139,.411*h,'edge')
                for j in range(4):
                    box(x,-.463,h*(.451+j*.072),min(2.401,w/groups*.608),.083,.098,'oak')
    box(0,-.32,h-.264,w,.224,.286,'wood')
def arch_center(w,high=19):
    # arch centering, including radial lagging and the supporting cap
    rise=6.11
    z=high-rise
    ps=arch(0,z,w/2-.473,rise,20)
    for s in SIG:
        trim(ps,s*.55,(.137,.212),'oak',5)
        box(0,s*.55,z-.254,w-.78,.195,.218,'oak')
        for j in range(1,len(ps)-1,3):
            a,b=ps[j];beam((a,s*.55,b),(a*.45,s*.55,z-.136),(.105,.132),'wood')
        for x in (-w*.358,0,w*.358):
            box(x,s*.55,0,.218,.23,z-.21,'wood')
        for i in range(4):
            for l in SIG:beam((0,s*.55,i*3.257),(l*w*.361,s*.55,(i+1)*3.257),(.102,.118),'oak')
    for a,b in range2(ps):
        beam((a[0],0,a[1]),(b[0],0,b[1]),(.12,1.32),'wood')
        box(a[0],0,a[1],.079,1.336,.1,'wood')
def sacristy(w,d,s):
    # low northern annex, approximate volume of Sacrament chapel and later annexe
    h=10.81 if s==0 else 8.77
    m='ash' if s==0 else 'soot'
    box(0,0,-.202,w,d,h+.21,m,.108)
    for j,sz in enumerate([w,d,w,d]):
        dp=(d if j%2==0 else w)
        with local(r=j*pi*.5):
            n=round(sz/(4.841 if not s else 3.753))
            y=-dp*.5
            for z0 in (.192,1.734,h-.859):
                cornice(0,y,z0,sz,.726,.391,'edge',0)
            for i in range(n):
                x=(i/n-.5+.5/n)*sz
                a=.289*sz/n
                sp=h-3.44
                rise=1.885 if not s else 1.402
                with local(x,y-.056,0):
                    window(0,0,2.329,sp,a,rise,2,'edge','rose',.081,True,1)
                    mold(0,-.181,sp,a,rise,2.302,.106,'edge',2)
                    gable(0,-.221,sp+.487,2*a+.824,2.87,'edge',1,False)
                    for l in SIG:col(l*(a+.387),-.22,2.146,.159,h-2.592,'trim',8)
            box(-sz*.5,y,.075,1.52,1.618,h+.095,m,.093)
            pin(-sz*.5,y,h,.83,6.368,'edge',4,2)
    a=w*.5+.416;b=d*.5+.48;v=6.342 if not s else 5.38
    top=[(-a*.39,-.12,h+v),(a*.39,-.12,h+v),(a*.39,.12,h+v),(-a*.39,.12,h+v)]
    bottom=[(-a,-b,h),(a,-b,h),(a,b,h),(-a,b,h)]
    stack([bottom,top],'lead')
    for i in range(4):
        j=(i+1)%4
        beam(bottom[i],top[i],.116,'seam')
        for t in np.linspace(.08,.92,14):
            beam(mp(bottom[i],bottom[j],t),mp(top[i],top[j],t),.041,'seam')
        for t in [.281,.5,.719]:
            p=mp(mp(bottom[i],bottom[j],t),mp(top[i],top[j],t),.298)
            with local(*p,i*pi/2):rooflight(0,0,0,.361)
    box(0,0,h+v-.047,a*.8,.397,.157,'seam')
    if s==0:
        lathe(0,0,[(h+v-.06,.747),(h+v+1.541,.627),(h+v+1.562,.873),(h+v+4.021,.048)],'lead2',8)
        flower(0,0,h+v+3.886,1.396,'gold')
def hoist_house():
    # 9.70 m diagonal oak base. The bearing is inside the tower; hood, pivot and boom are separate.
    h0=51.48;h1=56.312;h2=61.528
    for j in range(4):
        with local(r=j*pi/2):
            box(0,-4.607,h0,9.694,.482,.497,'oak',.036)
            beam((-4.607,-4.607,h0),(-2.236,-2.236,h2),(.437,.446),'wood')
            beam((-4.607,-4.607,h0),(2.236,-2.236,h2),(.215,.247),'wood')
            beam((4.607,-4.607,h0),(-2.236,-2.236,h2),(.215,.247),'wood')
            box(0,-3.44,h1,7.233,.449,.321,'wood')
            box(0,-2.196,h2-.286,4.794,.352,.411,'wood')
            for f in np.linspace(-1,1,9):
                beam((3.436*f,-3.452,h1),(2.23*f,-2.28,h2),(.188,.181),'oak')
            p=[(-3.661,-3.661,h1+.308),(3.661,-3.661,h1+.308),(2.516,-2.516,h2+.023),(-2.516,-2.516,h2+.023)]
            poly3(p,'lead2')
            for u in np.linspace(0,1,16):
                beam(mp(p[0],p[1],u),mp(p[3],p[2],u),.051,'seam',5)
            for a in np.linspace(.03,.96,14):
                beam(mp(p[0],p[3],a),mp(p[1],p[2],a),.042,'lead2',5)
            # second, shallow pent roof
            p=[(-2.683,-2.683,h2),(2.683,-2.683,h2),(1.046,-1.046,h2+1.102),(-1.046,-1.046,h2+1.102)]
            poly3(p,'lead')
            for u in np.linspace(0,1,13):beam(mp(p[0],p[1],u),mp(p[3],p[2],u),.039,'seam',5)
            for j0 in range(4):
                box((j0-1.5)*1.664,-3.565,h1+.412,.212,.24,1.163,'oak')
            box(0,-3.624,h1+1.48,6.991,.128,.136,'wood')
    col(0,0,h0-.053,.294,15.31,'oak',12,.501)
    for z in [h0+.053,h1+.285,h2+.078,h2+3.11,h2+4.922]:
        col(0,0,z,.528,.297,'iron',12)
    lathe(0,0,[(h2+.342,1.207),(h2+1.174,1.152),(h2+4.526,.757),(h2+5.021,.753),(h2+5.637,.137)],'lead2',10,r=pi/10)
    for u,v in circle(10,pi/10):
        beam((u*1.13,v*1.13,h2+1.203),(u*.755,v*.755,h2+5.078),.059,'seam')
    ball(0,0,h2+5.625,.191,'brass')
def hoist_arm(last):
    # three-timber jib, sheaves, anchored backstays and hoist rope
    nose=12.12 if last else 13.971
    rise=5.09 if last else 5.571
    z0=64.848
    toe=(nose,0,z0+rise)
    for j in SIG:
        beam((-.682,j*.517,z0),(nose,j*.174,z0+rise),(.307,.325),'oak',r2=.74)
        beam((.385,j*.612,z0-2.641),(nose*.568,j*.316,z0+rise*.568),(.311,.285),'wood',r2=.825)
        beam((-4.941,j*.484,z0-2.149),(.052,j*.648,z0-1.301),(.246,.281),'oak')
        beam((-4.885,j*.517,z0-2.161),(-.171,j*.651,z0),(.242,.261),'wood')
        beam((-4.623,j*.487,z0-2.221),(-.821,j*.649,z0-3.773),(.189,.225),'wood')
        beam((-4.636,j*.549,z0-2.172),(-4.493,j*.55,z0-3.658),(.221,.264),'wood')
        beam((-4.547,j*.513,z0-3.655),(-.867,j*.658,z0-3.636),(.217,.207),'oak')
        for t in [.15,.34,.51,.575,.791,.941]:
            x=nose*t;z=z0+rise*t
            with local(x,j*(.522-.341*t),z,ry=-atan2(rise,nose)):
                box(0,0,-.181,.157,.342,.375,'iron')
    beam((-.432,0,z0-.086),(nose*.867,0,z0+rise*.867-.104),(.24,.26),'wood')
    beam((-3.82,0,z0-2.34),(-.684,0,z0-2.981),(.436,.36),'wood')
    for f in (.184,.327,.456):
        beam((nose*f,0,z0+rise*f),(nose*f,0,z0+rise*f-(1-f/.574)*2.594),(.175,.197),'oak')
    for z in (z0-.613,z0-2.743):
        col(0,0,z,.956 if z>63 else 1.225,.113,'iron',12)
    beam((-4.35,0,z0-2.461),(.08,0,z0+1.292),.058,'rope')
    beam((-.33,0,z0+.661),(nose,0,z0+rise+.232),.048,'rope')
    for p in ((nose,0,z0+rise),(.013,0,z0+.57),(-4.281,0,z0-2.281)):
        with local(*p,rx=pi/2):
            col(0,0,-.159,.283,.318,'wood',16)
            col(0,0,-.327,.076,.654,'iron',10)
            orbit(0,0,0,.296,.043,'rope',24)
    if last:
        for j in SIG:
            beam((nose-.134,j*.1,z0+rise+.08),(nose-.65,j*.1,57.678),.043,'rope')
            beam((nose-.66,j*.113,57.677),(nose-2.321,j*.561,56.784),.053,'rope')
        box(nose-1.963,0,56.167,1.47,1.255,.839,'clean',.073)
    else:
        beam((nose,0,z0+rise-.186),(nose-.09,0,z0+rise-1.23),.056,'rope')
        trim([(nose-.087,z0+rise-1.215),(nose-.199,z0+rise-1.431),(nose-.105,z0+rise-1.595),(nose+.097,z0+rise-1.594),(nose+.15,z0+rise-1.413)],0,.074,'iron')
def flag1848():
    col(0,0,66.872,.069,4.862,'wood',10,.037)
    for i,m in enumerate(('gold','red','black')):
        for k in range(16):
            def p(j,v):
                return (j*.209,.271*sin(.621*j)+.083*cos(.499*j+v*.42),69.739+.546*(v+i)-.27*sin(j*.189))
            poly3([p(k,0),p(k+1,0),p(k+1,1),p(k,1)],m)
def stows():
    for j in range(7):
        for i in range(3):
            with local(1.581*(j-3),(i-1)*1.764,0,r=.041*(j%3)):
                for n in range(1+int((i+j)%3==0)):
                    z=n*1.342
                    box(0,0,z,1.442,1.536,1.312,'wood',.034)
                    for l in SIG:
                        box(.58*l,0,z,.123,1.594,1.31,'oak')
                        box(0,.629*l,z,1.488,.152,1.31,'oak')
                        beam((-.571,l*.802,z+.171),(.604,l*.802,z+1.243),(.081,.159),'oak')
def tower_rig(w,h,z):
    for j in range(4):
        with local(0,0,z,j*pi/2):
            with local(y=-w*.5):scaffold(w,h,False,2.42,1,True)
            for zz in (0,h-.291):
                box(0,-w*.456,zz,w,.487,.272,'wood')
                for i in [-.441,-.216,0,.216,.441]:
                    box(i*w,-w*.421,zz,.261,.229*w,.364,'oak')
                    if not zz:beam((i*w,-w*.326,zz-3.82),(i*w,-w*.514,zz),(.271,.238),'wood')
def rubble(w,d,h,seed=1):
    rand=random.Random(402+seed)
    for i in range(round(12*w*d)):
        x=rand.uniform(-.5,.5);y=rand.uniform(-.5,.5)
        sz=rand.random()*.262+.067
        z=max(0,h*(1-4.643*(x*x+y*y))*(1-.233*rand.random())-.17)
        with local(x*w,y*d,z,rand.random()*tau,rx=rand.uniform(-.67,.614),ry=rand.uniform(-.55,.463)):
            box(0,0,0,sz*1.632,sz,sz*.641,rand.choice(['ash','trim','soot','in','brick','plaster','old']))
    for i in range(11):
        x=rand.uniform(-.312,.342)*w;y=rand.uniform(-.336,.311)*d
        beam((x,y,rand.random()*h),(x+rand.uniform(-2.4,2.4),y+rand.uniform(-2.2,2.3),.102),(.125,.17),'oak')
def works():
    pigment_set()
    part('02/中世纪临时墙','隔墙壁画 · 基督、彼得与保罗（推演）',mural,(),(87.057,0),pi/2,(1380,1863),2,.743,z=27.682)
    part('02/东部工地','1248 · 放线与基脚',early_choir,life=(1248,1265),seq=.205)
    part('02/东部工地','1248 · 南侧石匠棚',stone_yard,(20,0),(105.66,-31.56),.028,(1248,1322),2,.058)
    for l in SIG:
        k='02/东部工地'
        y=l*W
        part(k,'回廊西跨 · 侧墙',tempwall,(7.81,20.691),(90.504,y),0 if l<0 else pi,(1265,1848))
        part(k,'回廊西跨 · 临时铅皮',lowroof,(7.821,15.625),(90.5,l*15.213),0 if l<0 else pi,(1265,1848))
        part(k,'回廊西口 · 封墙',tempwall,(15.664,20.832),(86.6,l*15.211),-pi/2,(1265,1848))
        part(k,'回廊内口 · 防尘障',tempwall,(29.8,21.681,True,0),(101.48,l*M),0 if l>0 else pi,(1265,1322))
        part(k,'高唱诗班 · 木脚手',scaffold,(29.783,24.3,False,1.822),(101.48,l*5.126),0,(1265,1277))
        part(k,'高唱诗班 · 高层木脚手',scaffold,(29.783,40.177,False,1.822,0,True),(101.48,l*5.126),0,(1277,1322))
    for a,b in range2(APSE):
        axispart(k,'弧段 · 防尘障',tempwall,(21.3,True,0),a,b,(1265,1322))
        axispart(k,'弧段 · 拱胎',arch_center,(),a,b,(1265,1322))
    for x0,x1 in range2(XC[9:]):
        for l in SIG:
            axispart(k,'大拱廊 · 木拱胎',arch_center,(),(x0,l*M),(x1,l*M),(1265,1322))
    for l in SIG:
        part(k,'唱诗班 · 临时高墙',close_choir,(l>0,),(86.6,0),-pi/2,(1322,1863),2,.682)
    part('05/北侧附属建筑','中世纪祭衣间 · 体量示意',sacristy,(13.93,12.46,0),(102.961,29.33),0,1277,5)
    part('05/北侧附属建筑','北侧附楼 · 体量示意',sacristy,(14.0,15.8,1),(116.922,30.861),0,1906,5)
    k='02/南塔与起重机'
    part(k,'1360 · 南塔基础',pilefoundation,(23.717,22.428,1.212),(TX,-TY),0,(1360,1380))
    part(k,'彼得门旁 · 门架与滑轮',scaffold,(17.65,24.225,False,2.07),(1.254,-TY),-pi/2,(1380,1449))
    part(k,'56 米南塔之上 · 旋转木吊机座',hoist_house,(),(TX,-TY),pi/4,(1449,1868),2,.969)
    part(k,'旧吊臂 · 1816 年撤除',hoist_arm,(False,),(TX,-TY),-2.778,(1449,1816),2,.974)
    part(k,'1819 · 新木臂',hoist_arm,(False,),(TX,-TY),-2.637,(1819,1842),2,.941)
    part(k,'1842 · 再换吊臂与起吊石',hoist_arm,(True,),(TX,-TY),-2.872,(1842,1868),2,.112)
    part(k,'1848 · 黑红金三色旗',flag1848,(),(TX,-TY),-.427,(1848,1850),2,.552)
    part('02/中世纪西区','南侧石工棚',stone_yard,(19,0),(12.54,-38.29),.06,(1360,1525))
    for x0 in XC[3:9]:
        for y0 in (-M,-B):
            part('02/中世纪西区','南侧柱脚 · 先建段',pilefoundation,(3.622,3.683,1.092),(x0,y0),0,(1360,1449),2,.482,scale=(.384,.384,1))
    medieval_shelters()
    nineteenth()
    conservation()
    log('Historical works OK',len(PARTS))
def medieval_shelters():
    k='02/停工期 · 临时屋顶'
    part(k,'纵向长堂 · 临时屋顶',shelter,(62.65,14.951,15.141,4.277,'lead2',True),(55.251,0),0,(1525,1848),2,.8)
    part(k,'塔间 · 临时屋顶',shelter,(17.571,14.918,15.141,4.277,'lead2',True),(15.078,0),0,(1525,1868),2,.888)
    part(k,'西端 · 临时墙',tempwall,(14.948,15.217,False),(6.35,0),-pi/2,(1525,1868))
    part(k,'西端 · 临时山花',tympanum,(14.981,15.197,4.267),(6.35,0),-pi/2,(1525,1868))
    part(k,'北侧两跨 · 先期穹顶',lowroof,(16.939,15.61),(32.377,15.212),pi,(1525,1848),2,.759)
    for l in SIG:
        age=1449 if l<0 else 1525
        x1=23.9 if l<0 else 40.86
        h=15.146
        p=((x1+XC[7])*.5,l*15.221)
        part(k,unitsig(l)+'侧廊 · 低矮的临时顶',shelter,(rd(XC[7]-x1),15.812,h,3.842,'lead2',True),p,0,(age,1848),2,.829)
        for j in range(2,7):
            x0,x2=XC[j:j+2]
            w=rd(x2-x0)
            a=(x0,l*W);b=(x2,l*W)
            pt=mp(a,b,.5)
            if l>0 and j in (2,3):
                axispart(k,'已砌拱顶下 · 外墙',lower_window,('rose',0),b,a,(age,1848),2,.67)
            else:
                part(k,unitsig(l)+' · 临时封护侧墙',tempwall,(w,h),pt,0 if l<0 else pi,(age,1848),2,.721)
        part(k,unitsig(l)+'横厅 · 棚顶',shelter,(30.87,30.85,15.227,5.657,'lead2',True),(X,l*22.759),pi/2,(age,1848),2,.81)
        part(k,unitsig(l)+'横厅 · 木山花',tympanum,(30.773,15.177,5.688),(X,l*YEND),0 if l<0 else pi,(age,1848))
        for j in SIG:
            for y0,y1 in [(W,30.482),(30.482,YEND)]:
                part(k,'横厅临时侧墙',tempwall,(rd(y1-y0),15.233),(X+j*15.354,l*(y0+y1)*.5),j*pi/2,(age,1848))
    part(k,'北侧先期高拱 · 收边板',tempwall,(15.714,20.315,True),(40.86,15.25),pi/2,(1525,1848))
    for a,b in [(23.9,33.22),(33.22,40.86)]:axispart(k,'北侧先期高拱 · 大拱廊',arcade,(),(b,M),(a,M),(1525,1848),2,.542)
    part(k,'南侧先期 · 短檐',shelter,(39.724,14.924,15.175,3.867,'wood',True),(43.845,0),0,(1449,1525))
    part(k,'先建南廊 · 临时支架',scaffold,(40.197,15.027,False,1.828),(43.893,M),0,(1449,1525))
    part(k,'南横厅 · 临时支架',scaffold,(30.187,14.998,False,1.48),(X,-M),pi,(1449,1525))
    part('02/占领期','占领期间 · 堆栈示意',stows,(),(49.55,-3.28),0,(1796,1803),2,.51)
    part('02/占领期','占领期间 · 堆栈示意',stows,(),(51.688,5.426),.046,(1796,1803),2,.52)
    part('02/占领期','占领期间 · 木板封门',tempwall,(6.941,7.597,True,0),(79.23,-38.634),0,(1796,1803))
def nineteenth():
    k='02/续建 · 营造工坊'
    part(k,'1820 年代 · 东端脚手',scaffold,(12.318,33.84,False,2.167),(143.735,-7.36),1.281,(1824,1842))
    part(k,'重建工坊 · 石料场',stone_yard,(25.65,1),(44.58,-33.967),.0,(1824,1863))
    part(k,'1842 · 南侧廊施工木架',scaffold,(32.343,21.1,False,2.097,1,True),(47.15,-26.962),0,(1842,1848))
    part(k,'1842 · 南横厅脚手',scaffold,(20.877,15.823,False,2.26),(X,-40.857),0,(1842,1848))
    for i in range(2,7):
        a,b=XC[i:i+2]
        part(k,'侧廊 · 木拱胎',arch_center,(rd(b-a),),((a+b)*.5,-M),0,(1842,1848))
    k='02/1848 · 六百周年的临时顶'
    part(k,'三拱廊以上 · 中殿临时顶',shelter,(62.78,14.969,26.495,4.12,'lead2'),(55.27,0),0,(1848,1860),2,.953)
    for l in SIG:
        part(k,'三拱廊以上 · 横厅临时顶',shelter,(30.728,14.885,26.488,4.046,'lead2'),(X,l*22.779),pi/2,(1848,1860),2,.953)
        part(k,'横厅临时山花',tympanum,(14.941,26.526,4.099),(X,l*37.91),0 if l<0 else pi,(1848,1855))
    part(k,'中殿 · 塔间临时封板',tempwall,(15.24,26.543,True,0),(23.95,0),-pi/2,(1848,1860))
    part(k,'中殿 · 塔间临时山墙',tympanum,(15.23,26.57,4.056),(23.95,0),-pi/2,(1848,1860))
    part(k,'西段 · 短期木封顶',tempwall,(15.25,45.432,True,0),(23.95,0),-pi/2,(1860,1868))
    part(k,'西段 · 短期山墙',tympanum,(14.99,45.33,15.86),(23.95,0),-pi/2,(1860,1868))
    k='02/续建 · 高处工作台'
    for l in SIG:
        part(k,'三拱廊上 · 木架与走道',scaffold,(27.66,16.954,False,1.833,0,True),(54.071,l*9.05),0,(1855,1860),2,.691,z=24.633)
        part(k,'横厅临时山墙',tympanum,(14.819,45.325,15.861),(X,l*37.93),0 if l<0 else pi,(1860,1863))
        part(k,'翼部施工 · 高处工作台',scaffold,(20.691,23.49,False,1.886),(X-8.911,l*21.481),-pi/2,(1855,1860),2,.743,z=23.121)
    part(k,'西面 · 北塔砌筑',scaffold,(20.791,36.443,False,2.018,1,True),(1.428,15.973),-pi/2,(1863,1868))
    part(k,'南塔 · 断口外挑架',tower_rig,(23.422,25.728,40.312),(TX,-TY),0,(1868,1876),2,.728)
    part(k,'北塔 · 断口外挑架',tower_rig,(23.422,22.833,40.312),(TX,TY),0,(1868,1876),2,.728)
    for l in SIG:
        c=(TX,TY*l)
        part(k,unitsig(l)+'塔 · 八角层高架',tower_rig,(21.284,32.611,65.471),c,0,(1876,1880),2,.91)
        part(k,unitsig(l)+'塔 · 塔冠起步架',tower_rig,(17.482,17.347 if l<0 else 12.798,97.767),c,0,(1876,1880),2,.981)
def conservation():
    k='02/修复与文保'
    wartime_layers(k)
    part(k,'二十世纪初 · 唱诗班维修',scaffold,(8.155,38.451,False,1.652),(129.361,-24.128),.538,(1906,1924))
    for xy,shape in [((5.441,32.224),(7,5,1.384)),((X+2.391,43.286),(12,6,2.45)),((34.125,-32.128),(14,7,1.933)),((50.795,.801),(14,8,2.629)),((71.311,-19.185),(8,7,1.892)),((33.024,1.352),(8,5,1.476)),((71.712,27.511),(8,5,1.937))]:
        part(k,'1945 · 落石与瓦砾示意',rubble,shape,xy,.038,(1945,1956 if xy[0]<66 else 1948))
    part(k,'战后 · 支护北塔',scaffold,(6.272,19.53,False,1.56),(-.39,23.372),-pi/2,(1945,1948))
    part(k,'修复中殿拱顶 · 木平台',scaffold,(23.446,41.096,False,6.899,1,True),(43.506,.917),0,(1948,1956))
    part(k,'战后 · 临时隔护墙',tempwall,(14.946,45.343,True,0),(71.76,0),-pi/2,(1948,1956))
    part(k,'换石 · 北塔脚手',scaffold,(7.229,16.774,True,1.636),(-.846,25.787),-pi/2,(2000,2005))
    part(k,'工坊 · 南横厅西侧工作架',scaffold,(6.415,38.42,True,1.574),(60.834,-29.475),-pi/2,2026,18,.824)
# Dreikönigenschrein. 110 x 153 x 220 cm envelope. Decorative programme reinterpreted, never a scan.
def jewel(x,y,z,r,k=0):
    with local(x,y,z,rx=pi/2):
        col(0,0,0,r*1.24,r*.46,'filigree',10,r*1.16)
        col(0,0,r*.26,r,r*.616,('gem_red','gem_blue','gem_gr','relic')[k%4],8,r*.572)
        if r>.022:orbit(0,0,r*.401,r*1.076,r*.145,'amber',14)
def filigree(a,b,y,r,i=1):
    n=max(1,round(dist(a,b)/(r*3.54)))
    for j in range(n):
        x,z=mp(a,b,(j+.5)/n)
        if i and j%2==0:jewel(x,y,z,r,i+j//2)
        else:ball(x,y,z,r*.85,'relic',6)
def gold_bay(x,z,w,h,j,front=False):
    with local(x,0,z):
        a=w*.49;sh=h-a*1.12
        col(-.5*w,-.038,.012,.016,sh-.003,'amber',10)
        for l in SIG:
            x=l*a
            lathe(x,-.029,[(0,.027),(.026,.024),(.037,.013),(sh-.033,.013),(sh-.027,.022),(sh-.015,.027),(sh-.006,.024)],'filigree',10)
            for n in range(4):col(x,-.044,.054+n*(sh-.078)/4,.01,.019,'enamel',5)
        ar=arch(0,sh,a,a,12)
        trim(ar,-.032,.023,'filigree',8)
        trim(ar,-.052,.007,'relic',6)
        trim(arch(0,sh,a-.027,a-.027,12),-.031,.006,'enamel',6)
        for i in range(9):
            th=pi*(i+.5)/9
            ball(a*cos(th),-.054,sh+a*sin(th),.007,'relic',5)
        for l in SIG:
            jewel(l*a*.853,-.034,sh+a*.818,.0122,(j+l)%4)
        body=h*.794
        effigy(0,-.083,.028,body,'relic',j,1)
        ring(0,-.063,body*.937,.043,.008,'amber',16,5)
        if not front:
            box(0,-.045,.013,w*.284,.05,.032,'amber',.006)
            ring(0,-.004,body*.684,.082,.006,'filigree',16,5,1.24)
def gold_elevation(length,count,upper):
    h=.394 if upper else .367
    box(0,.008,0,length,.023,h,'brass')
    w=(length-.077)/count
    for i in range(count):
        gold_bay(w*(i-(count-1)/2),.012,w,h-.029,i+2*upper,False)
    for z in (0,h):
        box(0,-.026,z-.013,length,.052,.032,'filigree',.005)
        filigree((-length*.49,z),(length*.49,z),-.052,.0112,z>0)
    for l in SIG:
        with local(l*(length*.5-.023),-.024,0):
            box(0,0,0,.045,.057,h,'amber')
            filigree((0,0),(0,h),-.031,.011)
def shrine_head(face):
    box(0,-.024,.02,1.028,.052,.371,'brass')
    for i in range(3):gold_bay((i-1)*.322,.047,.321,.336,i+1,True)
    for i in (-1,1):
        for j in (-1,1):
            effigy(.321*i+j*.081,-.092,.066,.232,'relic',7+i+j,1)
    trapez=[(-.527,.394),(.527,.394),(.261,.691),(-.261,.691)]
    poly_y(trapez,-.038,.029,'amber')
    trim(trapez,-.054,.018,'relic',7,True)
    for a,b in cyc(trapez):filigree(a,b,-.074,.0111,3)
    for i in range(5):
        x=(i-2)*.138
        jewel(x,-.059,.534,.045 if i!=2 else .064,i+1)
        ring(x,-.074,.534,.059 if i!=2 else .079,.009,'filigree',16,5,1.211)
        for s in SIG:jewel(x,-.067,.524+s*.103,.013,2)
    p=[(-.255,.687),(.255,.687),(.255,1.109),(0,1.366),(-.255,1.109)]
    poly_y(p,-.017,.074,'brass')
    trim(p,-.059,.029,'filigree',7,True)
    for a,b in cyc(p):filigree(a,b,-.089,.012,1)
    p=[(x*.881,.692+(z-.69)*.906) for x,z in p]
    trim(p,-.064,.008,'relic',6,True)
    for a,b in cyc(p):filigree(a,b,-.071,.006,0)
    for j in range(3):
        effigy((j-1)*.127,-.098,.728,.369 if j==1 else .288,'relic',j+1 if face else j+2,1)
        ring((j-1)*.128,-.093,1.046 if j==1 else .978,.047,.009,'filigree',16)
    for j in range(3):
        a=(j-1)*pi*.356
        x=sin(a)*.144;z=1.003+cos(a)*.171
        ring(x,-.079,z,.063,.012,'amber',18,5)
        jewel(x,-.071,z,.03,3)
    for j in range(8):
        t=j/7
        x=.213+.207*t
        for l in SIG:
            z=.654-.218*t
            ball(x*l,-.063,z,.011,'relic',6)
            jewel(x*l*.927,-.064,z-.019,.008,j%3)
    filigree((-.5,.031),(.5,.031),-.109,.0122)
    filigree((-.455,.387),(.455,.387),-.092,.0114)
def shrine_cover(w,d,lo,hi,count,upper=False):
    f=atan2(hi-lo,d)
    b=hypot(hi-lo,d)
    with local(rx=f):
        box(0,b*.5,-.048,w,b,.047,'filigree',.009)
        for v in (.032,b-.032):
            box(0,v,-.011,w,.061,.021,'amber',.005)
            for k in range(round(w/.043)):
                x=-w*.5+.0215+k*.043
                ball(x,v,.003,.0082,'relic',5)
                if k%3==1:col(x,v,.011,.011,.011,'enamel',6,.006)
        for j in range(count):
            with local(w*((j+.5)/count-.5),b*.5,-.014,rx=-pi/2):
                r=w/count*.402
                with local(s=(1,1,.829 if upper else 1)):
                    box(0,.004,-r,r*2,.016,r*2,'brass')
                    ring(0,-.012,0,r,.007,'relic',16)
                    foils(0,-.022,0,r*.87,.008,4,'amber',pi/4,5)
                    jewel(0,-.022,0,r*.312,j+1)
                    for x,z in circle(4,pi/4):ball(x*r*1.14,-.026,z*r*1.14,.014,'relic',5)
def shrine(cut=False):
    n=6 if cut else 7;length=1.873 if cut else 2.188
    for z,w,d,h,m in [(0,length,1.086,.034,'amber'),(.033,length-.021,1.022,.026,'filigree'),(.053,length-.242,.873,.377,'brass'),(.416,length,.997,.025,'amber'),(.442,length-.252,.331,.691,'brass'),(.726,length,.581,.026,'amber'),(1.125,length,.588,.021,'amber')]:
        box(0,0,z,w,d,h,m,.005)
    for s in SIG:
        with local(r=pi if s>0 else 0):
            with local(0,-.438,.048):gold_elevation(length-.092,n,False)
            with local(0,-.188,.74):gold_elevation(length-.09,n,True)
            with local(0,-.53,.457):shrine_cover(length-.048,.327,.435,.727,n)
            with local(0,-.296,1.149):shrine_cover(length-.04,.301,1.141,1.411,n,True)
            with local(0,0,.042,r=-pi/2):
                with local(0,-length/2+.123,0):shrine_head(s>0)
    for i in range(n+1):
        x=(length-.204)*(i/n-.5)
        col(x,0,1.381,.033,.069,'amber',10)
        ball(x,0,1.47,.047,'relic',10)
        col(x,0,1.503,.015,.025,'filigree',8,.002)
    for j in SIG:
        for z,d in [(0.039,.504),(.73,.26),(1.147,.263)]:
            for t in range(65):ball((t/64-.5)*(length-.033),d*j,z,.009,'relic',5)
    box(0,0,1.39,length-.054,.051,.034,'filigree',.006)
def pedestal(modern=0):
    m='marble' if modern else 'old'
    d=1.673
    w=2.702
    if modern==2:
        for l in SIG:
            for s in SIG:
                box(l*1.039,s*.601,.05,.188,.202,1.811,'bronze',.016)
                for h in (.144,1.523):box(l*1.039,s*.601,h,.213,.234,.065,'brass',.014)
        for s in SIG:beam((-1.02,s*.615,.162),(1.02,s*.615,.162),(.104,.113),'bronze')
        box(0,0,1.72,w,d,.171,m,.017)
        top=1.891
    else:
        for z,wide,dep,th,mt in [(0,w,d,.128,m),(.128,w-.184,d-.156,.114,m),(.231,w-.288,d-.276,.84,m),(1.067,w-.147,d-.103,.082,m),(1.146,w,d,.082,'marble')]:
            box(0,0,z,wide,dep,th,mt,.02)
        top=1.228
    if modern:
        for j in SIG:
            for k in SIG:col(j*1.32,k*.796,top,.027,1.844,'brass',10)
        box(0,0,top+1.827,2.703,1.67,.148,'bronze',.015)
        for j in range(4):
            for k in range(3):col((j-1.5)*.663,(k-1)*.555,top+1.811,.049,.028,'light',10)
def carrying_chest():
    # conceptual pre-shrine container, no claim about the original relic carrier
    box(0,0,.022,1.427,.724,.58,'oak',.021)
    for i in range(3):
        x=(i-1)*.588
        box(x,0,0,.084,.762,.663,'brass',.011)
        for l in SIG:
            for j in range(4):ball(x,l*.39,j*.147+.1,.021,'amber',7)
    for j in SIG:
        with local(r=pi if j>0 else 0):
            box(0,-.389,.217,.381,.042,.043,'amber')
            box(0,-.387,.096,.051,.044,.351,'amber')
    for j in SIG:beam((-1.179,.333*j,.037),(1.179,.333*j,.037),.063,'wood')
def magi():
    k='01/三王圣物'
    part(k,'旧堂 · 圣物箱示意',carrying_chest,(),(57.8,0),0,(1164,1220),1,.684,z=1.426)
    part(k,'旧堂 · 石台示意',pedestal,(0,),(57.8,0),0,(1164,1322),1,.526,z=.199)
    part(k,'三王圣龛 · 旧堂',shrine,(),(57.8,0),0,(1220,1322),1,.9,z=1.426)
    k='16/三王圣龛'
    part(k,'轴线小堂 · 祭台',pedestal,(0,),(139.42,0),0,(1322,1889),16,.281)
    part(k,'1322 · 圣龛迁入东端小堂',shrine,(),(139.42,0),0,(1322,1794),16,.572,z=1.229)
    part(k,'东端小堂 · 缩短形态',shrine,(True,),(139.42,0),0,(1804,1864),16,.448,z=1.229)
    part(k,'1920 · 圣龛回堂 / 陈列位置示意',shrine,(True,),(139.42,0),0,(1920,1939),16,.529,z=1.229)
    part(k,'1920 · 祭台示意',pedestal,(0,),(139.42,0),0,(1920,1939),16,.19)
    part(k,'1948 · 高祭坛后方的展座',pedestal,(1,),(122.609,0),0,(1948,2004),16,.398,z=.492)
    part(k,'2004 · 允许从下方穿过的展座',pedestal,(2,),(122.609,0),0,2004,16,.391,z=.492)
    part(k,'1948 · 缩短的圣龛',shrine,(True,),(122.609,0),0,(1948,1961),16,.611,z=1.721)
    part(k,'1973 · 修复后的圣龛',shrine,(),(122.609,0),0,(1973,2004),16,.611,z=1.721)
    part(k,'三王圣龛 · 金银与珐琅',shrine,(),(122.609,0),0,2004,16,.611,z=2.384)
# Binnenchor | the choir proper, including 104 separated oak stalls and a cycle of fourteen figures.
def figure_color(h,j):
    # sculptural mass and polychrome robe
    with local(s=h):
        u=j%4
        robe=['red','lapis','verdigris','umber'][u]
        mantle=['lapis','umber','red','verdigris'][u]
        effigy(0,0,0,1.,robe,j,1)
        with local((j%5-2)*.011,-.008,.878,r=.083*(j%3-1)):
            ball(0,-.021,0,(.077,.076,.108),'skin',12)
            ball(0,-.091,-.01,(.012,.019,.022),'skin',7)
            for l in SIG:
                ball(.026*l,-.089,.014,(.014,.004,.006),'oak',6)
                ball(l*.069,-.002,.017,(.023,.038,.071),'redwood',7)
                for i in range(3):ball(l*(.073-i*.003),-.009,-.029-.029*i,(.029,.031,.038),'whiteoak',7)
            if j%3:ball(0,-.068,-.072,(.053,.031,.049),'whiteoak',8)
            else:
                col(0,0,.058,.095,.037,'amber',9,.108)
                for a,b in circle(8):col(.096*a,.096*b,.083,.018,.043,'gold',5,.002)
        # outside cape, edging and gilt ornaments
        band=[(-.129,.757),(-.049,.711),(.113,.631),(.095,.522),(.037,.459),(-.076,.297),(-.104,.181),(-.135,.194)]
        poly_y(band,-.114,.031,mantle)
        trim(band,-.141,.008,'gold',5,True)
        s=1 if j%2==0 else -1
        for side in SIG:
            k=side*s
            b0=(side*(.033 if k>0 else .119),-.15,.562 if k>0 else .67+j%3*.038)
            ball(*b0,(.031,.031,.042),'skin',8)
        if j%3==1:
            box(-.088*s,-.151,.571,.112,.034,.18,'brass',.01)
            box(-.088*s,-.169,.577,.082,.013,.148,'pale')
        if j%3==2:
            col(-.122*s,-.166,.011,.013,.948,'gold',7)
            beam((-.179*s,-.167,.91),(-.068*s,-.167,.91),.012,'gold',6)
        ring(0,.062,.884,.121,.009,'gold',24)
        for n in range(7):
            v=(n-3)/3
            x=v*.108
            sweep([(x*1.023,-.109,.245),(x*.934,-.125,.125+.031*cos(n)),(x,-.087,.026)],.005,'brass',4)
        for j0 in range(3):ball(.052-j0*.031,-.146,.631+j0*.014,.011,'gold',6)
def pillar_icon(j):
    lathe(0,0,[(4.971,.174),(5.07,.259),(5.119,.218),(5.456,.486),(5.497,.513),(5.553,.486),(5.571,.552),(5.62,.54)],'brass',8,pi/8)
    for i in range(7):
        f=-pi/2+(i-3)*.542
        leaf(.311*cos(f),.311*sin(f),5.11,.415,f,'gold')
    with local(0,-.067,5.657):
        figure_color(2.183,j)
    baldachin(0,0,7.943,1.018,2.106,'gold',True)
    if j not in (6,7):
        with local(0,-.035,9.612):
            figure_color(1.017,j+1)
            for l in SIG:
                poly_y([(l*.118,.291),(l*.421,1.078),(l*.343,1.112),(l*.091,.802)],.042,.083,'brass')
                for n in range(3):
                    beam((l*(.356-n*.056),.004,1.037-.076*n),(l*.116,.004,.452),.018,'gold')
def cap_bands(r,role=0):
    # gilded acanthus bands over the lower shafts
    with local(s=(r,r,1)):
        for i in range(16):
            f=i*tau/16
            u,v=off((0,0),f,.98)
            t=.319 if i%4==0 else .195 if i%4==2 else .128
            lathe(u,v,[(12.348,t*1.128),(12.434,t*1.238),(12.487,t*1.157),(12.777,t*1.586),(12.882,t*1.453),(12.965,t*1.492)],'brass',9)
            for j in [-.693,0,.693]:
                a,b=off((u,v),f+j,t*1.216)
                leaf(a,b,12.412,.411 if not role else .33,f+j,'gold',False)
            for h,f1 in [(12.381,1.164),(12.824,1.596),(12.94,1.55)]:orbit(u,v,h,t*f1,.026,'redwood',9,4)
def fresco_angel(x,y,z,scale,l=1):
    with local(x,y,z,s=scale):
        # medieval wall painting, flat pigments in the plane of the spandrel
        for j in SIG:
            path=[(.036*j,.78),(.501*j,1.217),(.542*j,1.087),(.369*j,.639),(.153*j,.351),(.016*j,.463)]
            poly_y(path,.006,.015,'pale' if l>0 else 'verdigris')
            for t in range(4):
                trim([(.081*j,.473),((.239+.052*t)*j,.638+.041*t),((.339+.061*t)*j,1.047+.008*t)],-.008,.014,'brass',4)
        poly_y([(-.097,.729),(.081,.788),(.191,.244),(.313,-.079),(-.18,.021),(-.103,.313)],0,.016,'umber' if l>0 else 'red')
        for i in range(5):trim([(-.066+.033*i,.584),(-.048+.019*i,.277),(-.078+.07*i,.008)],-.014,.008,'pale')
        ring(0,-.016,.873,.186,.025,'gold',14)
        ball(0,-.017,.873,(.107,.024,.134),'skin',9)
        trim([(-.088,.711),(-.261,.452),(.06,.516),(.196,.746)],-.022,.035,'pale')
        trim([(-.364,.874),(-.121,.571),(.304,.636),(.398,.736)],-.028,.044,'cream')
def painted_spandrel(w):
    a=w*.5-.45
    # local -Y faces exterior. Paint only the indoor side of the arcade.
    with local(y=.576,r=pi):
        pt=arch(0,12.852,a+.113,6.23,20)
        for l in SIG:
            p=[(l*abs(x),z) for x,z in pt[:21]]
            poly_y(p+[(0,19.666),(l*(w/2-.317),19.666)],-.014,.026,'aureole')
            trim([(x,z+.154) for x,z in p],-.047,.035,'umber')
            trim([(x,z+.231) for x,z in p],-.047,.019,'gold')
            with local(x=l*a*.677,y=-.073,z=17.765,ry=l*.388):
                fresco_angel(0,0,0,min(1.314,a*.421),l)
        for z,h,m in [(19.464,.083,'red'),(19.593,.15,'gold'),(19.845,.128,'redwood'),(19.979,.07,'gold'),(25.738,.19,'aureole'),(26.0,.082,'gold')]:
            box(0,-.224,z,w-.56,.186,h,m)
        for i in range(max(1,int(w/.271))):
            ball((w-.537)*((i+.5)/int(w/.271)-.5),-.335,19.914,.056,'gold',5)
        n=4 if w>5.62 else 2
        for j in range(n+1):
            x=(2*j/n-1)*(a+.02)
            lathe(x,-.136,[(23.75,.171),(23.83,.192),(23.941,.247),(24.037,.246),(24.082,.173)],'brass',8)
            for k in range(6):
                f=k*pi/3
                leaf(x+.158*cos(f),-.136+.158*sin(f),23.813,.187,f,'gold')
def screen(w,variant):
    # masonry choir screen; the murals on its inner face are geometric colour studies
    h=3.697
    box(0,0,.019,w,.414,h,'in',.036)
    with local(r=pi):
        box(0,-.224,.317,w-.136,.055,3.313,'umber')
        for z in (.368,1.392,1.47,3.494,3.593):
            box(0,-.276,z,w-.178,.047,.067,'aureole')
        n=7
        width=(w-1.676)/n
        for i in range(n):
            x=(i-(n-1)/2)*width
            with local(x,-.292,0):
                a=width*.482
                niche(0,0,1.542,a*2,1.781,'aureole',.022,'red' if (i+variant)%2 else 'lapis',1)
                for j in SIG:
                    with local(x=.144*j):
                        ball(0,-.034,2.319,(.088,.027,.122),'skin',8)
                        ring(0,-.017,2.353,.166,.021,'aureole',12)
                        poly_y([(-.139,1.626),(-.067,2.179),(.054,2.246),(.179,1.632)],-.05,.016,('verdigris','pale','umber','aureole')[(i+j+variant)%4])
                        trim([(-.063,2.19),(.023,2.012),(.116,1.965)],-.064,.019,'pale')
                for j in (-1,0,1):
                    niche(j*width*.324,-.019,.493,width*.292,.813,'brass',.012,'redwood')
                gable(0,-.039,3.132,width*.923,.336,'aureole',0,False)
    cornice(0,0,3.612,w,.574,.131,'marble')
    for i in range(round(w/.52)):
        x=(i+.5)*w/round(w/.52)-w/2
        flower(x,0,3.718,.279,'redwood')
        trim([(x-.249,3.946),(x-.05,3.733),(x+.048,3.733),(x+.246,3.941)],0,.032,'redwood')
def stall(pitch,style=0):
    m='oak'
    box(0,.311,.18,pitch,.105,1.007,m,.011)
    for z in (.236,.96,1.13):
        box(0,.28,z,pitch,.17,.069,'panel',.011)
    box(0,.041,.467,pitch-.062,.514,.067,'redwood',.017)
    box(0,.041,.111,pitch-.063,.086,.316,'oak',.007)
    for l in SIG:
        foils(.143*l,-.012,.255,.103,.018,4,'whiteoak',pi/4,5,True)
        box(.183*l,.067,.313,.067,.285,.141,m,.009)
    x=-.5*pitch
    with local(x,0,0):
        box(0,.013,.04,.086,.518,.543,m,.019)
        col(0,-.226,.087,.063,.715,'panel',9)
        box(0,.264,.46,.111,.135,.672,m,.021)
        sweep([(0,-.27,.764),(0,-.267,.823),(0,-.193,.927),(0,.038,1.044),(0,.231,1.061)],.065,'panel',8)
        for l in SIG:
            sweep([(l*.048,-.28,.75),(l*.048,-.256,.816),(l*.048,-.18,.906),(l*.048,.031,1.025),(l*.048,.231,1.054)],.017,'whiteoak',6)
        lathe(0,-.229,[(.66,.065),(.708,.093),(.83,.081),(.85,.09),(.899,.05)],'panel',8)
        if style:
            ball(0,-.25,.937,(.062,.062,.078),'whiteoak',9)
            ball(0,-.227,.964,.067,'panel',8)
            ball(0,-.31,.932,.016,'panel',5)
        else:
            for i in range(5):
                a=i*tau/5
                leaf(.03*cos(a),-.227+.028*sin(a),.849,.141,a,'whiteoak')
def stall_end():
    box(0,0,.033,.113,.761,1.322,'oak',.017)
    for s in SIG:
        with local(y=0,r=s*pi/2):
            niche(0,-.061,.207,.571,1.068,'panel',.024,'oak',2)
            foils(0,-.102,.526,.175,.024,4,'panel',pi/4,7,True)
            for j in SIG:pin(.317*j,-.073,1.316,.079,.364,'panel',4,1)
            gable(0,-.089,1.267,.664,.479,'redwood',1,True)
    ball(0,0,1.736,.065,'whiteoak')
def raised_choir():
    # walkable surfaces and three shallow risers to the high altar
    px=88.374
    box(102.266,0,.001,31.462,12.816,.141,'floor')
    for l in SIG:
        for i in range(2):
            box(98.464,l*(4.671+i*1.181),.142,20.483,1.224,.146*(i+1),'oak',.016)
            box(98.464,l*(4.378+i*1.141),.142,20.48,1.041,.076+i*.131,'wood',.011)
    polygon=[(114.491,-5.556),(120.525,-5.556),(124.623,-4.221),(125.325,-2.096),(125.325,2.096),(124.623,4.221),(120.525,5.556),(114.491,5.556)]
    for i in range(3):
        poly_z([(119.552+(x-119.552)*(1-i*.042),y*(1-i*.043)) for x,y in polygon],i*.164,.164,'redwood' if i!=1 else 'panel')
        box(114.453+i*.212,0,i*.164,.314,2.537,.166,'marble')
    box(118.306,0,.488,6.74,7.506,.006,'redwood')
def high_altar():
    # single 4.52 x 2.12 m slab, black limestone block with archivolts in white
    box(0,0,0,4.311,1.929,.137,'marble',.022)
    box(0,0,.132,4.073,1.758,.798,'marble',.012)
    box(0,0,.917,4.262,1.937,.078,'marble',.012)
    box(0,0,.99,4.52,2.12,.25,'marble',.028)
    for side in range(4):
        w=4.067 if side%2==0 else 1.734
        d=.871 if side%2==0 else 2.028
        k=13 if side%2==0 else 6
        with local(r=side*pi/2):
            for j in range(k):
                mid=j==6 and k==13
                x=(j-(k-1)/2)*(w/(k+.786 if k>6 else k))
                if k==13 and j!=6:x+=.113 if j>6 else -.113
                with local(x,-d,0):
                    a=.252 if mid else .137
                    trim(apath(0,.649,a,.217,.153,8),-.026,.019,'cream')
                    for l in SIG:
                        col(l*a,-.031,.16,.022,.511,'cream',7)
                        if mid:effigy(l*.107,-.097,.188,.413,'cream',j+l,1)
                    if not mid:effigy(0,-.091,.164,.494,'cream',j+side,1)
                    foils(0,-.058,.749,.054,.009,4,'cream',pi/4,5)
                    trim([(-a,-.004+.709),(0,.934),(a,.705)],-.055,.015,'cream')
                    flower(0,-.055,.898,.085,'cream')
def taper(h=1.24,candle=.377):
    with local(s=h):
        lathe(0,0,[(0,.124),(.038,.121),(.064,.089),(.082,.092),(.156,.049),(.186,.02),(.64,.02),(.695,.049),(.749,.034),(.851,.042),(.916,.119),(.952,.129),(.966,.115)],'brass',11)
        for h0 in (.31,.616,.732,.892):orbit(0,0,h0,.044,.013,'gold',9)
        col(0,0,.956,.045,candle,'candle',11)
        ball(0,0,1.021+candle,(.021,.021,.061),'fire',7)
def altar_garnish():
    for j in SIG:
        for i in range(3):
            with local((1.113+i*.491)*j,.27,1.249):taper(.878,.554)
    with local(0,.136,1.249):
        lathe(0,0,[(0,.177),(.082,.216),(.131,.125),(.21,.061),(.42,.036),(.547,.083),(.581,.04)],'brass',10)
        box(0,0,.536,.074,.085,1.081,'gold')
        box(0,0,1.291,.76,.094,.075,'gold')
        ring(0,0,1.326,.177,.021,'brass')
        for i in SIG:ball(.396*i,0,1.323,.063,'relic')
def mos_disc(x,y,r):
    # horizontal stratified inlays. Minimal relief prevents coplanar flicker in the layout.
    with local(x,y,0,s=(r,r,1)):
        col(0,0,0,1,.002,'terracotta',80)
        col(0,0,.002,.955,.001,'creamstone',80)
        col(0,0,.003,.836,.001,'tealstone',80)
        col(0,0,.004,.739,.001,'creamstone',80)
        for i in range(24):
            with local(r=pi*i/12):
                poly_z([(-.082,.896),(0,.948),(.082,.896),(0,.845)],.0035,0,'terracotta' if i%2 else 'tealstone')
                poly_z([(0,.718),(.177,.715),(.092,.838)],.0041,0,'pale')
        for i in range(12):
            with local(r=pi*i/6):
                poly_z([(-.124,.39),(0,.713),(.102,.391),(.0,.242)],.005,0,'terracotta' if i%2 else 'tealstone')
                poly_z([(-.078,.404),(0,.651),(.051,.402),(0,.341)],.0054,0,'aureole')
                poly_z([(0,.718),(.144,.416),(.228,.622)],.0056,0,'tealstone')
        col(0,0,.006,.336,.001,'tealstone',36)
        for i in range(8):
            with local(r=pi*i/4):poly_z([(0,.303),(-.079,.128),(.079,.128)],.0071,0,'creamstone')
        col(0,0,.0075,.154,.001,'terracotta',28)
        col(0,0,.0086,.099,.001,'aureole',24)
def mosaic():
    box(100.364,0,.142,28.236,7.903,.009,'creamstone')
    for l in SIG:
        for y,w,m in [(3.714,.222,'tealstone'),(3.487,.108,'terracotta'),(3.208,.069,'tealstone'),(2.738,.139,'terracotta')]:
            box(100.38,y*l,.1513,28.08,w,.003,m)
        for i in range(83):
            x=86.662+i*.336
            with local(x,2.983*l,.154,pi/4):box(0,0,0,.214,.214,.001,'tealstone' if i%2 else 'terracotta')
    for i in range(6):
        with local(z=.154):mos_disc(88.92+i*4.579,0,2.231)
        for l in SIG:
            if i:
                with local(z=.154):mos_disc(86.634+i*4.579,l*1.912,.672)
    for l in SIG:
        for j in range(8):
            mos_disc(89.99+j*4.976,11.366*l,2.314)
def choir_grille(w):
    box(0,0,.011,w,.19,.157,'marble')
    for z in (.671,1.74,2.8,2.974):
        box(0,0,z,w,.096,.072,'wrought')
    n=round(w/.232)
    for i in range(n):
        x=w*((i+.5)/n-.5)
        col(x,0,.163,.023,3.047,'wrought',7)
        col(x,0,3.063,.044,.197,'brass',6,.001)
        if i%2:
            ring(x-.114,0,2.632,.113,.016,'bronze',14,4)
            ring(x-.114,0,.882,.113,.016,'bronze',14,4)
        else:
            lathe(x,0,[(1.414,.023),(1.501,.045),(1.569,.091),(1.632,.044),(1.701,.023)],'brass',7)
        ball(x,0,2.91,.046,'brass',5)
def sanctuary():
    part('16/高祭坛','唱诗班 · 地台与阶步',raised_choir,life=1322,seq=.058)
    part('16/高祭坛','唱诗班 · 镶嵌纹样示意',mosaic,life=1892,seq=.129)
    part('16/高祭坛','高祭坛 · 台板与白石圣像',high_altar,(),(118.508,0),-pi/2,1322,16,.36,z=.493)
    part('16/高祭坛','高祭坛 · 六烛十字',altar_garnish,(),(118.508,0),-pi/2,((1322,1939),(1948,INF)),16,.63,z=.493)
    k='16/木雕座 · 104 席'
    pitch=.738
    for l in SIG:
        r=0 if l>0 else pi
        for row in range(2):
            for j in range(26):
                index=(1 if l>0 else 0)*52+row*26+j
                x=98.451+pitch*(j-12.5)+(-.302 if j<13 else .302)
                y=l*(4.753+row*1.093)
                z=.292+row*.151
                part(k,'橡木唱诗座 · %03d'%(index+1),stall,(pitch,j%2),(x,y),r,1322,16,.18+index*.0042,z)
            for i in [-13,-.001,.001,13]:
                x=98.451+pitch*i+(.302 if i>0 else -.302)
                part(k,'刻花端板',stall_end,(),(x,y),r,1322,16,.648,z)
        for i in range(9,13):
            a,b=(XC[i],l*M),(XC[i+1],l*M)
            if l>0:a,b=b,a
            axispart('16/金箔拱肩','彩绘拱肩与腰线',painted_spandrel,(),a,b,1848,16,.832)
            if i<12:
                axispart('16/隔屏','唱诗班隔屏 · 色彩示意',screen,(i%3,),a,b,1330,16,.44)
            else:axispart('16/隔屏','铁栅',choir_grille,(),a,b,1848,16,.52)
    for i,(a,b) in enumerate(range2(APSE)):
        axispart('16/金箔拱肩','后殿拱肩与腰线',painted_spandrel,(),a,b,1848,16,.838)
        axispart('16/隔屏','后殿铁栅 %02d'%i,choir_grille,(),a,b,1848,16,.534)
    positions=[(x,-M) for x in XC[10:]]+APSE[1:-1]+[(x,M) for x in XC[10:][::-1]]
    for i,c in enumerate(positions):
        f=pi/2 if i<4 else -pi/2 if i>=10 else angle(c,C)
        fac=.639 if 4<=i<10 else .929
        p=off(c,f,fac*1.211+.277)
        k='16/十四尊柱像'
        part(k,'柱像 · %02d'%i,pillar_icon,(i,),p,ang_for_out(f),1322,16,.331+i*.018)
        part(k,'柱头 · 金叶与束带',cap_bands,(fac,),c,0,1322,16,.603)
    log('Sanctuary',len(PARTS))
# The nave and crossing. Historic liturgical furniture is kept separate from modern pews and organs.
def gero_cross():
    box(0,0,0,.405,.153,2.845,'brass',.024)
    box(0,0,1.914,1.993,.162,.325,'brass',.021)
    box(0,-.083,2.49,.449,.047,.197,'aureole')
    for x in (-.146,-.051,.051,.146):
        box(x,-.114,2.534,.019,.015,.118,'oak')
        for z in (2.529,2.643):box(x,-.117,z,.046,.019,.015,'oak')
    box(0,-.118,.296,.37,.229,.072,'oak',.019)
    ring(-.056,-.093,2.133,.223,.042,'gold',27)
    # abstracted carved wood corpus with draped and gilded waistcloth, on the oak cross
    m='redwood'
    with local(-.036,-.204,.337,s=1.82):
        for l in SIG:
            x=l*.047
            beam((x,-.091,.338),(x-.029,-.042,.051),.044,m,9,.029,True)
            ball(x-.03,-.078,.025,(.032,.058,.025),m,9)
            beam((x-.027,-.016,.047),(x-.027,-.132,.047),.011,'iron')
            ball(x,-.091,.347,(.053,.057,.067),m,9)
        lathe(0,-.053,[(.283,.112),(.338,.109),(.398,.107),(.532,.11),(.566,.098)],'gold',13,sm=True)
        for j in range(6):
            x=(j-2.5)*.031
            beam((x,-.124,.546),(x+.011,-.137,.297),.011,'relic')
        ball(0,-.047,.635,(.096,.081,.145),m,11)
        ball(-.009,-.034,.746,(.123,.088,.121),m,12)
        orbit(0,-.049,.537,.104,.018,'amber',14)
        for l in SIG:
            a=(.103*l-.008,-.026,.781);b=(.275*l,.005,.881);c=(.423*l,.008,.954)
            ball(*a,(.048,.046,.057),m,10)
            beam(a,b,.046,m,9,.034,True)
            ball(*b,.034,m,8)
            beam(b,c,.034,m,9,.022,True)
            ball(*c,(.046,.023,.028),m,9)
            for j in range(4):
                v=(.423*l,.002,.967-j*.009)
                beam(v,(.471*l,-.011,.974-j*.009),.006,m,6,.004,True)
            beam(c,(.429*l,-.036,.951),.009,'iron',7)
        with local(-.027,-.113,.866,rx=.542,ry=-.33):
            ball(0,0,0,(.063,.062,.082),m,10)
            ball(0,.013,.026,(.074,.073,.081),'oak',10)
            ball(0,-.055,-.011,(.012,.021,.02),m,7)
            ball(0,-.021,-.058,(.046,.047,.052),'oak',9)
            for l in SIG:
                ball(.027*l,-.058,.011,(.014,.005,.004),'oak',6)
                ball(.062*l,-.005,-.012,(.024,.041,.061),'oak',7)
def sunburst():
    box(0,.389,-1.121,3.772,.428,5.823,'lapis',.06)
    ball(0,.148,1.459,(.893,.11,1.542),'aureole',38)
    for i in range(46):
        f=i*tau/46
        a,b=cos(f),sin(f)
        L=1 if i%2 else .877
        beam((a*.754,.127,1.504+b*1.165),(a*1.744*L,.131,1.504+b*2.279*L),.088,'amber',6,.001)
    for l in SIG:
        col(1.932*l,.281,-1.324,.161,6.351,'marble',12)
        for z in (-1.171,4.67):col(1.932*l,.281,z,.226,.157,'brass',12)
    box(0,.221,4.639,4.48,.823,.31,'marble',.049)
    box(0,.188,-1.065,4.49,.772,.246,'marble',.04)
    flower(0,.261,4.912,.757,'gold')
def plasteraltar(w,cross=0):
    box(0,0,0,w+.421,1.624,.152,'trim',.031)
    box(0,0,.143,w,1.18,.927,'old',.038)
    for l in SIG:col(l*(w*.5-.129),-.596,.165,.119,.854,'in',10)
    box(0,0,1.058,w+.164,1.338,.149,'marble',.026)
    for k in range(5):
        x=(k-2)*w*.15
        niche(x,-.629,.288,.14*w,.671,'brass',.019,'panel')
        effigy(x,-.706,.31,.414,'cream',k,0)
    for j in SIG:
        with local(w*.374*j,-.12,1.215):taper(.57,.49)
    if cross:
        with local(0,.147,1.206,pi/2):roman_cross(0,0,.037,1.07)
def alcove_altarpiece(j):
    # A carved winged retable as a spatial proxy in selected chapels.
    for n in (-1,0,1):
        w=.702 if n else 1.38
        with local(n*1.048,-.117*abs(n),1.254,-.213*n if n else 0):
            box(0,0,.001,w,.095,1.743,'redwood',.024)
            box(0,-.051,.072,w-.1,.024,1.611,'aureole')
            count=1 if n else 3
            for k in range(count):
                x=(k-(count-1)/2)*w*.303
                niche(x,-.093,.148,w*.761/count,1.37,'amber',.023,'lapis' if j%2 else 'red',1)
                with local(x,-.171,.169):figure_color(.961,k+j+n)
                gable(x,-.192,1.365,w*.882/count,.353,'amber',1,False)
            for l in SIG:
                col((w*.5-.054)*l,-.066,.078,.029,1.684,'gold',7)
                flower((w*.5-.054)*l,-.064,1.751,.268,'brass')
            for h in (.061,1.679):box(0,-.087,h,w,.076,.052,'gold')
def tomb(w,m):
    box(0,0,0,1.526,w+.304,.256,m,.022)
    box(0,0,.242,1.26,w,.697,'redwood' if m=='marble' else 'in',.02)
    box(0,0,.926,1.392,w+.168,.13,m,.021)
    for l in SIG:
        with local(r=l*pi/2):
            for i in range(5):
                x=(i-2)*w*.187
                niche(x,-.638,.33,w*.169,.531,'brass',.012,m)
                effigy(x,-.69,.342,.362,'amber' if m!='marble' else 'cream',i,0)
    with local(0,.869,1.317,rx=pi/2):effigy(0,0,0,1.869,'cream' if m=='marble' else 'brass',0,1)
    box(0,-.908,1.039,.496,.378,.169,'red',.048)
def chapel_crosses():
    k='16/盖罗十字架'
    part('01/旧堂与十字架','旧堂中部 · 木十字架',gero_cross,(),(68.12,0),-pi/2,(970,1270),1,.514,z=1.397)
    part('01/旧堂与十字架','旧堂中部 · 祭台',plasteraltar,(2.45,0),(67.946,0),-pi/2,(970,1270),1,.377,z=.197)
    p=off(C,rad(-60),21.351)
    part(k,'约 1270 · 斯德望小堂',gero_cross,(),p,rad(-150),(1270,1350),16,.653,z=1.793)
    # The Cross chapel on the north side: face west, not south.
    pc=(115.727,19.053)
    part(k,'约 1350 · 十字小堂东墙',gero_cross,(),pc,-pi/2,1350,16,.817,z=2.229)
    part(k,'1683 · 金色放射光轮',sunburst,(),pc,-pi/2,1683,16,.621,z=2.229)
    part(k,'1683 · 祭台',plasteraltar,(3.233,0),(115.423,19.063),-pi/2,1683,16,.162)
    part(k,'中世纪 · 圣十字架旁祭台',plasteraltar,(2.445,0),(115.423,19.063),-pi/2,(1350,1683),16,.46)
    for i,th in enumerate(CAPANGLES):
        q=off(C,th,20.431);r=th-pi/2
        k='16/东端礼拜堂'
        if i!=3:part(k,'小堂 %02d · 祭台'%(i+1),plasteraltar,(2.58,i%2),q,r,1265,16,.206)
        if i in [0,2,4,5]:
            part(k,'小堂 %02d · 三联屏示意'%(i+1),alcove_altarpiece,(i,),off(q,th,.428),r,1322 if i in [2,4] else 1848,16,.534)
        if i!=3:
            pt=off(C,th,17.423)
            part(k,'小堂 %02d · 石棺及卧像'%(i+1),tomb,(2.279,'marble' if i%2 else 'ash'),pt,r+pi/2,1322,16,.539)
    part('16/东端礼拜堂','南侧 · 祭台',plasteraltar,(3.13,0),(115.436,-19.364),-pi/2,1322,16,.342)
    part('16/东端礼拜堂','南侧 · 三联屏示意',alcove_altarpiece,(3,),(115.94,-19.364),-pi/2,1809,16,.69,scale=1.21)
    part('16/东端礼拜堂','南侧 · 圣母像示意',pillar_icon,(7,),(108.895,-21.93),pi,1322,16,.618,z=-1.63,scale=.843)
def organ_pipes(w,h,num=9):
    step=w/num
    for i in range(num):
        u=2*i/(num-1)-1;x=w*.5*u*(num-1)/num
        z=h*(1-.24*abs(u)**1.366)
        radius=step*.477
        y=-.318*cos(u*pi/2)
        lathe(x,y,[(.067,.02),(.676,radius*.639),(.847,radius*.92),(.906,radius),(.986,radius),(.987,radius*.859),(1.064,radius*.852),(1.128,radius), (z-.012,radius),(z,radius*.892),(z-.169,radius*.869)],'silver',12,sm=True)
        box(x,y-radius*.872,.983,radius*1.579,.031,.091,'black')
        poly_y([(x-radius*.704,1.068),(x+radius*.704,1.068),(x,1.686)],y-radius*.994,.027,'brass')
        orbit(x,y,1.09,radius,.012,'silver',10,4)
        for j in range(int((h-z)*3.2)):
            ball(x,y,z+.092+j*.313,.066,'gold',6)
    for s in SIG:
        x=s*w*.5
        box(x,.079,0,.127,.278,h+.082,'oak')
        box(x,-.064,.1,.043,.042,h-.176,'brass')
    for z in (-.099,h):
        box(0,0,z,w+.131,1.07,.128,'redwood',.023)
        box(0,-.556,z+.016,w+.232,.163,.056,'gold')
def nestorgan(big=True):
    m='oak'
    if big:
        box(0,.27,1.03,5.127,2.017,11.098,m,.051)
        box(0,-.436,5.941,1.977,1.638,7.912,'panel',.073)
        lower=[(-1.32,-1.175,0),(1.32,-1.175,0),(1.32,1.139,0),(-1.32,1.139,0)]
        upper=[(-2.984,-1.977,1.565),(2.984,-1.977,1.565),(2.984,1.159,1.565),(-2.984,1.159,1.565)]
        stack([lower,upper],'whiteoak')
        for i in range(-5,6):
            beam((i*.256,-1.183,.036),(i*.583,-1.986,1.573),.039,'brass')
        for j in range(5):
            x=(j-2)*1.17
            h=(10.49,9.116,12.53,9.116,10.488)[j]
            y=-1.428 if j!=2 else -1.971
            with local(x,y,1.548):organ_pipes(1.151,h,7 if j%2==0 else 9)
            box(x,y-.363,1.325,1.181,.746,.573,'redwood',.029)
            box(x,y-.745,1.607,1.211,.072,.118,'brass')
        for l in SIG:
            for s in SIG:col(l*2.191,s*.773,11.662,.036,13.42,'iron',9)
        box(0,.422,-4.73,2.801,1.717,5.613,'panel',.032)
        for i in range(3):
            with local((i-1)*1.195,-1.151,-4.423):organ_pipes(1.18,3.848 if i==1 else 3.396,7)
        box(0,-.041,-4.941,4.101,3.218,.533,'redwood',.043)
        box(0,-.059,-4.613,4.184,3.222,.192,'brass')
        for j in SIG:
            box(j*2.703,.29,1.568,.516,2.983,9.671,'panel')
            for k in range(2):
                with local(j*2.896,-.34+k*1.254,1.698,j*pi/2):organ_pipes(1.215,9.036-k*1.067,11)
    else:
        box(0,.181,0,11.647,2.513,11.137,'oak')
        box(0,0,-.912,13.464,4.515,.956,'in',.069)
        for j in range(7):
            with local((j-3)*1.618,-1.221,.135):organ_pipes(1.565,[11.101,9.063,8.096,10.91,8.096,9.063,11.101][j],11)
        rail(13.357,-2.221,-.126,1.363,'in',1)
def bench(w):
    box(0,0,.437,w,.429,.081,'oak',.013)
    with local(0,.191,.458,rx=-.174):box(0,0,0,w,.073,.487,'redwood',.016)
    box(0,.277,.874,w,.114,.079,'oak',.015)
    box(0,.361,.617,w,.141,.047,'whiteoak',.01)
    box(0,.412,.079,w-.371,.136,.064,'oak',.014)
    for x in (-w*.5,0,w*.5):
        box(x,0,0,.081,.512,.433,'panel',.016)
        if x:
            box(x,-.051,.412,.08,.387,.237,'oak',.019)
            box(x,.129,.44,.089,.172,.525,'panel',.012)
            box(x,-.047,.65,.096,.536,.067,'oak',.012)
            box(x,.218,.639,.086,.231,.331,'panel',.02)
            lathe(x,.152,[(.889,.061),(.979,.059),(1.034,.039)],'whiteoak',8)
            ball(x,.152,1.047,(.059,.058,.072),'panel',8)
        box(x,0,.009,.105,.625,.079,'oak',.014)
def crossing_stage():
    for j in range(4):
        box(0,0,j*.134,13.667-.724*j,13.667-.724*j,.135,'redwood' if j%2 else 'panel',.026)
        box(0,-6.694+.362*j,j*.134,2.51,.512,.145,'tealstone')
    box(0,0,.532,11.317,11.317,.014,'panel')
    box(0,-4.143,.541,2.482,3.121,.013,'tealstone')
    box(0,0,.546,5.87,5.093,.101,'redwood',.023)
    box(0,0,.646,5.355,4.565,.098,'tealstone',.019)
def volksaltar():
    box(0,0,0,2.061,1.843,.073,'bronze',.022)
    box(0,0,.071,1.981,1.814,.919,'bronze',.019)
    box(0,0,.978,2.443,2.236,.123,'cream',.026)
    box(0,.004,1.097,2.451,2.261,.014,'candle')
    for f in range(4):
        with local(r=f*pi/2):
            y=-.905 if f%2==0 else -.987
            for i in range(10):
                x=(i-4.5)*.1876
                ring(x,y,.768,.084,.018,'brass',11,4)
                leaf(x,y,.672,.148,-pi/2,'bronze')
                for j in range(3):ball(x,y,.142+.192*j,.034,'burnished',6)
            for j in range(2):box(0,y,.64+.261*j,1.92,.076,.047,'bronze')
    with local(0,.496,1.109,s=.556):
        box(0,0,0,.34,.246,.219,'brass',.026)
        box(0,0,.208,.086,.085,1.348,'bronze')
        box(0,0,1.036,.994,.084,.09,'bronze')
        ball(0,-.034,1.051,.091,'gold')
def churchstand():
    lathe(0,0,[(0,.347),(.05,.357),(.125,.211),(.212,.086),(.982,.058),(1.056,.216),(1.121,.247)],'bronze',12)
    with local(0,0,1.123,rx=-.28):
        box(0,0,0,.699,.644,.053,'brass',.014)
        box(0,0,.054,.534,.472,.059,'red',.016)
        box(0,0,.099,.522,.454,.026,'cream')
    beam((.247,.122,1.141),(.271,.087,1.387),.016,'iron')
    beam((.271,.087,1.387),(.185,-.271,1.434),.014,'iron')
    ball(.185,-.272,1.437,.029,'black',7)
def ciborium():
    col(0,0,0,.565,.179,'marble',12)
    col(0,0,.179,.167,1.211,'brass',8)
    lathe(0,0,[(1.286,.183),(1.352,.467),(1.509,.526),(2.186,.526),(2.302,.494),(2.553,.089)],'brass',12)
    for i in range(12):
        f=i*pi/6
        with local(r=f):
            niche(0,-.523,1.541,.207,.566,'gold',.013,'redwood')
            effigy(0,-.537,1.586,.361,'amber',i,0)
    flower(0,0,2.501,.426,'relic')
def pendant(h):
    col(0,0,0,.019,h,'iron',6)
    col(0,0,-.209,.051,.287,'bronze',9)
    lathe(0,0,[(-.967,.074),(-.791,.241),(-.741,.341),(-.7,.389),(-.541,.397),(-.534,.291),(-.431,.169),(-.374,.139),(-.287,.065),(-.119,.054)],'brass',12)
    col(0,0,-.719,.407,.115,'light',12)
    col(0,0,-.832,.371,.082,'bronze',12)
    for i in range(8):
        with local(r=i*pi/4):
            beam((.085,0,-.346),(.327,0,-.572),.026,'brass',5)
            col(.398,0,-.739,.019,.217,'bronze',5)
            ball(.361,0,-.854,.034,'relic',7)
    ball(0,0,-.972,.074,'amber')
def north_clock():
    y=-.417
    with local(0,y,0,rx=pi/2):col(0,0,0,1.183,.284,'oak',36)
    ring(0,y-.31,0,1.118,.078,'brass',36)
    ring(0,y-.324,0,.755,.031,'gold',36)
    for i in range(12):
        a=(i+1)*pi/6
        with local(.933*sin(a),y-.334,.933*cos(a),ry=a):
            numeral=['I','II','III','IV','V','VI','VII','VIII','IX','X','XI','XII'][i]
            for j,v in enumerate(numeral):
                x=(j-(len(numeral)-1)/2)*.112
                if v=='I':box(x,0,-.127,.022,.039,.244,'gold')
                else:
                    for l in SIG:beam((x+.046*l,0,.122),(x-(.046*l if v=='X' else 0),0,-.119),(.027,.029),'gold')
    for a,d in [(-.868,.578),(.724,.913)]:
        beam((0,y-.431,0),(d*sin(a),y-.431,d*cos(a)),.035,'amber',7,.012)
    ball(0,y-.432,0,.093,'gold')
def nave_furniture():
    chapel_crosses()
    k='16/交叉部'
    part(k,'祭台 · 台阶',crossing_stage,(),(X,0),-pi/2,1956,16,.21)
    part(k,'交叉部 · 青铜与白石',volksaltar,(),(X,0),-pi/2,1960,16,.49,z=.745)
    part(k,'临时祭台',plasteraltar,(1.994,1),(X,0),-pi/2,(1956,1960),16,.499,z=.745)
    part(k,'圣体柜',ciborium,(),(73.082,5.688),-pi/2,1964,16,.553,z=.502)
    for l in SIG:
        part(k,'读经台',churchstand,(),(76.281,3.241*l),-pi/2+.167*l,1971,16,.556,z=.547)
        for v in SIG:
            part(k,'独立烛台',taper,(1.627,.531),(X+v*1.98,l*1.684),0,1971,16,.601,z=.742)
    k='16/长椅'
    for l in SIG:
        for i in range(47):
            x=12.86+i*1.14
            if any(abs(x-x1)<1.31 for x1 in (23.933,40.779,56.128)):continue
            part(k,'中殿 · '+unitsig(l)+'列 %02d'%(i+1),bench,(3.863,),(x,l*3.62),pi/2,((1880,1945),(1956,INF)),16,.29+i*.0113)
        for i in range(13):
            y=l*(11.111+1.123*i)
            if abs(y-l*B)<1.398:continue
            for j in SIG:
                part(k,'横厅 · 长椅',bench,(3.862,),(X+j*3.66,y),pi if l<0 else 0,1956,16,.728)
        for i in range(7):
            x=97.47+i*1.256
            part(k,'侧堂 · 长椅',bench,(4.271,),(x,l*19.332),pi/2,1956,16,.813)
    k='16/管风琴'
    part(k,'北侧 · 燕巢式管风琴',nestorgan,(True,),(60.196,5.926),0,1998,16,.848,z=20.055)
    part(k,'北横厅 · 二十世纪管风琴',nestorgan,(False,),(87.046,15.026),-pi/2,1948,16,.832,z=13.613)
    for i in range(3,8):
        p=(.5*(XC[i]+XC[i+1]),0)
        part('16/悬灯','纵轴 · 铜灯',pendant,(34.832,),p,0,1956,16,.877,z=8.47)
    for l in SIG:
        for i in (3,5,6,10,11,12):
            p=((XC[i]+XC[i+1])*.5,11.388*l)
            part('16/悬灯','侧廊 · 铜灯',pendant,(13.37,),p,0,1956,16,.89,z=6.41,scale=(.61,.61,1))
    part('16/时计','北侧 · 钟面示意',north_clock,(),(115.91,19.043),-pi/2,1956,16,.831,z=11.591)
    fill('十字架 · 展光',(111.698,18.04,6.672),(115.42,19.053,3.611),297,3.22,(1,.743,.526),1350)
    fill('管风琴 · 冷光',(57.002,.478,28.835),(60.182,4.81,26.062),441,4.72,(.871,.902,1.),1998)
    fill('横厅 · 暖光',(86.24,8.316,24.82),(87.04,16.261,24.851),546,5.83,(.989,.825,.628),1948)
    log('Nave',len(PARTS))
# Additional architectural detail. Openwork around actual air space and independent maintenance stairs.
def chamber_grille():
    # layered weather screen behind a deeply moulded pointed aperture
    a=2.094;s=86.86;h=5.52
    for j in range(15):
        x=(j-7)*.279
        top=archpt(s,a,h,x)
        box(x,.261,73.953,.053,.079,top-73.953,'iron')
        if j%4==3:
            col(x,-.19,73.97,.079,13.689,'ash',8)
            for z in (78.224,82.981,86.85):col(x,-.207,z,.129,.162,'edge',8)
    for i in range(1,32):
        z=73.9+i*.52
        R=(a*a+h*h)/(2*a)
        b=a if z<s else sqrt(max(0,R*R-(z-s)**2))-R+a
        box(0,.222,z,2*b+.015,.053,.036,'iron')
    for l in SIG:
        x=l*2.266
        col(x,-.923,73.911,.153,13.061,'edge',9)
        col(x+l*.207,-.937,73.947,.068,13.163,'ash',8)
        for z in (75.33,85.894,86.359):col(x,-.959,z,.191,.161,'trim',8)
        foils(l*1.024,-.202,88.113,.45,.085,3,'edge',pi/2,8,True)
        with local(x=l*3.107):
            pin(0,-.917,82.942,.443,10.967,'edge',4,1)
    ring(0,-.147,90.01,.819,.084,'edge',27,7)
    foils(0,-.235,90.012,.739,.084,4,'edge',pi/4,8)
    for r0 in (.009,.257):
        trim(arch(0,s,a+r0,h+.21+r0,16),-1.089-r0,.132-r0*.23,'edge',7)
def west_window_lacing(deep,level):
    if level==1:b=3.913;s=13.376;a=2.013;h=3.782
    else:b=25.633;s=37.791;a=2.023;h=4.169
    for j in SIG:
        x=j*(a+.792)
        col(x,-1.42,b-.451,.133,s-b+.463,'ash',8)
        with local(x=x):
            pin(0,-1.418,s-.391,.299,5.067,'edge',4,1)
            niche(0,-1.606,b+.681,.674,s-b-1.31,'edge',.055,None,2)
            if level==2:
                lathe(0,-1.61,[(b+1.24,.181),(b+1.46,.238),(b+1.694,.306),(b+1.771,.276)],'edge',8)
                effigy(0,-1.694,b+1.816,1.294,'ash',2 if j>0 else 5,0)
                baldachin(0,-1.616,b+3.176,.62,1.437)
    trim(arch(0,s,a+.682,h+.671,24),-1.688,.105,'edge',7)
    trim(arch(0,s,a+.821,h+.862,24),-1.551,.066,'trim',6)
    if level==2:
        rail(5.653,-1.613,24.896,1.052,'ash',1)
        for l in SIG:
            col(l*2.93,-1.29,24.807,.121,1.264,'ash',7)
            flower(l*2.93,-1.28,25.982,.824,'edge')
        for j in range(11):
            x=(j-5)*.373
            box(x,.202,25.65,.063,.064,12.497,'iron')
def middle_crown():
    for j in SIG:
        x=5.816*j
        lathe(x,-1.396,[(44.991,.781),(46.121,.81),(46.29,.669),(51.443,.597),(51.685,.696),(52.13,.589)],'soot',8)
        for t in SIG:col(x+t*.461,-1.737,46.146,.106,5.316,'edge',8)
        pin(x,-1.43,51.3,.847,9.919,'ash',4,2)
        with local(x,0,0):
            niche(0,-1.943,46.443,.73,4.857,'edge',.057,'soot',1)
    for j in range(3):
        d=j*.19
        trim([(-6.344+d,-.059+45.293),(0,62.418-d*.841),(6.344-d,45.276)],-1.398-.215*j,.108,'ash' if j!=1 else 'edge',8)
def enrich():
    for l in SIG:
        c=(TX,l*TY)
        k='14/'+unitsig(l)+'塔'

        for j in range(8):
            f=pi/4*j
            part(k,'八角窗 · 内护栅与外附柱',chamber_grille,(),off(c,f-pi/2,7.89),f,1876,14,.833)
        for idx,(f,d,w) in enumerate([(pi,8.73,17.04),(l*pi/2,8.52,17.46)]):
            ag=f+pi/2
            for j in SIG:
                pt=off(off(c,f,d),ag,j*w/4)
                for level in [1,2]:
                    if level==1 and idx==0 and l==j:continue
                    dt=1868 if l==1 else 1380 if level==1 else 1449
                    part('13/'+unitsig(l)+'塔','大窗 · 附柱和圣龛',west_window_lacing,(False,level),pt,ag,dt,13,.712)
    part('12/主门','西山墙 · 复合收边',middle_crown,(),(6.35,0),-pi/2,1876,12,.888)
# Model plinth. Surroundings are purposely schematic; CCAA, medieval ground, and the modern Domplatte
# occupy the same baseline and are independent visibility layers.
def site_shaders():
    for k,c in [('basalt','454343'),('granite','8b877d'),('grass','657244'),('moss','495531'),('field','9f8968'),('road','ad9571'),('bark','514134'),('finish','424947')]:
        stone(k,'室外 · '+k,c,7,.218 if k=='field' else .48 if k in ('grass','moss','bark') else .168,.78 if k!='finish' else .52)
    for k,c in [('chalk','ebe3d0'),('studio','e3e2db'),('anura','951e19'),('jacket','162d4a'),('caramel','a87146'),('indigo','577186'),('coat','332d2b'),('sage','616b67'),('beige','b7ad97'),('navy','142432'),('petrol','29525e'),('russet','803127'),('people','be8a64'),('umber2','956847'),('stonecap','cec7bb')]:
        base(k,'广场 · '+k,c,0,.816)
    for i,c in enumerate(['57703a','354f2a','657e39','849352','899643','a9a852','50623b']):
        m,g,bs,out=base('tree'+str(i),'树叶 · %d'%i,c,0,.81)
        tr=g.nd('BsdfTranslucent',565,-113,{0:rgba(c,1.293)})
        m0=g.nd('MixShader',842,193,{0:.211,1:bs.outputs[0],2:tr.outputs[0]})
        g.inp(out,0,m0.outputs[0])
def podium():
    # cut-stone layered base, lit by a separate matte studio floor
    for w,d,z,h,m,r in [(197.429,129.429,-4.764,.472,'finish',.121),(199.543,131.543,-4.317,.492,'basalt',.16),(199.389,131.389,-3.897,.122,'brass',.036),(199.51,131.51,-3.792,.269,'finish',.049)]:
        box(71,0,z,w,d,h,m,r)
def studio():
    box(71,0,-5.366,3460,3460,.569,'studio')
def soil(old=False):
    box(71,0,-3.546,198.739,130.727,3.387,'field' if old else 'granite',.126)
    box(71,0,-.208,198.167,130.275,.205,'field' if old else 'plaza',.049)
def streetwalk(old=False):
    m='road' if old else 'granite'
    box(-9.376,0,-.03,36.483,8.28,.038,m)
    if not old:box(79.19,-49.127,-.025,9.573,31.003,.033,m)
    for s in SIG:
        box(-9.522,s*4.133,.006,36.327,.196,.056,'ash')
        if not old:box(79.22+s*4.821,-49.221,.006,.172,30.544,.053,'ash')
def plaza():
    # +Y station side is lower than the portal terrace
    x0=71
    y0=(-65.117+45.786)/2
    box(71,y0,-3.551,198.694,110.983,3.336,'basalt',.117)
    box(71,y0,-.239,198.713,110.953,.228,'plaza',.062)
    for s in SIG:
        box(71+s*99.294,y0,-.601,.148,110.797,.571,'granite')
    box(71,55.341,-3.587,198.688,19.943,.343,'plaza',.062)
    # Station steps, separated into two flights with a landing.
    for i in range(22):
        f=45.402+i*.458+(.969 if i>=11 else 0)
        h=-.019-i*.1466
        box(X,f,-3.257,41.636,.542,h+3.257,'granite',.016)
        box(X,f+.235,h-.036,41.644,.061,.034,'stonecap',.008)
        for j in range(-9,10):
            box(X+j*2.17+(.57 if i%2 else 0),f,h-.003,.014,.515,.006,'basalt')
        if i==10:box(X,f+.719,-3.257,41.624,1.143,h+3.257,'granite')
    for k in (-2,-1,0,1,2):
        x=X+k*10.247
        for m in [0,1]:
            y=45.392+m*(11*.458+.969)
            z=-m*11*.1466
            for i in range(4):
                col(x,y+i*1.622,z-i*.523,.044,.957,'iron',8)
            beam((x,y-.13,z+.934),(x,y+5.159,z-.689),.047,'iron',8)
        beam((x,50.399,-.642),(x,51.364,-.642),.044,'iron',8)
    for x,w in ((15.03,86.543),(135.09,70.097)):
        box(x,45.943,-3.394,w,.657,3.596,'granite',.097)
        box(x,45.938,.185,w,.839,.19,'basalt',.042)
        for i in range(round(w/2.347)+1):
            col(x-w*.5+i*w/round(w/2.347),45.934,.274,.047,.943,'iron',7)
        for z in (.659,1.162):box(x,45.94,z,w,.086,.073,'iron',.015)
    for j in range(3):
        box(2.591+j*.333,0,-.16,.389,32.367,.166+j*.044,'granite',.012)
    # large squares, cut bands, narrow slot drains and metal details at the doors
    for x in (-22.13,-12.19,-2.218,27.112,56.136,63.78,94.4,109.04,132.34,148.012,164.358):
        for y,dy in ((-56.31,17.43),(-38.91,17.43),(36.577,16.717)):
            for side in SIG:box(x+.244*side,y,-.019,.11,dy,.013,'granite')
        if x<0 or x>146:box(x,0,-.018,.142,60.226,.012,'basalt')
    for y in (-60.87,-47.08,-36.211,43.641):
        box(71,y,-.018,196.763,.077,.012,'basalt')
        for s in SIG:box(71,y+.221*s,-.017,196.716,.153,.012,'granite')
    for y in (-25.771,-16.113,-7.78,7.78,16.113,25.771):
        box(-12.273,y,-.018,31.46,.119,.012,'granite')
    for x,y in [(4.445,0),(4.515,11.644),(4.577,-11.66)]:
        for i in range(4):
            box(x-i*.114,y,.091,.096,3.223,.013,'iron')
def corner_lamp():
    m='iron'
    lathe(0,0,[(0,.213),(.072,.227),(.19,.163),(.728,.147),(.998,.122),(1.288,.088),(5.494,.074),(5.622,.117),(5.669,.096),(5.946,.06)],m,10)
    for j in SIG:
        pts=[(j*(1.12-1.123*cos(i*.195)),0,5.206+1.113*sin(i*.195)) for i in range(14)]
        sweep(pts,.049,'iron',7)
        x,y,z=pts[-1]
        lathe(x,y,[(z-.283,.357),(z-.218,.357),(z-.142,.278),(z-.097,.093),(z+.053,.066)],'iron',14)
        lathe(x,y,[(z-.399,.202),(z-.337,.282),(z-.279,.283)],'chalk',14)
    ball(0,0,5.961,.092,'brass')
def plaza_seat(w):
    for k in SIG:
        box(k*w*.39,0,.008,.217,.686,.436,'granite',.061)
    for i in range(5):
        box(0,(i-2)*.157,.43,w,.144,.066,'wood',.014)
    for x in (-.44*w,.44*w):
        for j in range(5):col(x,(j-2)*.157,.494,.014,.006,'iron',6)
def bollard():
    lathe(0,0,[(0,.142),(.046,.143),(.052,.108),(.083,.107),(.913,.092),(.926,.114),(.972,.103),(1.026,.054)],'iron',10)
    for i in (.775,.932):col(0,0,i,.098,.034,'silver',10)
def railing_run(w,h=1.041):
    n=ceil(w/.146)
    for i in range(n+1):
        x=w*(i/n-.5)
        t=.018 if i%8 else .035
        col(x,0,.009,t,h,'wrought',6)
        if i%2==0:col(x,0,h-.012,t*1.49,.103,'iron',6,.001)
        if i%8==0:ball(x,0,h,.055,'wrought',6)
    for z in (.134,h-.122):box(0,0,z,w,.065,.052,'iron')
def burial_garden():
    # a foreground of turf, paths, memorial markers and a simple iron enclosure at the east end
    for l in SIG:
        u=[off(C,l*rad(a),26.782) for a in range(11,92,4)]
        v=[off(C,l*rad(a),36.752) for a in range(11,92,4)]
        if l>0:u=u[:14];v=v[:14]
        arr=u+v[::-1]
        poly_z(arr,-.01,.18,'moss')
        poly_z(arr,.169,.123,'grass')
        for a,b in cyc(arr):slab(a,b,.003,.274,.316,'granite',.038)
        for a,b in range2(v):
            with local(*mp(a,b,.5),.304,angle(a,b)):railing_run(dist(a,b),1.318)
        for a,b in [(u[0],v[0]),(u[-1],v[-1])]:
            with local(*mp(a,b,.5),.304,angle(a,b)):railing_run(dist(a,b),1.309)
        for i in range(8 if l<0 else 5):
            a=l*rad(15+i*8.866)
            q=off(C,a,30.483)
            with local(*q,.29,ang_for_out(a)):
                box(0,0,0,1.043,2.179,.091,'in',.034)
                box(0,1.0,.088,.907,.29,.186,'ash',.031)
                if i%4==1:
                    box(0,1,.218,.664,.194,.863,'granite',.044)
                else:
                    box(0,1,.219,.137,.169,1.082,'trim',.024)
                    box(0,1,.942,.673,.165,.148,'trim',.031)
def pole(t):
    col(0,0,-.001,.152,.162,'iron',9)
    col(0,0,.14,.058,12.269,'silver',9,.034)
    ball(0,0,12.423,.092,'brass',7)
    for i in range(14):
        for j in range(26):
            def p(u,v):
                return (u*.15+v*.013*(.23+u*.041),.188*sin(u*.672+v*.269)*u/14,12.197-.218*v-.112*u/14+.056*cos(u*.541+v*.46))
            poly3([p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)],['chalk','anura'][(int(i>=7)+t)%2])
def casual_person(j):
    # Human scale figures; neutral poses, walking, waiting, taking in the building.
    coat=['coat','caramel','anura','navy','sage','indigo','jacket','petrol','beige','coat','russet','navy'][j%12]
    pants=['navy','basalt','indigo','coat'][j%4]
    color=['people','umber2','caramel','skin'][j%4]
    hair=['coat','oak','whiteoak','basalt','coat'][j%5]
    active=j%3!=0
    for l in SIG:
        f=1 if j%2 else -1
        a=(l*.098,0,.886)
        b=(l*.119,-.062+l*f*.108 if active else .0,.475)
        c=(l*.127,l*f*.228 if active else -.022*j/9,.112)
        beam(a,b,.101,pants,8,.079,True)
        ball(*b,(.078,.086,.089),pants,7)
        beam(b,c,.081,pants,7,.057,True)
        ball(c[0],c[1]-.058,.064,(.071,.143,.062),'black' if j%2 else 'beige',8)
    stack([[(a*r,b*r*.714,h) for a,b in circle(12)] for h,r in [(.723 if j%3 else .592,.222 if j%3 else .25),(.896,.218),(1.101,.183),(1.319,.218),(1.407,.24),(1.466,.163),(1.494,.115)]],coat,True)
    col(0,0,1.41,.067,.161,color,8)
    with local(0,-.012,1.612,rx=-.18 if j%4==3 else .133):
        ball(0,0,0,(.108,.117,.134),color,9)
        ball(0,.024,.049,(.114,.114,.113),hair,9)
        ball(0,-.111,-.008,(.017,.026,.026),color,6)
        if j%3==2:ball(0,.078,-.07,(.12,.101,.161),hair,8)
        if j==3 or j==6:
            col(0,0,.035,.12,.082,coat,10,.104)
            ball(0,-.053,.031,(.145,.174,.022),coat,9)
    for l in SIG:
        a=(l*.192,0,1.381)
        b=(l*.242,-.036-l*.093 if active else 0,1.066)
        if j%6==3:
            b=(l*.281,-.241,1.263);p=(l*.094,-.294,1.536)
            box(0,-.318,1.489,.151,.031,.108,'black',.008)
        elif active:p=(l*.237,-.13-l*.211,.818+l*.061)
        else:p=(l*.227,-.053,.79)
        beam(a,b,.088,coat,8,.069,True)
        ball(*a,.088,coat,8);ball(*b,.069,coat,7)
        beam(b,p,.068,coat,7,.046,True)
        ball(*p,(.042,.052,.076),color,7)
    if j%4==2:
        box(0,.198,.949,.369,.219,.483,'oak',.06)
        for l in SIG:beam((l*.167,.238,1.291),(l*.153,-.087,1.482),.03,'oak',6)
    if j%3==1:orbit(0,0,1.447,.152,.053,'red' if j%2 else 'beige',10,5)
def tree(seed):
    # crowns of leaf sprays on a branching skeleton. A few trees only, to keep elevations legible.
    rng=random.Random(seed+89)
    col(0,0,-.016,1.621,.167,'granite',18)
    col(0,0,.144,1.427,.035,'field',18)
    lathe(0,0,[(.126,.252),(.461,.173),(1.583,.14),(3.149,.113),(5.623,.084),(8.467,.037)],'bark',9)
    for i in range(17):
        a=i*2.399+seed
        r=2.987*(1-(i/18)**2)*rng.uniform(.67,1.087)
        p=(0,0,2.683+i*.315)
        m=v2(off((0,0),a-.272,r*.454),p[-1]+1.386)
        q=v2(off((0,0),a,r*.903),p[-1]+rng.uniform(1.723,2.483))
        beam(p,m,.09,'bark',6,.064);beam(m,q,.067,'bark',6,.036)
        for j in range(7):
            b=a+2.76*j
            origin=mp(m,q,rng.uniform(.307,1))
            tip=v2(off(origin,b,rng.uniform(.62,1.348)),origin[-1]+rng.uniform(.276,1.151))
            beam(origin,tip,.029,'bark',5,.005)
            tone=clamp((tip[-1]-2.7)/7,0,1)
            for _ in range(83):
                t=tau*rng.random()
                v=rng.uniform(-1,1)
                R=(rng.random()**.333)*.971
                k=R*sqrt(1-v*v)
                x=tip[0]+k*cos(t);y=tip[1]+k*sin(t);z=tip[2]+v*R
                h=cos(t);w=sin(t);s=rng.uniform(.097,.185)
                mat='tree'+str(int(clamp(rng.gauss(1.14+tone*2.72,1.49),0,6)))
                poly3([(x-h*s,y-w*s,z-.58*s),(x+w*.61*s,y-h*.61*s,z),(x+h*s,y+w*s,z+v*s),(x-w*.61*s,y+h*.61*s,z+.1*s)],mat)
def model_finial():
    col(0,0,-.013,2.902,.227,'basalt',8,rot=pi/8)
    col(0,0,.207,2.53,.159,'granite',8,rot=pi/8)
    with local(z=.354):capstone()
def site():
    site_shaders()
    k='00/展台'
    part(k,'展台 · 石板与金属压条',podium,life=0,stage=0)
    part(k,'展台 · 摄影地面',studio,life=0,stage=0)
    part('01/前身与场地','夯土与碎石 · 地形示意',soil,(True,),life=(313,1848),stage=1)
    part('01/前身与场地','西侧 · 通向旧堂',streetwalk,(True,),life=(873,1360))
    part('02/场地','近代石铺场地 · 示意',soil,(False,),life=(1848,1971))
    part('02/场地','西侧与南侧 · 通行带',streetwalk,(False,),life=(1848,1971))
    part('00/广场','广场与车站一侧的台阶',plaza,life=1971,stage=0)
    part('00/广场','东端 · 纪念园与铁艺',burial_garden,life=1971,stage=0)
    part('00/广场','西广场 · 十字花装置',model_finial,(),(-20.654,-22.764),.295,1980,0)
    for xy in [(-16.2,-39.66),(-16.2,36.44),(-16.2,12.37),(34.116,-52.68),(56.547,-52.68),(103.127,-52.68),(127.516,-52.68),(152.52,-41.81),(156.137,32.021),(5.313,40.887),(49.227,40.887)]:
        part('00/广场','双头灯杆',corner_lamp,(),xy,0,1971,0)
    for x in np.arange(2.476,67,2.24):part('00/广场','路桩',bollard,(),(float(x),-58.491),0,1971,0)
    for x in (-17.06,30.13,54.496,101.599,130.36,151.39):
        for s in SIG:
            part('00/广场','广场长椅',plaza_seat,(3.51,),(x+2.94*s,-50.68 if x>0 else 37.139),.0,1971,0)
    for j,(x,y) in enumerate([(53.263,-38.294),(54.483,-40.536),(102.22,-41.726),(103.37,-39.469),(-5.217,28.324),(-7.554,29.133)]):
        part('00/广场','红白挂旗 · 尺度示意',pole,(j%2,),(x,y),.53,1971,0)
    for j,(x,y) in enumerate([(-19.13,30.13),(-19.29,-46.42),(16.38,-51.77),(31.3,-55.65),(44.7,-55.65),(115.2,-55.13),(140.712,-47.12),(153.74,-32.2),(159.582,21.72),(21.17,38.76),(40.45,36.44)]):
        part('00/广场植栽','庭树 %02d'%j,tree,(j%3,),(x,y),.643*j,1971,0,.76,scale=1-.086*(j%4))
    rng=random.Random(1511)
    index=0
    for x,y,rx,ry,n0 in [(-9,-4,14,19,31),(X,-50.49,19.25,6.811,24),(X,43.472,15.3,1.56,11),(34.431,-32.73,17.114,3.023,9),(45.27,33.264,12,2.681,8),(124.45,-42.17,12.131,4.73,8),(-16.211,-24.236,2.257,1.652,6),(-13.378,26.63,3.853,3.346,9)]:
        spots=[]
        for i in range(n0):
            for _ in range(24):
                pt=(x+rng.uniform(-rx,rx),y+rng.uniform(-ry,ry))
                if pt[0]<5 and pt[0]>-1.89:continue
                if min([dist(pt,b) for b in spots]+[4])>.842:break
            t=rng.randrange(12)
            scale=rng.uniform(.919,1.072)
            spots.append(pt)
            index+=1
            part('00/比例人物','广场行人 · %03d'%index,casual_person,(t,),pt,rng.uniform(0,tau),1996,18,i/n0,scale=scale)
    log('Site',len(PARTS))
# Stone rainwater spouts, interpreted from the cathedral workshop's descriptions of the medieval
# monsters and 19th-century horned dragon. Explicit stone chute, thin lips, carved wings & paw pads.
# Form and precise installation points are illustrative. They are not individual survey records.
def stone_spout(kind=0):
    dark='spoutShadow'
    m='spoutStone' if kind!=2 else 'spoutLava'
    mm='spoutPale' if kind!=2 else 'spoutLavaPale'
    fm='spoutStone' if kind!=2 else 'spoutLava'
    # local -Y is downhill
    def fang(p,q,a,b,mat=m):
        return beam(p,q,a,mat,9,b,True)
    def tendon(pts,t,mat=m):return sweep(pts,t,mat,8,False,True,(0,0,1))
    def ellipse(x,y,z,a,b,c,mat=m,n=12):ball(x,y,z,(a,b,c),mat,n,8)
    def body(profile,mat=m,N=20):
        stack([[(a*cos(t),-d,z+b*sin(t)) for t in (tau*i/N for i in range(N))] for d,z,a,b in profile],mat,True)
    box(0,.113,-.297,.517,.602,.621,dark,.055)
    box(0,-.122,-.135,.528,.828,.215,m,.046)
    body([(.009,-.058,.265,.31),(.342,-.149,.263,.282),(.492,-.207,.272,.254),
        (.712,-.218,.238,.209),(.87,-.157,.266,.221),(1.135,-.142,.277,.253),
        (1.232,-.118,.228,.267),(1.344,-.037,.204,.18),(1.426,.017,.203,.17)])
    box(0,-.56,.067,.196,1.46,.052,dark,.017)
    for l in SIG:beam((.143*l,.08,.115),(.143*l,-1.326,.066),(.098,.176),mm)
    # the cheek is undercut so that a ring of shadow reads through the open mouth
    body([(1.219,.011,.19,.156),(1.362,.036,.258,.208),(1.486,.063,.269,.208),
          (1.624,.036,.231,.158),(1.73,-.005,.197,.118),(1.813,-.023,.185,.086),
          (1.858,-.037,.155,.063),(1.872,-.064,.124,.035)],m)
    body([(1.291,-.139,.138,.147),(1.463,-.205,.228,.107),(1.608,-.241,.187,.08),
          (1.742,-.256,.169,.068),(1.799,-.247,.113,.044)],mm)
    ellipse(0,-1.506,-.146,.191,.144,.122,'black')
    ellipse(0,-1.676,-.214,.111,.158,.028,dark)
    for side in SIG:
        def p(x,y,z):return (x*side,-y,z)
        ellipse(*p(.179,1.537,-.031),.089,.156,.137,m)
        for j in range(4):
            q=p(.198+.017*j,1.604-j*.027,.089+j*.019)
            u=p(.261+.008*j,1.436-j*.015,.044+j*.024)
            v=p(.237+.003*j,1.317-j*.027,-.062+j*.046)
            tendon([q,u,v],.022-.0016*j,mm)
        ellipse(*p(.149,1.595,.108),.069,.063,.056,dark)
        ellipse(*p(.173,1.644,.113),.041,.039,.033,mm)
        ellipse(*p(.185,1.677,.119),.012,.016,.021,dark)
        tendon([p(.008,1.726,.097),p(.114,1.609,.18),p(.181,1.53,.19),p(.266,1.393,.141)],.041,mm)
        ellipse(*p(.101,1.83,.011),.076,.053,.046,mm)
        ellipse(*p(.106,1.876,.016),.021,.014,.013,dark)
        for j in range(3):
            fang(p(.153,1.594+.086*j,-.077),p(.138,1.62+.081*j,-.145-.016*j),.026,.003,mm)
        fang(p(.143,1.678,-.246),p(.165,1.72,-.133),.033,.012,mm)
        if kind:
            # two backward horns and voluted tips
            pts=[p(.161,1.404,.174),p(.265,1.339,.277),p(.338,1.223,.357),p(.371,1.13,.444),
                 p(.354,1.078,.528),p(.322,1.101,.612)]
            rs=[.104,.092,.071,.051,.029,.003]
            for j in range(len(pts)-1):
                fang(pts[j],pts[j+1],rs[j],rs[j+1],mm)
                if j<3:ellipse(*pts[j],rs[j]*1.048,rs[j]*1.061,rs[j]*1.173,mm)
        else:
            fang(p(.165,1.433,.133),p(.293,1.303,.342),.103,.021,mm)
            for j in range(4):
                u=p(.227,1.534-j*.052,.093-j*.042)
                v=p(.311,1.201-j*.047,.12-j*.079)
                fang(u,v,.069,.018,mm)
        # bent front legs and three talons
        for j in (0,1):
            y=.385+.749*j
            elbow=p(.328,y-.083,-.342-.091*j)
            paw=p(.299,y+.221,-.394-.074*j)
            shoulder=p(.198,y-.127,-.126)
            ellipse(*shoulder,.123,.2,.176,m)
            fang(shoulder,elbow,.128,.103,m)
            ellipse(*elbow,.108,.123,.114,m)
            fang(elbow,paw,.086,.064,m)
            ellipse(*paw,.086,.106,.071,mm)
            for t in (-1,0,1):
                q=p(.296+t*.048,y+.314,-.417-.08*j-.009*abs(t))
                fang(p(.296+t*.037,y+.24,-.397-.077*j),q,.036,.023,mm)
                fang(q,p(.283+t*.047,y+.328,-.474-.072*j),.026,.003,mm)
        if kind:
            # fan of stone with four scalloped segments
            a=p(.207,.962,-.134);b=p(.39,.782,.279)
            tendon([a,p(.368,.994,.088),b,p(.343,.125,.425)],.046,mm)
            for j in range(4):
                q=p(.374+.015*j,.125+.152*j,.423-.146*j)
                r=p(.376+.015*j,.192+.152*j,.291-.146*j)
                t=p(.374+.015*j,.125+.152*(j+1),.423-.146*(j+1))
                poly3([b,q,r,t],fm);poly3([b,t,a],fm)
                fang(b,t,.041,.012,mm)
                tendon([q,r,t],.014,mm)
        else:
            for j in range(5):
                y=.514+.112*j
                tendon([p(.121,y,.076),p(.284,y+.08,-.084),p(.231,y+.113,-.257)],.036,mm)
    # guard bands and small iron drain
    beam((0,.12,.094),(0,-1.307,.041),.059,'iron',12)
def waterspouts():
    for key,col0,label in [('spoutLava','494646','玄武岩'),('spoutLavaPale','5e5a55','玄武岩 · 凸棱'),('spoutShadow','333236','阴刻'),('spoutStone','847a69','细砂岩'),('spoutPale','928571','细砂岩 · 凸棱')]:
        stone(key,'出水兽 · '+label,col0,7,.52,.827)
    for l in SIG:
        for i in (3,4,5,6,7,10,11,12,13):
            x0=XC[i]
            d=1300 if i>=10 else 1848
            k='08/'+('东部' if i>=10 else '长堂')
            pos=(x0,l*(W+3.541))
            a=0 if l<0 else pi
            if i==5 and l>0:
                part('02/历史石雕','北侧廊 · 早期出水兽示意',stone_spout,(0,),pos,a,(d,1997),2,.738,z=19.884,scale=.94)
                part(k,'北侧廊 · 双角龙出水兽 1996/97',stone_spout,(2,),pos,a,1997,8,.751,z=19.884,scale=.94)
            else:
                part(k,unitsig(l)+'侧廊 · 石雕出水兽',stone_spout,((i+1)%2 if d==1848 else 0,),pos,a,d,8,.75,z=19.884,scale=.94)
    for i,f in enumerate(FANS):
        pos=off(C,f,22.489)
        part('08/放射肋系','东端 · 回廊出水兽',stone_spout,(0,),pos,ang_for_out(f),1300,8,.681,z=19.901,scale=.701)
    for i,ang in enumerate(CAPANGLES):
        if i==3:continue
        pts=capplan(i)
        for j in (2,3):
            if (i==0 and j==2) or (i==6 and j==3):continue
            f=ang+(-1 if j==2 else 1)*pi/8
            loc=off(pts[j],f,1.539)
            part('05/礼拜堂 %02d'%(i+1),'礼拜堂 · 石雕出水兽',stone_spout,(0,),loc,ang_for_out(f),1300,5,.773,z=19.868,scale=.608)
# The public route counts 533 steps. The division and stair runs are a diagram; the two forms
# are the stone spiral within the tower and a steel stair up to the viewing platform.
STONE_STEPS=386
STEEL_STEPS=533-STONE_STEPS
def tower_skin(level):
    z,t,sz=[(0,19.83,1.85),(19.83,45.09,1.673),(45.09,69.62,1.43),(69.62,84.03,1.14)][level]
    m='soot'
    half=sz*sin(pi/8);apothem=sz*cos(pi/8)
    for j in range(8):
        f=j*pi/4
        with local(*off((0,0),f,apothem),r=ang_for_out(f)):
            for a,b,proj in ((z,z+.77,.126),(z+.77,t-.442,0),(t-.442,t,.134)):
                box(0,.101-proj*.5,a,half*2+proj*.8,.205+proj,b-a,m)
            col(-sz*.361,-.051,z+.413,.128,t-z-.753,'edge',7)
            w=sz*.526
            for i in range(2):
                b=z+.95+i*(t-z-1.66)/2
                niche(0,-.043,b,w,(t-z-1.69)/2-.14,'edge',.059,m,1)
                box(0,-.086,b+2.13,.176,.041,1.46,'black')
                for s in SIG:col(.105*s,-.097,b+2.124,.028,1.472,'edge',6)
            if level==3:pin(-sz*.371,-.137,t-4.69,.28,7.84,'edge',4,1)
    if level==3:
        pin(0,0,83.68,1.176,12.06,'edge',8,2)
def tower_spiral():
    # vertical spindle, radial voussoirs, iron handrail bent to the pitch of the helix
    col(0,0,0,.162,71.623,'ash',18)
    dz=70.88/STONE_STEPS
    end=math.atan2(10.64,5.99)
    dt=tau/19
    for j in range(STONE_STEPS):
        f=end+(j-STONE_STEPS)*dt
        z=(j+1)*dz
        rmax=(1.514 if z<19.87 else 1.349 if z<45.14 else 1.136 if z<69.69 else .846)
        a=max(.748,rmax-.079)
        ts=[f-.001,f+dt*.50,f+dt+.001]
        foot=[off((0,0),angle0,rmax) for angle0 in ts]+[off((0,0),angle0,.131) for angle0 in ts[::-1]]
        poly_z(foot,z-dz-.001,dz+.001,'ash')
        if j%4==0:col(0,0,z,.169,.071,'edge',20)
        beam(v2(off((0,0),f,a),z+.913),v2(off((0,0),f+dt,a),z+dz+.913),.032,'iron',8)
        if j%3==1:
            beam(v2(off((0,0),f,a),z+.879),v2(off((0,0),f,rmax+.049),z+.879),.027,'iron')
def upper_platform():
    # central stair well left open for the metal stair
    for i in range(8):
        a=i*pi/4
        b=a+pi/4
        def q(t):
            x,y=cos(t),sin(t);k=min(3.38/(abs(x)+.0001),2.20/(abs(y)+.0001))
            return x*k,y*k
        # four rails and plate supports; tip of the viewing platform is level 97.25
        with local(r=a):
            box(0,-5.877,96.68,4.815,3.965,.569,'ash',.019)
            box(0,-4.015,96.94,3.317,1.331,.31,'ash',.019)
            rail(3.377,-5.638,97.251,1.00,'iron',0)
        p=v2(off((0,0),a+pi/8,6.183),96.41)
        r=v2(off((0,0),b+pi/8,6.183),96.41)
        beam(p,r,(.547,.529),'iron')
    for s in SIG:
        box(0,s*3.038,96.94,7.891,2.441,.31,'ash',.019)
        box(s*3.789,0,96.94,1.051,3.766,.31,'ash',.019)
    for i in range(8):
        with local(r=i*pi/4):
            for b,t,w in [(70.545,70.875,7.446),(96.422,96.803,6.446),(96.803,97.25,6.57)]:
                r=7.824 if b>90 else 8.22
                box(0,-r,b,w,.819,t-b,'edge')
def steel_stair():
    z=70.88;dz=(97.25-z)/STEEL_STEPS
    n=0
    # iron cage and X stays around an open well
    for l in SIG:
        for v in SIG:
            x=3.227*l;y=1.749*v
            box(x,y,z,.198,.198,26.378,'iron',.021)
            box(x,y,z,.31,.31,.434,'lead2',.024)
        for i in range(5):
            b=z+i*5.26
            for v in SIG:
                beam((l*3.233,v*1.761,b),(l*3.233,-v*1.761,b+5.26),(.071,.074),'iron')
                beam((3.232*v,l*1.762,b),(3.232*-v,l*1.762,b+5.26),(.082,.083),'iron')
        for i in range(11):box(0,l*1.768,z+i*2.612,6.68,.196,.133,'iron')
    for i in range(10):
        sign=(-1)**i
        count=14 if i in (0,4,8) else 15
        rise=count*dz;run=4.034;inc=run/count
        y=sign*.846
        box(-sign*2.617,0,z-.121,1.291,3.343,.12,'iron',.028)
        for j in SIG:
            beam((-sign*2.026,y+j*.654,z-.195),(sign*2.026,y+j*.654,z+rise-.186),(.107,.204),'iron')
            beam((-sign*2.026,y+j*.651,z+1.09),(sign*2.026,y+j*.651,z+rise+1.09),.046,'lead2',8)
        for k in range(count):
            x=sign*((k+.5)*inc-run/2)
            h=z+dz*(k+1)
            box(x,y,h-.075,inc+.027,1.326,.074,'lead2',.011)
            box(x-.48*sign*inc,y,h-.035,.029,1.334,.033,'seam')
            for j in SIG:
                box(x,y+j*.657,h,.029,.031,1.042,'iron')
            n+=1
        z+=rise
    box(-2.575,0,z-.129,1.322,3.375,.131,'iron')
    for l in SIG:
        box(0,l*1.872,z,.087,.087,1.138,'iron')
        box(-.103,l*1.872,z+1.113,6.391,.068,.071,'iron')
        for i in range(25):box(-3.273+i*.258,l*1.869,z,.048,.052,1.108,'iron')
    assert n==STEEL_STEPS
def ascent():
    for l in SIG:
        c=(TX,l*TY)
        k='14/'+unitsig(l)+'塔'
        for idx in range(4):
            section=13 if idx<=1 else 14
            age=(1380 if idx==0 else 1449) if l<0 and idx<2 else (1868 if idx<2 else 1876)
            part(str(section)+'/'+unitsig(l)+'塔',unitsig(l)+'塔 · 螺梯外壳 %d'%(idx+1),tower_skin,(idx,),(9.09 if l<0 else 5.87,l*26.56),0,age,section,.421+.093*idx)
        part(k,unitsig(l)+'塔 · 登塔平台',upper_platform,(),c,0,1876,14,.73)
        part(k,unitsig(l)+'塔 · 八角层金属梯',steel_stair,(),c,0,1876,14,.762)
        part(k,unitsig(l)+'塔 · 内部石螺梯',tower_spiral,(),(9.09 if l<0 else 5.87,l*26.56),0,1876,14,.638)
# Selected shorter chapters within the long periods of use. The cage and the Baroque shrine
# setting share the same centre. Their proportions and carving use independent interpretations.
def grille_panel(w,h,baroque=False):
    m='bronze' if baroque else 'iron'
    n=round(w/.154)
    for i in range(n+1):
        x=w*(i/n-.5)
        box(x,0,0,.019,.024,h,m)
        for z in (.153,h-.177):ball(x,0,z,.027,'brass',8)
        if i==n:break
        if i%2==0:
            for z in (.311,h-.307):
                ring(x+w*.5/n,-.021,z,.075,.013,'brass',16,5,1.4)
        if baroque:
            for s in SIG:
                t=.57 if s==1 else h-.57
                a=pi if s==1 else 0
                pts=[(x+w*.5/n+.074*cos(a+.2*j),t+.159*sin(a+.2*j)) for j in range(17)]
                trim(pts,-.014,.012,'brass',6)
    for z in (0,.14,h-.18,h-.018):box(0,0,z,w+.042,.05,.031,m)
def shrine_screen(baroque=False):
    for i in range(4):
        w,d=(2.898,1.027) if i%2==0 else (2.054,1.449)
        with local(r=i*pi/2):
            with local(0,-d,1.081):grille_panel(w,2.092,baroque)
            if not baroque:
                col(-w*.5,-d,0,.062,3.34,'iron',8)
                box(0,-d,.042,w,.069,1.04,'oak',.028)
                for j in range(7):
                    niche((j-3)*w/7,-d-.051,.124,w/8,.754,'brass',.013,None,1)
                beam((-w*.5,-d,3.184),(0,0,3.926),.046,'iron',7)
                flower(-w*.5,-d,3.23,.391,'brass')
                continue
            box(0,-d,0,w+.393,.315,1.091,'marble',.025)
            box(0,-d-.163,.269,w-.343,.047,.598,'porphyry',.017)
            for h in (.069,.19,.904,1.063,3.083,3.296):
                box(0,-d,h,w+.522,.422,.083,'marble' if h in (.069,.904,3.083) else 'cream',.012)
            for j in range(7):
                t=(j-3)*w/8
                ball(t,-d-.176,3.191,(.043,.047,.053),'gold',8)
            with local(-w*.5,-d):
                box(0,0,.02,.467,.467,1.017,'cream',.045)
                lathe(0,0,[(1.042,.214),(1.134,.236),(1.166,.207),(1.254,.162),(2.827,.139),
                            (2.889,.198),(2.926,.212),(3.101,.237)],'porphyry',18,sm=True)
                for h in (1.084,1.198,1.27,2.856,2.93,3.112):orbit(0,0,h,.193,.031,'brass',20)
                for j in range(8):
                    f=j*pi/4;leaf(.149*cos(f),.149*sin(f),2.834,.219,f,'cream',True)
                box(0,0,3.332,.427,.431,.129,'marble',.014)
                lathe(0,0,[(3.435,.181),(3.511,.108),(3.572,.182),(3.703,.202),(3.837,.137),(3.889,.194),(4.079,.045)],'cream',16)
                flower(0,0,4.002,.297,'brass')
            for r in (w*.326,w*.267):
                pts=[(r*cos(t*pi/23),3.38+.426*(r/(w*.326))*sin(t*pi/23)) for t in range(24)]
                trim(pts,-d-.08,.059,'cream',7)
            ring(0,-d-.174,3.624,.222,.04,'brass',36,8,1.32)
            col(0,-d-.175,3.48,.026,.328,'gold',8)
            box(0,-d-.186,3.673,.186,.047,.049,'gold')
    if baroque:
        box(0,0,3.118,3.181,2.306,.247,'marble',.051)
        box(0,0,3.342,3.153,2.257,.117,'cream',.023)
        for j in range(3):
            size=1-j*.033
            with local((j-1)*.71,0,3.461,r=-pi/2+.263*(1-j),s=size):
                effigy(0,0,0,1.281,'cream',j+4,1)
                col(0,0,1.23,.121,.073,'brass',9)
                for t in range(6):col(.107*cos(pi*t/3),.107*sin(pi*t/3),1.283,.029,.093,'brass',6,.002)
    else:
        flower(0,0,3.843,.43,'brass')
def shelter_crate(w,d,h,closed=True):
    for i in range(4):
        length,depth=(w,d) if i%2==0 else (d,w)
        if i==2 and not closed:continue
        with local(0,0,0,i*pi/2):
            n=ceil(length/.161)
            for j in range(n):
                x=length*((j+.5)/n-.5)
                box(x,-depth*.5,0,length/n-.004,.059,h,'wood' if j%7!=2 else 'oak',.003)
            for z in [.072,h*.33,h*.66,h-.139]:
                box(0,-depth*.5-.046,z,length+.111,.075,.102,'oak',.008)
                for l in SIG:ball(l*length*.398,-depth*.5-.09,z+.047,.017,'iron',7)
            for j in range(3):
                s=(-1)**j
                beam((s*length*.467,-depth*.5-.092,j*h/3+.1),(-s*length*.467,-depth*.5-.092,(j+1)*h/3-.071),(.042,.088),'wood')
    box(0,0,h,w+.067,d+.064,.062,'wood',.016)
    box(0,0,0,w,d,.056,'oak')
def bags():
    rng=random.Random(1939)
    for i in range(4):
        with local(r=i*pi/2):
            w,d=(6.03,1.823) if i%2==0 else (3.51,3.104)
            n=round(w/.586)
            for j in range(5):
                for k in range(n-j//2):
                    x=(k-(n-j//2-1)*.5)*w/n
                    y=-d+rng.uniform(-.039,.039)
                    z=.124+j*.209+rng.uniform(-.023,.023)
                    with local(x,y,z,rng.uniform(-.106,.113)):
                        ball(0,0,0,(.365,.262,.146),'sacking',11,7)
                        box(0,0,-.054,.517,.394,.109,'sacking',.041)
                        col(.31,.036,.084,.047,.047,'rope',7,.066)
def milestones():
    stone('porphyry','褐红斑岩','8b463a',7,.78,.41)
    stone('sacking','粗麻布 · 保护砂袋','ab936f',7,.29,.943)
    pos=(139.42,0)
    part('02/轴线小堂','中世纪 · 圣龛护栅示意',shrine_screen,(False,),pos,0,(1322,1690),2,.646)
    part('02/轴线小堂','约 1690 · 巴洛克大理石龛室示意',shrine_screen,(True,),pos,0,(1690,1889),2,.632)
    k='02/战时保护'
    part(k,'高祭坛 · 木质围护示意',shelter_crate,(5.42,2.947,2.509),(118.508,0),-pi/2,(1939,1948),2,.483,z=.493)
    part(k,'高祭坛 · 砂袋示意',bags,(),(118.508,0),-pi/2,(1939,1948),2,.534,z=.493)
    positions=[(x,-M) for x in XC[10:]]+APSE[1:-1]+[(x,M) for x in XC[10:][::-1]]
    for i,c in enumerate(positions):
        f=pi/2 if i<4 else -pi/2 if i>=10 else angle(c,C)
        fac=.639 if 4<=i<10 else .929
        p=off(c,f,fac*1.211+.309)
        part(k,'1939 · 柱像箱护 %02d'%i,shelter_crate,(1.252,1.384,5.965,False),p,ang_for_out(f),(1939,1948),2,.261+i*.02,z=4.873)
    for j in (0,1,2):
        for i in (0,1):
            part(k,'装运文物 · 木箱示意',shelter_crate,(1.127,.798,.696),(104.+j*1.206,1.926+i*.921),.053*i,(1939,1943),2,.722,z=.302)
# A small exhibition study of 1814 & 1816. All strokes are new vector paths on 20 sheets,
# derived from the west elevation in this file. This is not a facsimile or a period interior.
def vellum_mat(key,idx):
    m,g,bs,out=base(key,'羊皮纸 · '+str(idx),['d0ac6a','cda76a','d9bc79'][idx],0,.858)
    n=g.nd
    pos=n('NewGeometry',-1570,340).outputs['Position']
    gain=[.973,1.,1.066][idx]
    coarse=g.ramp(g.tex(pos,-1357,610,4.387,7,.778),-1092,622,[(.24,rgba('73451d',gain)),(.365,rgba('ad7940',gain)),(.454,rgba('c39962',gain)),(.523,rgba('d5b97e',gain)),(.647,rgba('ead198',gain)),(.774,rgba('e3bf7d',gain))])
    stain=g.ramp(g.tex(pos,-1335,254,22.87,6,.74),-1081,231,[(.26,rgba('352317')),(.403,rgba('a06430')),(.459,rgba('e3c893')),(.576,rgba('fff1d6')),(.747,rgba('f8c98d'))])
    grain=g.tex(pos,-877,-411,812,3,.735)
    patina=g.ramp(grain,-616,-273,[(.215,rgba('553010')),(.328,rgba('ad7d46')),(.492,rgba('f1d5a5')),(.715,rgba('fff0df'))])
    both=g.mix(coarse,stain,-609,482,.29,'MULTIPLY')
    g.inp(bs,0,g.mix(both,patina,-254,411,.223,'MULTIPLY'))
    g.inp(bs,'Normal',n('Bump',121,-333,{'Height':grain,'Strength':.337,'Distance':.00056}).outputs[0])
def folio_mats():
    for i in range(3):vellum_mat('pgm'+str(i),i)
    stone('sepia','墨线 · 棕褐','392416',7,.46,.88)
    stone('umbra','墨线 · 烟炱','21150c',7,.33,.82)
    stone('dilute','墨线 · 淡彩','80623f',7,.44,.926)
    stone('walnut','胡桃木工作台','4c3324',5,.669,.593)
    stone('boxwood','黄杨尺','946238',5,.343,.55)
    base('ink','墨液','181215',.116,.209)
    base('pewter','锡灰金属','70736e',.94,.344)
    base('shaft','削尖墨笔','312526',.142,.439)
FOLIO_S=4.05/157.22
def fphys(x,y,z=0):return (x*FOLIO_S,(y-78.61)*FOLIO_S,z)
def vellum(ix,side):
    rng=random.Random(1814+ix*41+side)
    yp=[-.88,12.86,22.23,33.572,46.19,60.16,71.307,84.779,103.46,129.317,158.14] if side==1 else [-.95,11.227,21.16,29.361,44.753,58.324,72.276,90.574,107.395,132.167,158.253]
    # The seam below the waist lies between the northern tower and the centre bay.
    def top(y):
        if y<=44:return -7.416 if side<0 else -7.287
        w=clamp((y-44)/24,0,1)
        x=-(7.416 if side<0 else 7.287)*(1-w)+side*1.44*w
        if y>80:x+=side*.073*(y-80)
        return x
    def limit(y):return side*(32.038-max(0,y-28)*.029-max(0,y-80)*.066)
    ya=yp[ix];yb=yp[ix+1]-.028
    a=[ya+(yb-ya)*i/38 for i in range(39)]
    pts=[]
    for y in a:pts.append((limit(y)+rng.uniform(-.112,.112),y))
    for j in range(1,24):
        w=j/24;pts.append((limit(yb)*(1-w)+top(yb)*w,yb+.009*sin(w*47)))
    for y in reversed(a):pts.append((top(y)+rng.uniform(-.031,.031),y))
    for j in range(1,24):
        w=j/24;pts.append((top(ya)*(1-w)+limit(ya)*w,ya+.012*sin(w*47+.575)))
    p=[fphys(x,y)[:2] for x,y in pts]
    poly_z(p,.00026,.00106,'pgm'+str((ix+1+side)%3 if ix%3!=0 else 1))
    for i in [0,1]:
        u=ya+.057+i*.091
        q=[fphys(x,u)[:2] for x in [limit(u),top(u)]]+[fphys(x,u+.036)[:2] for x in [top(u),limit(u)]]
        poly_z(q,.00135,0,'dilute')
    for y in a[1:-1:3]:
        x=limit(y)
        ball(*fphys(x-.147*side,y,.001384),(.0015,.0011,.000058),'dilute',6)
def manuscript(side):
    # Draw in section coordinates, projecting onto metres of vellum.
    # Filled ribbons rather than raster graphics keep even the finest mouldings editable.
    rng=random.Random(1182+side)
    n=0
    inks=['sepia','sepia','umbra','dilute','sepia']
    def stroke(pts,width=.052,mat='sepia'):
        nonlocal n
        z=.00156+(n%53)*.0000017
        n+=1
        pts=[(x+rng.uniform(-.007,.007),y+rng.uniform(-.007,.007)) for x,y in pts]
        w=width*rng.uniform(.93,1.21)*.62
        nodes=[]
        for i,(x,y) in enumerate(pts):
            first=pts[max(0,i-1)];last=pts[min(i+1,len(pts)-1)]
            dx=last[0]-first[0];dy=last[1]-first[1]
            k=w/(hypot(dx,dy)+1e-10)
            nodes.extend([fphys(x+dy*k,y-dx*k,z),fphys(x-dy*k,y+dx*k,z)])
        k=geo.vs(nodes)
        def on_sheet(p):
            x=p[0]/FOLIO_S;y=p[1]/FOLIO_S+78.61
            u=clamp((y-44)/24,0,1)
            inner=-(7.416 if side<0 else 7.287)*(1-u)+side*(1.44*u+.073*max(0,y-80))
            outer=32.038-max(0,y-28)*.029-max(0,y-80)*.066
            return (x-inner)*side>.132 and x*side<outer-.133
        fs=[(j,j+2,j+3,j+1) for j in range(k,k+len(nodes)-2,2)
              if on_sheet(nodes[j-k]) and on_sheet(nodes[j+2-k])]
        # Clip long ground lines passing through the split between the two sections.
        if len(nodes)==4 and not fs:
            a,b=pts
            p,q=on_sheet(nodes[0]),on_sheet(nodes[2])
            if not p and not q:
                geo.v[k:]=[];return
            lo,hi=(a,b) if p else (b,a)
            for _ in range(12):
                mid=mp(lo,hi,.5)
                if on_sheet(fphys(*mid)):lo=mid
                else:hi=mid
            for e in (0,1):
                idx=e if not p else e+2
                xyz=Vector(nodes[idx])+Vector(fphys(*lo))-Vector(fphys(*(a if not p else b)))
                geo.v[k+idx]=tuple(xyz)
            fs=[(k,k+2,k+3,k+1)]
        geo.faces(fs,mat)
    def L(x,y,x1,y1,w=.042,m='sepia'):stroke([(x,y),(x1,y1)],w,m)
    def V(x,b,t,w=.043,m='sepia'):L(x,b,x,t,w,m)
    def H(x,w,y,t=.044,m='sepia'):L(x-w/2,y,x+w/2,y,t,m)
    def roundel(x,y,r,w=.046,m='sepia',k=0):
        pts=[]
        for j in range(43):
            t=tau*j/42
            rad0=r if k==0 else r*(.799+.201*cos(k*t))
            pts.append((x+rad0*cos(t),y+rad0*sin(t)))
        stroke(pts,w,m)
    def carved(x,y,r,k=4):
        roundel(x,y,r,.059,'umbra')
        roundel(x,y,.906*r,.038,'sepia')
        roundel(x,y,.792*r,.057,'sepia',k)
        if r>.68:
            for i in range(k):
                f=i*tau/k
                roundel(x+.534*r*cos(f),y+.534*r*sin(f),r*.209,.033,'sepia',3)
            roundel(x,y,.18*r,.039,'dilute')
    def archline(x,y,w,h,extra):
        stroke(apath(x,y,w/2,h,extra,14),.049)
    def pennant(x,y,w,h,ornate=0):
        for i in range(3 if ornate else 2):
            d=i*min(.19,w*.088)
            stroke([(x-w*.5+d,y),(x,y+h-d*2.41),(x+w*.5-d,y)],.055 if i else .083,'umbra' if not i else 'sepia')
        for j in range(1,8 if ornate else 5):
            u=j/(8 if ornate else 5)
            for l in SIG:
                x0=x+l*w*.5*(1-u);b=y+u*h
                stroke([(x0,b),(x0+w*.051*l,b+h*.01),(x0+w*.071*l,b+.038*h),(x0+l*.017*w,b+.027*h)],.041)
        if ornate:
            carved(x,y+.623*h,w*.124,6)
            for l in SIG:carved(x+l*w*.175,y+.381*h,w*.089,3)
            carved(x,y+.838*h,w*.048,3)
        V(x,y+.893*h,y+h*1.177,.061)
        for i in (.983,1.078):
            stroke([(x-.167*w,y+h*(i+.048)),(x,y+h*i),(x+.167*w,y+h*(i+.048))],.079)
    def light(x,b,t,w,h,n=4,door=0):
        s=t-h
        for i in range(4+door*3):
            d=i*(.132 if not door else .17)
            archline(x,s,w+2*d,h+d*1.28,b)
        if door:
            for j in range(4):
                yy=s+h*.209*j
                H(x,w*(1-j*.188),yy)
                for i in range(6-j):
                    xx=x+(i-(5-j)*.5)*w*.121
                    roundel(xx,yy+.495,.135,.053)
                    stroke([(xx-.124,yy+.38),(xx-.196,yy+.052),(xx+.166,yy+.052),(xx+.124,yy+.378)],.037)
            V(x,b,s,.139)
            for i in range(1,5):H(x,w,b+(s-b)*i/5,.064,'dilute')
        else:
            for i in range(n):
                step=w/n;u=x+(i-(n-1)*.5)*step
                archline(u,s-.19*h,.915*step,min(h*.455,step*1.207),b)
                if n>2:
                    carved(u,s-.03*h,step*.169,3)
                    for j in range(2):V(u+(j-.5)*step*.283,b,s-.179*h,.025,'dilute')
            for i in range(1,n//2+1):
                u=x+(2*i-1-n*.5)*w/n
                archline(u,s-.082*h,1.98*w/n,h*.549,s-.159*h)
                carved(u,s+.23*h,w/n*.282,4)
            carved(x,s+.626*h,min(w*.165,h*.274),6)
            for l in SIG:carved(x+l*.269*w,s+.494*h,w*.052,3)
            for i in range(1,6):H(x,w,b+i*(s-b)/6,.031,'dilute')
    def shaft(x,b,t,w):
        for j in range(7):
            off=(j-3)*.151*w
            V(x+off,b,t,.043 if j%3 else .084,inks[j%5])
        for h in (b,b+.32,t-.615,t-.37,t):H(x,w,h,.073)
        h=t-b
        for j in (0,1):
            y0=b+.389*h*j+.43
            archline(x,y0+h*.221,w*.48,w*.621,y0)
            pennant(x,y0+h*.186,w*.79,h*.135)
            for k in range(6):L(x-.213*w,y0+k*.273,x+.06*w,y0+k*.273+.417,.03,'dilute')
        pennant(x,t-.122*h,w*1.159,h*.321)
    def tower(cx):
        for i in range(-7,8):V(cx+i*1.702,.27,78,.027,'dilute')
        for level,b,t,a in [(0,0,19.8,12.26),(1,19.85,45.1,11.891),(2,45.1,69.8,10.92),(3,69.8,96.58,9.84)]:
            for y in [b+.21,b+.47,t-.66,t-.25,t]:
                H(cx,a*2,y,.067,'umbra')
            for l in SIG:
                e=(a-1.01) if l==side else 7.739
                shaft(cx+l*e,b,t,2.307 if level<2 and l==side else 1.537)
                for j in range(3):V(cx+l*(e-1.129-.189*j),b+.25,t-1.25,.051)
                if l==side:
                    x=cx+l*(a+.893)
                    shaft(x,b,t,1.863)
                    shaft(x+l*1.082,b,t-.347,.741)
                    for j in range(15):
                        y=b+.58+(t-b-1.332)*j/15;H(x,1.913,y,.034,'dilute')
                if level<2:
                    u=cx+l*4.295
                    if level==0 and l==-side:light(u,.491,12.571,4.359,5.94,4,1)
                    else:light(u,b+(4.19 if level else 3.32),t-3.431,4.28,4.769)
                    pennant(u,t-(10 if not level else 5.87),7.31,9.171,1)
                    for j in range(3):
                        x=u+(j-1)*1.31
                        if level or l==side:archline(x,b+2.652,1.158,1.122,b+.5)
                else:
                    shaft(cx+l*4.81,b,t-.13,1.501)
                    pennant(cx+l*7.413,t-6.229,2.846,15 if level==2 else 11)
                    for i in range(4):
                        u=cx+l*(6.34+i*.66)
                        archline(u,t-4.5,.463,1.32,b+2.21)
            if level<2:shaft(cx,b,t,1.647)
            else:
                light(cx,b+3.549,t-4.519,5.57 if level==2 else 4.43,6.041)
                pennant(cx,t-8.825,8.3,11.24,1)
                for i in range(10):archline(cx+(i-4.5)*.631,b+2.11,.481,.626,b+.507)
        for l in SIG:
            for i in range(6):
                L(cx+l*(7.416-i*.264),96.63,cx+l*(.711-i*.106),149.086,.076 if i%2 else .103)
            for i in range(24):
                b=97.021+i*2.169
                x=cx+l*(7.41-i*.274)
                stroke([(x,b),(x+l*.728,b+.289),(x+l*.881,b+.648),(x+l*.47,b+.73),(x,b+.371)],.062)
        levels=[97.31,104.579,111.478,117.672,123.026,127.884,132.19,136.157,139.733,142.92,146.19,149.081]
        for i,(b,t) in enumerate(range2(levels)):
            w=(149-b)*.251+1.187
            H(cx,w,b,.099);H(cx,w,b+.254,.057)
            r=(t-b)*.416;mid=(t+b)*.5
            if i<8:
                carved(cx,mid,r,4 if i%2==0 else 6)
                for l in SIG:
                    carved(cx+l*r*1.286,mid,r*.337,3)
                    for s in SIG:L(cx+r*.68*l,mid+s*r*.68,cx+w*.39*l,mid+s*r*1.103,.069)
            else:pennant(cx,b,min(r*1.62,1.619),t-b)
        V(cx,147.87,157.22,.148,'umbra')
        for i,z in enumerate([149.14,150.32,152.583,154.901,156.014]):
            r=1.22-i*.146
            H(cx,r*2,z,.11)
            for l in SIG:
                stroke([(cx,z),(cx+l*r*.711,z+.126),(cx+l*r*1.76,z+.936),(cx+l*r*1.126,z+.771),(cx,z+.429)],.074,'umbra')
                V(cx+l*r*.3,z,z+.75,.045)
    tower(side*15.92)
    for j in range(29):
        t=2.07+4.634*j
        H(side*15.92,max(.4,20-t*.122),t,.022,'dilute')
    if side>0:
        light(0,.277,14.673,7.819,7.671,6,1)
        pennant(0,10.449,11.61,12.97,1)
        for i in range(6):archline((i-2.5)*1.74,23.467,1.442,1.287,20.268)
        for y in (0,1.23,19.643,20.09,24.96,25.441,44.59,44.941):
            H(0,14.73,y,.088)
        light(0,25.681,42.258,8.571,8.057,8)
        pennant(0,38.134,11.583,11.015,1)
        pennant(0,45.071,14.26,16.58,1)
        for l in SIG:
            shaft(6.21*l,.18,20.09,1.556)
            shaft(6.21*l,20.09,45.076,1.496)
            pennant(6.21*l,44.725,1.847,10.518)
            for j in range(4):
                x0=(j+.37)*1.346*l
                V(x0,46.15,59.142-abs(x0)*2.014)
    # Remove loose endpoints where a stroke crossed the irregular perimeter of the vellum.
    used=sorted({v for f in geo.f for v in f})
    if len(used)<len(geo.v):
        remap={v:i for i,v in enumerate(used)}
        geo.v=[geo.v[j] for j in used]
        geo.f=[tuple(remap[v] for v in f) for f in geo.f]
def folio_table():
    with local(r=pi/2):
        for j in range(20):
            yy=(j-9.5)*.275
            box(0,yy,-.128,6.23,.275,.128,'walnut',.0015)
            for i in SIG:
                x=i*2.344
                col(x,yy+.078,0,.008,.0003,'oak',9)
                col(x,yy-.078,0,.008,.0003,'oak',9)
        for j in SIG:box(0,j*2.791,-.182,6.23,.127,.183,'oak',.013)
    # recessed linen drawing mat
    box(0,0,-.002,1.954,4.414,.00216,'oak',.00047)
def dividers(opening=.257):
    for l in SIG:
        with local(r=l*opening):
            a,b,c=(0,0,.019),(0,-.107,.018),(0,-.433,.014)
            beam(a,b,(.029,.031),'brass')
            beam(b,c,(.029,.029),'brass',4,.433)
            beam(c,(0,-.556,.002),.007,'pewter',12,.00016)
            for k in range(5):
                y=-.035-k*.013
                box(0,y,.0345,.029,.003,.0017,'burnished')
            col(0,-.156,.0321,.0027,.001,'pewter',14)
            for i in range(3):box(0,-.388+i*.005,.0218,.014,.0015,.003,'brass')
        beam((0,0,.013),(l*.007,.098,.016),.009,'brass',10,.006)
    col(0,0,.002,.036,.035,'brass',32)
    col(0,0,.037,.029,.005,'burnished',32)
    col(0,0,.042,.014,.007,'pewter',32)
    box(0,0,.049,.024,.002,.0003,'dark')
    orbit(0,0,.042,.024,.0016,'brass',26)
    beam((-.086,-.183,.025),(.086,-.183,.025),.0041,'pewter',12)
    for j in SIG:
        beam((j*.066,-.183,.025),(j*.076,-.183,.025),.012,'brass',18)
    ball(0,.1,.014,.012,'burnished',12)
def scale_rule():
    box(0,0,.001,.102,1.23,.023,'boxwood',.003)
    for i in range(121):
        t=i*.01-.60
        w=.042 if i%10==0 else .027 if i%5==0 else .014
        box(-.05+w*.5,t,.024,w,.00073,.00013,'umbra')
        if i%10==0:col(.003,t,.024,.0017,.00012,'umbra',10)
    for l in SIG:
        box(0,.61*l,.002,.106,.012,.023,'brass',.001)
        for t in SIG:col(.031*t,.61*l,.025,.002,.001,'pewter',9)
def well():
    a='pewter'
    lathe(0,0,[(.001,.084),(.013,.087),(.023,.069),(.055,.077),(.094,.076),(.115,.037),(.139,.039),
        (.142,.044),(.158,.044),(.16,.035),(.155,.029),(.046,.029)],'bronze',16,pi/16)
    for z,r in ((.011,.086),(.053,.078),(.092,.077),(.11,.048),(.148,.046)):orbit(0,0,z,r,.0022,'brass',16)
    col(0,0,.074,.029,.052,'ink',24)
    for j in range(8):
        f=j*tau/8
        with local(r=f):
            box(0,-.074,.067,.0021,.001,.016,'brass')
    col(.089,.117,.003,.047,.015,'bronze',16)
    col(.089,.117,.018,.043,.005,'brass',16)
    ball(.089,.117,.032,.014,'bronze',16)
def quill():
    rng=random.Random(6060)
    def shaft(u):
        return (.034*u**2,.486*u,.005+.042*u*u)
    for i in range(80):
        v=(i+1)/80;b=i/80
        beam(shaft(b),shaft(v),.0041-.0034*b,'cream',9,.0041-.0034*v)
        if i<21:continue
        for side in SIG:
            a=shaft(b);c=shaft(v)
            def barb(t):
                f=(t-.258)/.742
                w=sin(pi*f**.68)**.57*(.037 if side==1 else .026)*rng.uniform(.879,1.062)
                return (.036*t*t+side*w,t*.486+w*1.47,.005+.042*t*t+w*.499)
            end=barb(v)
            if rng.random()>.053:poly3([a,c,end,barb(b)],'cream' if rng.random()<.81 else 'old')
            beam(a,end,.00071,'old',4,.0001)
    beam((0,0,.0044),(0,.023,.005),.0022,'ink',6,.0037)
def add_art(col,name,fn,args=(),pos=(0,0,0),rot=0):
    me=make(fn,*args)
    o=bpy.data.objects.new(name,me)
    col.objects.link(o);o.location=pos;o.rotation_euler=(0,0,rot)
    return o
def folio_scene():
    folio_mats()
    sc=renderer(bpy.data.scenes.new('06   西立面图 F  ·  Riss F'),1380,2680)
    sc.frame_end=192
    sc.cycles.samples=64;sc.cycles.adaptive_threshold=.019
    sc.world=bpy.data.worlds.new('营造工坊 · 天窗')
    sc.world.color=(.119,.092,.068)
    sc.view_settings.exposure=.249
    groups={}
    g=scene_group(sc,'02/制图工具',groups)
    add_art(g,'榆色长案 · 情境示意',folio_table)
    add_art(g,'铜圆规',dividers,(),(1.017,.766,.002),-.297)
    add_art(g,'刻度木尺',scale_rule,(),(-1.009,-.746,.002),-.139)
    add_art(g,'墨水与墨盒',well,(),(.969,-1.361,.001))
    add_art(g,'鹅羽笔',quill,(),(.887,-1.505,.001),-.691)
    add_art(g,'上端 · 刻度尺',scale_rule,(),(-.85,1.367,.002),-.13)
    for side,year,groupname,dx in [(-1,1814,'北塔 · 达姆施塔特',-.021),(1,1816,'中部与南塔 · 巴黎',.021)]:
        col0=scene_group(sc,'02/'+str(year)+' · '+groupname,groups)
        col0.color_tag='COLOR_03' if side==-1 else 'COLOR_05'
        g0=[]
        for i in range(10):
            g0.append(add_art(col0,'第 %02d 张羊皮纸'%(i+1+(10 if side>0 else 0)),vellum,(i,side),(dx,0,0)))
        ob=add_art(col0,'墨线 · '+groupname,manuscript,(side,),(dx,0,0))
        g0.append(ob)
        for o in g0:
            o['找回年份']=year
            o['说明']='以本工程的立面模数重绘的说明模型，纸缝与线条位置仅为示意。'
            if side>0:animate_visibility(o,[(1,False),(73,True)],192)
    camgroup=scene_group(sc,'17/图纸摄影',groups)
    def point(p,q,power,size,color,title):
        l=bpy.data.lights.new(title,'AREA');l.color=color;l.shape='DISK';l.size=size;l.energy=power
        o=bpy.data.objects.new(title,l);camgroup.objects.link(o);o.location=p
        o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    point((-1.634,-1.37,2.877),(0,-.673,0),159,1.992,(1.,.856,.663),'工坊 · 顶窗')
    point((1.234,1.409,2.574),(0,1.281,0),104,1.388,(1,.717,.464),'工坊 · 暮光')
    point((-.877,2.352,.726),(0,.68,0),21,1.489,(.656,.81,1.),'纸面 · 细纹')
    cam=makecam_link(sc,camgroup,'F1  ·  图纸全览',(0,-.046,6.617),(0,0,0),48.74)
    makecam_link(sc,camgroup,'F2  ·  墨迹与圆规',(1.614,-1.171,.946),(.469,.129,.005),43.62)
    makecam_link(sc,camgroup,'F3  ·  门与双塔',(-.27,-2.849,1.197),(-.019,-1.131,0),34.4)
    sc.camera=cam
    for t,n in [(1,'1814 · 北塔图重见天日'),(73,'1816 · 中部和南塔图重现')]:
        sc.timeline_markers.new(n,frame=t)
    sc.frame_set(120)
    log('Manuscript',len(sc.objects))
    return sc
# 摄影用的柔光。不是照明工程复原。灯具按时代随内部构件显隐。
AUX=[]
def fill(name,loc,target,watts,size,col=(1.0,.777,.504),life=1322,groupname='堂内柔光',shape='DISK',height=1.):
    dat=bpy.data.lights.new(name,'AREA')
    dat.shape=shape;dat.energy=watts;dat.size=size;dat.color=col
    if shape=='RECTANGLE':dat.size_y=height
    o=bpy.data.objects.new(name,dat);group('17/'+groupname).objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if isinstance(life,(int,float)):life=((life,INF),)
    elif isinstance(life[0],(int,float)):life=(life,)
    AUX.append((o,tuple(life),17,.793))
    return o
def fill_lights():
    fill('北侧廊 · 雕刻展光',(46.662,30.883,22.221),(48.5,27.6,19.887),193,2.168,(.96,.866,.74),1997)
    fill('库房 · 穿堂斜光',(44.993,-3.634,8.149),(47.762,-2.683,1.139),2088,4.271,(1.,.768,.487),(1796,1803))
    fill('库房 · 窗边冷光',(53.732,2.451,8.163),(50.332,.091,1.332),1837,3.072,(.692,.811,1.),(1796,1803))
    fill('库房 · 临时窗',(36.249,1.236,6.812),(49.674,-2.425,1.03),1407,3.994,(.846,.878,1.),(1796,1803))
    for x in (32.6,44.2,56.8,68.3):
        fill('铁架 · 安装中',(x,-2.754,40.46),(x+.901,.11,49.265),1852,4.823,(.721,.877,1.),(1860,1863))
        fill('铁架 · 屋面反光',(x,1.219,55.482),(x,.907,47.225),774,3.335,(1,.824,.589),(1860,1863))
    for l in SIG:
        fill('八角层 · 北窗',(18.973,TY*l+4.873,82.36),(15.469,TY*l,77.437),1305,3.86,(.677,.786,1.),1876)
        fill('金属梯 · 侧面',(11.162,TY*l-4.346,79.692),(16.268,TY*l,81.593),1156,4.41,(1,.822,.604),1876)
        fill('石冠 · 内腔',(TX+.01,TY*l,98.033),(TX,TY*l,114.082),2472,5.87,(1,.827,.623),1880)
    fill('旧堂 · 十字架',(63.214,-2.757,7.137),(68.221,0,3.031),307,3.755,(1,.791,.549),(970,1270))
    fill('轴线小堂 · 大理石龛室',(136.146,-1.44,5.89),(139.423,0,2.437),341,2.697,(1,.786,.539),(1322,1889))
    fill('钟室 · 斜光',(12.16,-21.387,57.117),(15.43,-17.44,55.295),196,2.571,(1,.805,.578),1875)
    fill('钟室 · 北天光',(17.89,-12.824,56.317),(15.013,-18.834,55.675),279,3.726,(.639,.772,1),1875)
    fill('钟口 · 反光',(16.348,-21.786,53.167),(15.094,-18.2,55.822),57,1.21,(1,.74,.49),1875,shape='RECTANGLE',height=2.52)
    fill('旧堂 · 玫瑰暖光',(55.526,-3.658,8.67),(57,0,0),1207,5.34,(1.0,.782,.507),(873,1322))
    fill('旧堂 · 高窗',(61.624,3.716,11.67),(57,0,0),2221,7.35,(.679,.822,1.0),(873,1322))
    fill('旧堂 · 东光',(50.322,1.103,5.39),(57.8,0,2.12),876,3.34,(1,.79,.531),(873,1322))
    fill('旧堂 · 圣物台',(57.534,-1.12,3.421),(57.6,0,1.91),39,1.46,(1,.821,.651),(1164,1322))
    fill('轴线小堂 · 展光',(137.954,-1.772,4.791),(139.42,0,1.693),133,2.417,(1,.861,.601),1265)
    fill('圣龛 · 顶光',(122.609,0,4.044),(122.61,0,2.834),15,1.813,(1,.815,.563),2004,shape='RECTANGLE',height=.832)
    fill('圣龛 · 左侧反光',(120.772,-1.598,3.737),(122.61,0,3.1),31,1.07,(1,.876,.715),1948,shape='RECTANGLE',height=2.431)
    fill('圣龛 · 右侧反光',(123.74,1.863,3.62),(122.61,0,2.89),24,1.163,(.701,.812,1),1948)
    fill('高祭坛 · 侧光',(115.65,5.281,10.543),(118.53,0,1.19),1676,4.966,(1,.799,.611))
    fill('唱诗班 · 漫射',(102.742,-3.712,18.053),(112.4,0,0),3168,8.126,(.86,.917,1))
    fill('唱诗班 · 拱顶反光',(109.44,1.983,19.531),(111,0,42.876),3367,7.91,(1,.849,.615))
    fill('十字部 · 祭台',(78.872,-1.084,20.914),(78.3,0,1.16),2711,7.781,(1,.786,.612),1848)
    for x in (33.,56.67,79.28):
        fill('中殿 · 柱脚反射',(x,-3.338,13.42),(x,3.72,0),2063,7.63,(.822,.886,1),1848)
        fill('中殿 · 穹顶衬光',(x,1.043,25.138),(x,-.723,42.114),2318,8.012,(1,.864,.688),1863)
    # 补入失窗上方的冷色反光，辨识破损后仍在的横拱与铁架。
    for j,y in enumerate((11.106,18.998,26.544,34.276)):
        fill('北横厅 · 失窗反光 %d'%(j+1),(76.178,y,37.332),(80.97,y+2.,48.4),732 if j<3 else 596,5.216,(.691,.811,1.),(1943,1948))
# 日光与相机。太阳色温略暖，冷天空补光；瞄准点用公尺坐标。
def backdrop(m):
    # 远处地坪淡入天空，不让摄影地面边线打断建筑轮廓。
    t=m.node_tree
    def nd(kind,x,y):
        n=t.nodes.new('ShaderNode'+kind);n.location=(x,y)
        return n
    bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
    out.location=(1220,145)
    geo=nd('NewGeometry',-571,638)
    dist=nd('VectorMath',-360,603);dist.operation='DISTANCE'
    dist.inputs[1].default_value=(71,0,0)
    t.links.new(geo.outputs['Position'],dist.inputs[0])
    conv=nd('MapRange',-132,586);conv.interpolation_type='SMOOTHERSTEP'
    t.links.new(dist.outputs['Value'],conv.inputs[0])
    conv.inputs[1].default_value=153;conv.inputs[2].default_value=790
    rays=nd('LightPath',-125,86)
    mul=nd('Math',153,538);mul.operation='MULTIPLY'
    t.links.new(conv.outputs[0],mul.inputs[0])
    t.links.new(rays.outputs['Is Camera Ray'],mul.inputs[1])
    fade=nd('BsdfTransparent',606,549)
    mix=nd('MixShader',950,280)
    t.links.new(mul.outputs[0],mix.inputs[0])
    t.links.new(bs.outputs[0],mix.inputs[1])
    t.links.new(fade.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],out.inputs[0])
def illumination():
    backdrop(MAT['studio'])
    S.world=bpy.data.worlds.new('莱茵河谷 · 晴空')
    if not S.world.use_nodes:S.world.use_nodes=True
    g=Graph(S.world.node_tree)
    vec=g.nd('TexCoord',-1450,200).outputs['Generated']
    vec=g.nd('TexCoord',-1210,-260).outputs['Normal']
    v=g.nd('SeparateXYZ',-1010,60,{0:vec}).outputs[2]
    fact=g.num('MULTIPLY',v,-1.0,-825,120)
    sky=g.ramp(fact,-634,140,[(0,rgba('e7e9e6',1.15)),(.13,rgba('c2d3e3',1.15)),(.43,rgba('7196c1',1.08)),(1,rgba('325786',1.24))])
    cloud=g.ramp(g.tex(vec,-1030,-285,3.96,6,.56),-680,-266,[(.44,(0,0,0,1)),(.569,(.137,.137,.137,1)),(.657,(.857,.857,.857,1)),(.73,(1,1,1,1))])
    sky=g.mix(sky,rgba('fff6ed',1.62),-352,175,cloud)
    lp=g.nd('LightPath',-555,-623).outputs[0]
    col0=g.mix((.51,.642,.858,1),sky,-61,175,lp)
    c=g.nd('Background',164,194,{'Color':col0,'Strength':.91})
    g.nd('OutputWorld',430,193,{0:c.outputs[0]})
    sun=bpy.data.lights.new('傍晚 · 暖日','SUN')
    sun.energy=4.83;sun.color=(1.0,.81,.596);sun.angle=.021
    o=bpy.data.objects.new('日照  |  西南',sun)
    group('17').objects.link(o)
    o.rotation_euler=Vector((.79,.57,-.73)).to_track_quat('-Z','Y').to_euler()
    S.view_settings.view_transform='AgX'
    S.view_settings.look='AgX - Medium High Contrast'
    S.view_settings.exposure=.10
    S.render.engine='CYCLES'
    S.cycles.samples=64;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True
    S.cycles.adaptive_threshold=.04
    S.cycles.max_bounces=6;S.cycles.diffuse_bounces=3;S.cycles.glossy_bounces=2
    S.cycles.transparent_max_bounces=8
    S.cycles.sample_clamp_indirect=5.0
    S.render.resolution_percentage=100
    S.render.resolution_x=2400;S.render.resolution_y=2600
    S.render.image_settings.file_format='PNG'
    S.render.image_settings.color_mode='RGB'
    S.render.filepath='//renders/Koeln_'
    S.render.fps=24
def camera(nm,loc,target,lens,shift=0,ortho=False):
    data=bpy.data.cameras.new(nm)
    c=bpy.data.objects.new(nm,data);group('17/建筑摄影').objects.link(c)
    c.location=loc
    c.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    data.lens=lens;data.clip_start=.13;data.clip_end=1800
    data.shift_y=shift;data.passepartout_alpha=1.0
    if ortho:data.type='ORTHO';data.ortho_scale=lens
    return c
def cameras():
    c=camera('A1  ·  西南全景',(-156,-196,38),(51,-4,45),43,.102)
    camera('A2  ·  西立面正投影',(-260,0,78),(0,0,78),173,0,True)
    camera('A3  ·  东端回望',(252,-144,95),(81,0,60),40)
    camera('A4  ·  彼得门',(-11.413,-11.944,2.82),(6.216,-11.58,9.06),27.81)
    camera('A5  ·  南塔石冠',(-46,-50,122),(15,-16,125),36)
    camera('A6  ·  中殿纵深',(28,0,1.7),(95,0,13.75),20,.12)
    camera('A7  ·  飞扶壁',(43,-64,31),(51,-7,29),45)
    camera('A8  ·  南横厅',(X,-133,37),(X,-6,37),44)
    camera('A9  ·  柱网俯视',(72.28,0,299),(72.28,0,0),165,0,True)
    S.camera=c
    return c
def quickboard():
    box(72,0,-.94,188,124,.805,'plaza',.125)
def save():
    bpy.context.view_layer.update()
    log('mesh count',len(CACHE),'objects',len(PARTS),'instanced polys',sum(STATS.values()),'unique polys',sum(len(m.polygons) for m in CACHE.values()))
    log('groups',STATS)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
    log('saved',OUT)
# Time is intentionally non-linear: the gap after 1520 spans several chapters, not 300 times more frames.
def state_visible(life,y):
    return any(a<=y<b for a,b in life)
def animate_visibility(o,events,last):
    pairs=sorted([(int(t),bool(v)) for t,v in events])
    if not pairs:return
    for t,on in pairs:
        o.hide_viewport=not on;o.hide_render=not on
        o.keyframe_insert(data_path='hide_viewport',frame=t,group='施工阶段')
        o.keyframe_insert(data_path='hide_render',frame=t,group='施工阶段')
    o.hide_viewport=o.hide_render=not pairs[-1][1]
def key_history():
    S.frame_start=1;S.frame_end=FINAL+STEP//2;S.frame_step=1
    for j,(y,n) in enumerate(DATES):
        S.timeline_markers.new(str(y)+' · '+n,frame=frame(y))
    for o,life,stage,seq in PARTS+AUX:
        if life[0][0]<=313 and life[0][1]==INF:continue
        keys=[(1,state_visible(life,313))]
        for u,v in life:
            if u>313:
                stagger=round((1-clamp(seq,.04,.988))*STEP*.564)
                if u not in {a for a,b in DATES}:stagger=0
                if any(n in o.name for n in ('近代石铺场地','通行带','广场与车站一侧','方格彩窗','战后浅色窗','十字花装置')) and u in {a for a,b in DATES}:stagger=round(.391*STEP)
                if u in (1939,1943,1945,1948,1956,1690,2004) and stage!=18:stagger=round(.391*STEP)
                if '补砖' in o.name or u==2005:stagger=round(.391*STEP)
                if v==INF and u==2026:stagger=21
                keys.append((max(2,frame(u)-stagger),True))
            if v<INF:
                lead=round(.391*STEP) if v in {a for a,b in DATES} else 0
                # 1863 年交叉拱合拢后再拆墙。保留 2397 帧供拆墙前后同机位比较。
                if v==1863 and ('临时高墙' in o.name or '隔墙壁画' in o.name):lead=3
                keys.append((frame(v)-lead,False))
        animate_visibility(o,keys,S.frame_end)
    S.frame_set(FINAL)
    log('History',len(PARTS),'components',len(S.timeline_markers),'milestones')
# Multiple working scenes, linked mesh data, independent animation tracks. No scripts need to run on open.
BUILD_NAMES=[
    '场地与零标高','基台与石铺地','中殿及交叉墩','侧廊与回廊柱网','东端放射礼拜堂','侧廊窗墙与外墩',
    '大拱廊及三拱廊','横厅基座与门廊','塔脚与西面三门','侧廊肋架与拱壳','高侧窗与竖肋',
    '横厅山墙和角塔','侧廊及环廊屋面','高区铁屋架','双层飞扶壁','高区拱顶与拱心石',
    '铅板与屋脊花饰','中央交叉塔','西立面第二层','第三层与钟室','八角层与扶壁塔簇',
    '镂空石肋与花轮','十字花封顶','高祭坛与木雕座','彩雕与堂内陈设','管风琴与广场比例']
BUILD_STEP=72
def astep(i):return 1+i*BUILD_STEP
def assembly_key(o,g):
    nm=o.name
    if g==0:return 25 if any(x in nm for x in ('双头灯','庭树','长椅','路桩','挂旗','装置','铁艺')) else 0
    if g==3:
        if '基台' in nm:return 1
        if '交叉墩' in nm or '束柱' in nm and nm.endswith(' 0'):return 2
        return 3
    if g==10 and o.location.x<23.9 and '东端' not in nm and o.location.x>1:return 18
    if g==7 and '正殿高拱' in nm and o.location.x<23.83:return 18
    if g==4:return 5
    if g==5:return 4 if '附楼' not in nm and '祭衣间' not in nm else 12
    if g==6:return 6 if any(w in nm for w in ['大拱廊','三拱廊','束柱上段']) else 10
    if g==7:
        return 15 if any(k in o['图层'] for k in ('高唱诗班','中殿')) or '主跨' in nm else 9
    if g==8:return 5 if '底座' in nm or '侧扶壁' in nm or '出水' in nm else 14
    if g==9:return 7 if any(x in nm for x in ['门','三拱廊','侧廊透窗','侧向承墩']) and '塔柱' not in nm else 11
    if g==10:
        if any(x in nm for x in ['木架','铁屋架']):return 13
        if '侧廊铅瓦' in o['图层']:return 12
        return 16
    if g==11:return 17
    if g==12:return 8 if '门' in nm or '折角扶壁' in nm else 18
    if g==13:
        return 8 if (o.get('起始年')==1380 or '塔厅' in nm or o.bound_box[6][2]<27.0) else 18
    if g==14:
        return 20 if any(x in nm for x in ['角隅','回廊','八角','钟廊','登塔平台','螺梯外壳 4']) else 19
    if g==15:return 22 if '十字花' in nm else 21
    if g==16:
        if any(x in nm for x in ['管风琴',' · 铜灯']):return 25
        if any(x in nm for x in ['柱像','罩','木唱诗座','端板','唱诗班','高祭坛','柱头','后殿','拱肩','铁栅']):return 23
        return 24
    if g==18:return 25
    return 0
def timeline_adjust(o,stage,s):
    name=o.name
    f=s
    if stage==8:
        if '巨柱墩' in name or '折角扶壁' in name:f=.047+s*.192
        if '附柱和圣龛' in name:f=.836
        if '层板' in name:f=.932
    if stage==18:
        if '巨柱墩' in name or '折角扶壁' in name:f=.068+s*.284
        if '双联窗' in name or '西大窗' in name:f=.224+s*.318
        if '屋架' in name or '高拱' in name:f=.733
        if '复合收边' in name or '铅板' in name:f=.913
        if '西山墙' in name:f=.812
    if stage==9 and '塔厅' in name:f=.38
    if stage==14:
        if '外扶壁塔簇' in name or '中间十字墩' in name:f=.04+.421*s
        elif '下飞拱' in name:f=.52+.21*s
        elif '上飞拱' in name:f=.725+.26*s
    if stage==17:f=s
    if stage==19:
        if '第三层' in name:f=.091+s*.329
        if '铁架' in name:f=.51
        if '主钟' in name or 'glocke' in name or 'osa' in name:f=.713
    if stage==20:
        if '平台' in name:f=.035
        if '角隅' in name:f=.52
        if '金属梯' in name:f=.612
        if '钟廊透窗' in name:f=.188+s*.513
        if '内护栅' in name:f=.891
    if stage==21 and '主肋' in name:f=.064+s
    if stage==21 and '花轮' in name:f=.239+s*.771
    if stage not in (8,14,18,19,20,21,22):
        o0=Vector(o.location)
        # Stagger repeated bays along the nave and radial chapels.
        f=.732*f+.268*clamp((145-o0[0])/144,0,1)
    return max(2,astep(stage)-round(54*(1-clamp(f,.02,.99))))
def renderer(sc,w=2400,h=2700):
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='METERS'
    sc.render.engine='CYCLES';sc.render.resolution_percentage=100
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.fps=24
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.cycles.samples=64;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
    sc.cycles.max_bounces=6;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=2
    sc.cycles.transparent_max_bounces=8;sc.cycles.sample_clamp_indirect=5
    sc.cycles.adaptive_threshold=.03
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.12
    sc.render.filepath='//renders/'+sc.name[:2]+'_'
    sc.world=S.world
    sc.frame_start=1;sc.frame_end=120
    return sc
def copyable(o):
    return '工坊 · 南横厅西侧工作架' not in o.name
def is_today(o,life):
    return state_visible(life,2026) and copyable(o)
def scene_group(sc,k,local_groups):
    if k in local_groups:return local_groups[k]
    prefix=sc.name[:2]
    a,*b=k.split('/')
    nm=prefix+'.'+a+'  '+(b[-1] if b else GROUPS[int(a)])
    c=bpy.data.collections.new(nm)
    parent=scene_group(sc,'/'.join([a]+b[:-1]),local_groups) if b else sc.collection
    parent.children.link(c)
    c.color_tag='COLOR_0'+str(1+(int(a)+2)%8)
    local_groups[k]=c
    return c
def set_cam(sc,tag):
    c=next(o for o in sc.objects if o.type=='CAMERA' and o.name.startswith(tag))
    sc.camera=c
    return c
def unkeyed(o,prefix):
    c=o.copy()
    c.animation_data_clear()
    c.hide_render=c.hide_viewport=False
    c.name=(prefix+'  '+o.name) if o.type!='CAMERA' else o.name.split(' · ')[0]+' · '+prefix+' '+o.name.split(' · ')[-1]
    return c
def rotate_camera(c,pt,target,lens,shift=0):
    c.location=pt
    c.rotation_euler=(Vector(target)-Vector(pt)).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens;c.data.shift_y=shift
def makecam_link(sc,col,nm,pt,target,lens,shift=0,ortho=False):
    opt=bpy.data.cameras.new(nm)
    opt.lens=lens;opt.clip_start=.074;opt.clip_end=2800
    opt.passepartout_alpha=1.
    if ortho:opt.type='ORTHO';opt.ortho_scale=lens
    obj=bpy.data.objects.new(nm,opt)
    col.objects.link(obj);rotate_camera(obj,pt,target,lens,shift)
    return obj
def section_me(o,level,point=0):
    import bmesh
    # Cut the southern half away in world metres, keeping the northern body and trusses.
    # Bounding rejection avoids unnecessary duplicate mesh data.
    M=o.matrix_world.copy()
    axis=Vector((0,1,0)) if level==0 else Vector((0,0,-1))
    xyz=Vector((0,.2073,0)) if level==0 else Vector((0,0,3.4512))
    p=M.inverted_safe()@xyz
    normal=(M.to_3x3().transposed()@axis).normalized()
    d=[(Vector(t)-p).dot(normal) for t in o.bound_box]
    if max(d)<0:return None
    if min(d)>.00004:return o.data
    offset=round(p.dot(normal),4)
    key=(o.data.name,tuple(round(x,5) for x in normal),offset,level)
    if key in CUTS:return CUTS[key]
    bm=bmesh.new();bm.from_mesh(o.data)
    cut=bmesh.ops.bisect_plane(bm,geom=(bm.verts[:]+bm.edges[:]+bm.faces[:]),dist=.00001,plane_co=p,plane_no=normal,clear_inner=True)
    if not bm.faces:
        bm.free();return None
    edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary and e.is_valid]
    filled=[]
    if edges:
        try:filled=bmesh.ops.holes_fill(bm,edges=edges,sides=0).get('faces',[])
        except RuntimeError:pass
    me=bpy.data.meshes.new(('L · ' if not level else 'P · ')+o.data.name)
    for m in o.data.materials:me.materials.append(m)
    idx=len(me.materials);me.materials.append(MAT['section'])
    for f in filled:
        if f.is_valid:f.material_index=idx;f.smooth=False
    bm.to_mesh(me);me.update();bm.free()
    CUTS[key]=me
    return me
CUTS={}
def duplicate_model(sc,tag,mode='static',section=0):
    grouped={}
    inv={c:k for k,c in COL.items()}
    for o,life,stage,sq in PARTS+AUX:
        if not is_today(o,life):continue
        k=o.get('图层') or inv[o.users_collection[0]]
        model=o.type=='MESH'
        if mode=='section' and model:
            if (int(k[:2])<3 or stage==18) and '摄影地面' not in o.name:continue
            if '摄影地面' in o.name:me=o.data
            else:me=section_me(o,section)
            if me is None:continue
        else:me=o.data
        dest=scene_group(sc,k,grouped)
        newob=unkeyed(o,tag)
        if me!=o.data:newob.data=me
        dest.objects.link(newob)
        if model:
            st=assembly_key(o,stage)
            newob['装配序号']=st+1
            newob['装配工序']=BUILD_NAMES[st]
            if mode=='assembly':
                f=timeline_adjust(o,st,sq) if st>0 else 1
                newob['就位帧']=f
                if st>0:animate_visibility(newob,[(1,False),(f,True)],sc.frame_end)
    for o in S.objects:
        if o.type=='CAMERA' and mode!='section':
            if o.name.startswith('H0'):continue
            c=unkeyed(o,tag);c.data=o.data.copy()
            scene_group(sc,'17/建筑摄影',grouped).objects.link(c)
        elif o.type=='LIGHT' and o.data.type=='SUN':
            c=unkeyed(o,tag);c.data=o.data.copy()
            scene_group(sc,'17',grouped).objects.link(c)
    return grouped
def static_scene():
    sc=renderer(bpy.data.scenes.new('00   科隆大教堂  ·  Kölner Dom'),2400,2740)
    duplicate_model(sc,'现')
    sc.camera=set_cam(sc,'A1 ')
    sc.frame_set(1)
    sc.frame_end=240
    log('Today',len(sc.objects))
    return sc
def assembly_scene():
    sc=renderer(bpy.data.scenes.new('02   分步装配  ·  Aufbau'),2160,2160)
    sc.frame_end=astep(len(BUILD_NAMES)-1)+48
    grouped=duplicate_model(sc,'装','assembly')
    for i,n in enumerate(BUILD_NAMES):
        sc.timeline_markers.new('%02d  '%(i+1)+n,frame=astep(i))
    cam=makecam_link(sc,grouped['17/建筑摄影'],'B0  ·  装配总览',(-168,-211,170),(66,-2,61),44)
    sc.camera=cam
    points=[(0,(-78,-138,181),(71,-1,1),42),(4,(-90,-147,152),(70,-1,7.1),46.5),
        (9,(-97,-148,132),(70,-1,13.7),47.5),(13,(-111,-159,122),(71,-1,29.3),47.4),
        (16,(-111,-159,122),(71,-1,29.3),47.4),(17,(-137,-172,121),(69,-2,48),47.3),
        (19,(-137,-172,121),(69,-2,48),47.3),(20,(-139,-174,117),(65,-3,50),47.1),
        (21,(-158,-205,115),(59.2,-4,69),45.55),(22,(-158,-205,115),(59.2,-4,69),45.55),
        (25,(-167,-199,60),(53,-5,69),45)]
    for i,p,q,lens in points:
        rotate_camera(cam,p,q,lens)
        for t in (astep(i),astep(i)+14):
            for path in ('location','rotation_euler'):cam.keyframe_insert(data_path=path,frame=t)
            cam.data.keyframe_insert(data_path='lens',frame=t)
    sc.frame_set(1)
    log('Assembly',len(sc.objects))
    return sc
def section_scene(plan=False):
    if plan:
        sc=renderer(bpy.data.scenes.new('04   水平剖切  ·  Grundriss'),2880,1920)
    else:sc=renderer(bpy.data.scenes.new('03   纵向剖切  ·  Längsschnitt'),2800,2440)
    grouped=duplicate_model(sc,'平' if plan else '剖','section',int(plan))
    for o in sc.objects:
        if '摄影地面' in o.name:o.location.z+=4.391
    col=scene_group(sc,'17/剖面机位',grouped)
    if not plan:
        cam=makecam_link(sc,col,'C1  ·  全堂纵剖',(106.4,-281,106.6),(70.431,6.65,77.2),198,0,True)
        ck=makecam_link(sc,col,'C2  ·  中殿与高唱诗班',(85.441,-240,43.741),(84.122,6.75,34.225),137,0,True)
        cm=makecam_link(sc,col,'C3  ·  屋架与拱顶',(53.864,-77,53.792),(76.721,3.144,37.836),47)
        for o in sc.objects:
            if o.type=='LIGHT' and o.data.type=='SUN':
                o.rotation_euler=Vector((.314,.863,-.494)).to_track_quat('-Z','Y').to_euler()
                o.data.energy=3.46
    else:
        cam=makecam_link(sc,col,'D1  ·  3.45 米平面',(72.28,0,300),(72.28,0,0),160,0,True)
        cam.rotation_euler=(0,0,0)
        makecam_link(sc,col,'D2  ·  五廊柱网斜俯',(3.78,-138,198),(76.827,0,3.042),159,0,True)
    sc.camera=cam;sc.frame_set(1)
    log('Section' if not plan else 'Plan',len(sc.objects),len(CUTS))
    return sc
def extra_views():
    camera('B1  ·  高唱诗班',(88.303,0,3.056),(114.707,0,10.048),23.4,.056)
    camera('B2  ·  三王圣龛',(119.58,-2.774,3.579),(122.43,0,3.102),41.61)
    camera('B3  ·  燕巢式管风琴',(48.986,-4.682,17.338),(60.357,5.933,23.998),23)
    camera('B4  ·  盖罗十字架',(108.195,18.26,1.836),(115.998,19.23,3.971),32)
    camera('B5  ·  南塔钟室',(16.28,-22.564,54.237),(14.829,-17.46,55.537),24)
    camera('B6  ·  交叉塔与星',(119.481,-57.816,84.221),(X,-1.619,82.668),41)
    camera('B7  ·  南横厅方格窗',(X+1.211,-16.522,26.187),(X,-37.518,34.628),37.1)
    camera('B8  ·  交叉祭坛',(69.068,1.23,2.123),(109.122,0,13.788),22)
    camera('B9  ·  正门浮雕',(-5.741,-1.113,3.893),(6.76,0,7.59),22)
    camera('E1  ·  向上望南塔石冠',(14.567,-15.764,98.23),(15.073,-15.92,120.302),14.26)
    camera('E2  ·  顶层金属梯',(19.27,-19.84,72.5),(14.778,-15.66,78.033),14.48)
    camera('E3  ·  双角龙出水兽',(45.378,32.4,19.932),(48.573,27.459,19.794),81.198)
def history_cam():
    # Long holds at each marker allow one-click comparison of eras.
    c=camera('H0  ·  建造史总览',(-124.,132.,98.),(70.,0.,25.39),40.)
    configs=[(313,(-90.,-134.,114.),(71.,0.,5.4),31.56),
        (873,(-87.,-132.,91.),(65.,0.,10.34),34.79),
        (1164,(-91.,-125.,88.),(65.,0.,9.86),33.95),
        (1248,(-89.,-144.,100.),(78.,0.,11.88),34.46),
        (1322,(-77.,-166.,91.),(80.,0.,22.52),35.95),
        (1380,(-72.,-168.,78.),(71.,0.,25.88),37.87),
        (1449,(-88.,-154.,97.),(69.,0.,28.33),36.149),
        (1525,(-88.,-154.,97.),(69.,0.,28.33),36.149),
        (1848,(-89.,-157.,96.),(68.,0.,29.89),35.021),
        (1860,(-122.,-181.,111.),(67.,0.,46.1),33.978),
        (1868,(-134.,-185.,111.),(67.,0.,48.89),34.59),
        (1876,(-147.,-193.,114.),(64.,-3.,55.762),32.831),
        (1880,(-178.,-196.,101.),(59.,-3.,70.306),29.361),
        (2026,(-178.,-196.,101.),(59.,-3.,70.306),29.361)]
    for year,loc,pt,lens in configs:
        rotate_camera(c,loc,pt,lens*(1.118 if year<=1164 else 1.104 if year<1876 else 1.136))
        for fr in [frame(year),frame(year)+22]:
            c.keyframe_insert(data_path='location',frame=fr)
            c.keyframe_insert(data_path='rotation_euler',frame=fr)
            c.data.keyframe_insert(data_path='lens',frame=fr)
    S.render.resolution_x=1920;S.render.resolution_y=1440
    S.camera=c;S.frame_set(FINAL);S.render.filepath='//renders/01_'
def scene_build():
    extra_views()
    bpy.context.view_layer.update()
    if opts.no_copy:return [S]
    base('section','剖切面 · 暗金赭石','b77847',.21,.502)
    live=static_scene()
    ass=assembly_scene()
    sect=section_scene()
    plan=section_scene(True)
    night=night_scene()
    folio=folio_scene()
    wartime_cameras()
    history_cam()
    details=close_history()
    bpy.context.window.scene=live
    bpy.context.view_layer.update()
    return [live,S,ass,sect,plan,night,folio,details]
# Blue hour lighting rig. This is an architectural lighting study, independent of the daylight materials.
def night_sky():
    w=bpy.data.worlds.new('蓝调时刻 · 莱茵河畔')
    if not w.use_nodes:w.use_nodes=True
    g=Graph(w.node_tree)
    b=blue_hour(g)
    g.nd('OutputWorld',552,149,{0:b.outputs[0]})
    return w
def blue_hour(g):
    vec=g.nd('TexCoord',-1132,313).outputs['Normal']
    v=g.nd('SeparateXYZ',-893,292,{0:vec}).outputs[2]
    fac=g.num('MULTIPLY',v,-1,-689,286)
    sky=g.ramp(fac,-497,300,[(0,(.061,.073,.123,1)),(.148,rgba('385884')),(.476,rgba('193459')),(1,rgba('0b1529'))])
    cloud=g.ramp(g.tex(vec,-871,-170,3.78,5,.557),-513,-126,[(.414,(0,0,0,1)),(.569,(.042,.042,.042,1)),(.736,(.418,.418,.418,1))])
    back=g.mix(sky,rgba('79768c',1.08),-193,152,cloud)
    lp=g.nd('LightPath',-427,-443).outputs[0]
    c0=g.mix((.0098,.0186,.0373,1),back,69,116,lp)
    b=g.nd('Background',295,159,{0:c0,1:.303})
    return b
def night_light(gc,loc,target,power,angle0,col,name='洗墙灯',radius=.331):
    d=bpy.data.lights.new(name,'SPOT' if target else 'POINT')
    d.shadow_soft_size=radius
    if target:
        boost={'钟室外层':2.3,'塔楼中部':4.3,'镂空石冠':7.84,'横厅山墙':6.892}.get(name,7.1)
        power*=boost*(.401 if '外廊' in name else .483)
        d.shadow_soft_size=radius*1.49
        angle0*=1.33
    else:power*=2.3*(.517 if '广场灯' in name else 1)
    d.energy=power;d.color=col
    if target:
        d.spot_size=rad(angle0);d.spot_blend=.698
    o=bpy.data.objects.new('夜 · '+name,d)
    gc.objects.link(o)
    o.location=loc
    if target:o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
def night_scene():
    sc=renderer(bpy.data.scenes.new('05   蓝调时刻  ·  Abendlicht'),2400,2800)
    g=duplicate_model(sc,'夜','night')
    sc.world=night_sky()
    sc.view_settings.exposure=1.17
    sc.cycles.samples=96
    sc.cycles.adaptive_threshold=.022
    mats={}
    for k in ['clear','rose','kings','pixel','high']:
        m=MAT[k]
        night=m.copy();night.name=m.name+' · 夜'
        for a in night.node_tree.nodes:
            if a.type=='MATH' and a.operation=='ADD':
                a.inputs[1].default_value=.676 if k!='clear' else .187
        mats[m]=night
    noct,gn,pn,on=base('plinthshade','深蓝影棚','3e455d',.011,.589)
    gn.inp(pn,'Emission Color',(.044,.057,.117,1))
    gn.inp(pn,'Emission Strength',.284)
    backdrop(noct)
    mats[MAT['studio']]=noct
    for o in sc.objects:
        if o.type=='MESH':
            for i,m in enumerate(o.data.materials):
                if m in mats:
                    o.material_slots[i].link='OBJECT';o.material_slots[i].material=mats[m]
        if o.type=='LIGHT' and o.data.type=='SUN':
            o.data.color=(.414,.587,1.0)
            o.data.energy=.377
            o.rotation_euler=Vector((.49,.746,-.636)).to_track_quat('-Z','Y').to_euler()
    warm=(1,.679,.411);amber=(1,.529,.223);ivory=(1,.848,.663)
    gc=scene_group(sc,'17/夜景投光',g)
    for y in (-25.3,-14.22,-3.65,4.473,13.23,24.34):
        night_light(gc,(-6,y,1.17),(4.61,y,17.44),2268,51,warm,'三门泛光')
    night_light(gc,(-25,-1.623,23.139),(6,1.53,40.82),7832,43,ivory,'西山墙')
    for l in SIG:
        for p in [(-16,TY*l,26.54),(TX,39.836*l,22.86),(39,34.4*l,27.13)]:
            night_light(gc,p,(TX,TY*l,46.732),13778,38,ivory,'塔楼中部',1.39)
        for f in (0,pi/2,pi,pi*1.5):
            t=(TX,TY*l)
            night_light(gc,v2(off(t,f,16.6),61),v2(off(t,f,4.3),78.456),4374,49,warm,'钟室外层',.729)
            night_light(gc,v2(off(t,f,11.37),92.751),v2(off(t,f,5.811),126.552),4661,29,ivory,'镂空石冠',.451)
        night_light(gc,(TX,TY*l,74.91),None,1576,0,warm,'内梯与角塔',1.466)
        night_light(gc,(TX,TY*l,114.45),None,1783,0,amber,'花窗透光',1.007)
        for x in (30.81,47.829,60.431,100.693,116.837):
            night_light(gc,(x,l*34.622,.941),(x,l*23.3,19.16),2694,53,warm,'外廊投光')
            night_light(gc,(x,l*28.04,22.312),(x,l*7.419,36.326),2795,47,ivory,'高窗投光')
        for x in (X-14.33,X,X+14.33):
            night_light(gc,(x,l*51.778,1.466),(x,l*37.094,20.11),2962,52,warm,'横厅门户')
        night_light(gc,(X,l*58,21.613),(X,39*l,47),9711,51,ivory,'横厅山墙',1.28)
        night_light(gc,(X-7,l*10.961,58.949),(X,0,76.394),2459,37,ivory,'交叉塔',.653)
    for v in (-1.207,-.781,-.356,.106,.591,1.083):
        night_light(gc,v2(off(C,v,32.32),1.868),v2(off(C,v,17.12),21.71),2981,39,warm,'东端回廊')
    for p in [(-16.2,-39.66),(-16.2,36.44),(-16.2,12.37),(34.116,-52.68),(56.547,-52.68),(103.127,-52.68),(127.516,-52.68),(152.52,-41.81),(156.137,32.021),(5.313,40.887),(49.227,40.887)]:
        night_light(gc,v2(p,5.36),None,194,0,amber,'广场灯',.56)
    def flood(p,q,ww,size,co):
        l=bpy.data.lights.new('夜间补光','AREA')
        l.color=co;l.energy=ww*.535;l.size=size;l.shape='DISK'
        o=bpy.data.objects.new('夜 · 泛光灯',l)
        gc.objects.link(o);o.location=p
        o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cream=(1,.836,.615);white=(.803,.894,1.);gold=(1,.664,.356)
    for kk in (-1,1):
        flood((-20,30*kk,58),(12,15*kk,92),29779,17.48,cream)
        flood((15,52*kk,62),(15,15*kk,98),29381,21.25,cream)
        flood((-10,19*kk,101),(15,16*kk,125),18912,11.29,cream)
        flood((-20,10*kk,126),(15,15*kk,146),10018,12.24,gold)
        flood((52,61*kk,13),(69,19*kk,31),23030,28,cream)
        flood((100,63*kk,28),(83,19*kk,34),19836,23,white)
    flood((-32,-2,2),(4,0,22),22200,29,cream)
    flood((4,-43,9),(46,-6,34),26990,23,cream)
    flood((-31,-59,68),(26,4,74),45279,34,white)
    flood((42,-13.83,73),(75,-4.5,84.42),10671,16,cream)
    sc.camera=makecam_link(sc,g['17/建筑摄影'],'N1  ·  夜景西南',(-147.662,-197.125,46.686),(53.946,-2.38,68.492),45.86)
    sc.frame_set(1)
    log('Night',len(sc.objects))
    return sc
# 营建史   55 镜头   24 fps   起点计入，终点不计，按 0 起帧
KINO_H=[
    {'n': 1, 'key': 'title', 'sc': '00', 'start': 0, 'end': 156, 'src': (1, 1), 'a': (-143.8, -149.8, 33.7, 49, -3, 50, 21.44, 0.047, -0.171), 'b': (-116.2, -165.2, 36.8, 49, -3, 51.8, 21.27, 0.044, -0.169), 'sup': '313 — 2026', 'title': '科隆大教堂', 'sub': 'KÖLNER DOM', 'ev': -0.14, 'sun': (0.828, 0.384, -0.496), 'power': 5.62, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 40, 'arc': 1.31, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 2, 'key': 'roman', 'sc': '01', 'start': 156, 'end': 282, 'src': (1, 1), 'a': (-73.62, -98.51, 101.1, 71.11, 0, 1.61, 30.7, 0, 0), 'b': (-39.86, -121.37, 91.611, 72.413, -2.47, 3.856, 31.72, 0, 0), 'sup': '313', 'title': '罗马城的东北角', 'sub': '科隆已有主教，但现址当时是否有教堂，仍无定论。', 'ev': -0.19, 'sun': (0.634, 0.614, -0.462), 'power': 5.63, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 22, 'arc': 2.3, 'ease': 0.58, 'building': False, 'blend': 9},
    {'n': 3, 'key': 'font', 'sc': '01', 'start': 282, 'end': 396, 'src': (97, 97), 'a': (141.338, -12.183, 12.106, 149.1, 0.136, 0.426, 33.25, 0, 0), 'b': (139.892, -8.363, 9.57, 149.446, 0.065, 0.667, 41.962, 0, 0), 'sup': '6 世纪', 'title': '洗礼池留下的证据', 'sub': '出土的八角洗礼池，可以证明附近已有教堂。', 'ev': -0.13, 'sun': (0.699, 0.362, -0.471), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 24, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 4, 'key': 'basilica', 'sc': '01', 'start': 396, 'end': 510, 'src': (193, 193), 'a': (-15.939, -122.144, 57.07, 57.84, 0.072, 10.09, 38.11, 0, 0), 'b': (8.674, -132.559, 51.31, 61.04, 0, 10.426, 39.481, 0, 0), 'sup': '873', 'title': '旧主教座堂祝圣', 'sub': '这座旧教堂的东西两端都设有祭坛。', 'ev': -0.087, 'sun': (0.79, 0.57, -0.73), 'power': 5.04, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 23, 'arc': 1.02, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 5, 'key': 'gero', 'sc': '01', 'start': 510, 'end': 612, 'src': (289, 289), 'a': (61.364, -1.758, 1.589, 68.04, 0, 3.263, 30.17, 0, 0), 'b': (61.311, 0.462, 1.999, 68.04, 0, 3.32, 32.5, 0, 0), 'sup': '约 970', 'title': '盖罗十字架', 'sub': '盖罗大主教委制的木雕，后来在大火中获救。', 'ev': 0.13, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': -0.081, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 6, 'key': 'aisles', 'sc': '01', 'start': 612, 'end': 708, 'src': (385, 385), 'a': (27.162, -123.19, 68.467, 68.104, 0, 9.761, 38.339, 0, 0), 'b': (53.032, -126.651, 74.337, 68.611, 0, 8.621, 39.329, 0, 0), 'sup': '10—11 世纪', 'title': '从三廊到五廊', 'sub': '旧堂南北两侧，各扩建了一条侧廊。', 'ev': -0.063, 'sun': (0.686, 0.691, -0.794), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 22, 'arc': 1.632, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 7, 'key': 'relics', 'sc': '01', 'start': 708, 'end': 822, 'src': (481, 481), 'a': (50.213, -1.317, 2.319, 57.812, 0.11, 2.469, 41.293, 0, 0), 'b': (52.283, -1.65, 2.487, 57.79, 0, 2.116, 40.36, 0, 0), 'sup': '1164 · 07 · 23', 'title': '朝圣者来到科隆', 'sub': '大主教从米兰带回相传属于东方三王的圣物。', 'ev': 0.11, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 8, 'key': 'gold', 'sc': '01', 'start': 822, 'end': 960, 'src': (577, 577), 'a': (53.961, -1.564, 2.374, 57.522, 0.02, 2.09, 37.226, 0, 0), 'b': (54.826, -3.032, 3.147, 57.628, 0.092, 2.092, 40.737, 0, 0), 'sup': '约 1190—1220', 'title': '给圣物造一座金色小堂', 'sub': '金匠用金银、宝石与珐琅，为圣物造了三王圣龛。', 'ev': -0.452, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': -0.168, 'ease': 0.58, 'building': False, 'blend': 6},
    {'n': 9, 'key': 'fire', 'sc': '01', 'start': 960, 'end': 1092, 'src': (595, 673), 'a': (-18.34, -152.363, 94.179, 72.369, -0.64, 12.386, 36.47, 0, 0), 'b': (13.23, -167.072, 93.871, 77.96, 0, 12.265, 36.582, 0, 0), 'sup': '1248', 'title': '拆除旧堂时起火', 'sub': '原想用火拆去东段，西段也被烧毁大半，修好后继续使用。', 'ev': -0.096, 'sun': (0.746, 0.694, -0.618), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 24, 'arc': 1.631, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 10, 'key': 'stone', 'sc': '01', 'start': 1092, 'end': 1206, 'src': (673, 673), 'a': (168.787, -59.373, 43.238, 106.43, -2.612, 5.254, 37.11, 0, 0), 'b': (151.994, -65.187, 36.012, 109.521, -4.062, 5.927, 37.661, 0, 0), 'sup': '1248 · 08 · 15', 'title': '新教堂从东端奠基', 'sub': '大主教康拉德奠基，首任总匠格哈德主持建造。', 'ev': -0.123, 'sun': (-0.622, 0.682, -0.51), 'power': 5.07, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 24, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 11, 'key': 'ring', 'sc': '01', 'start': 1206, 'end': 1326, 'src': (700, 773), 'a': (193.678, -77.426, 72.274, 113.197, -2.56, 11.712, 31.563, 0, 0), 'b': (205.733, -53.874, 70.748, 114.011, -1.885, 12.113, 32.617, 0, 0), 'sup': '约 1265', 'title': '七座礼拜堂相连', 'sub': '内圈还在施工，回廊外侧的小堂已能举行弥撒。', 'ev': 0.073, 'sun': (-0.753, 0.445, -0.654), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': -1.513, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 12, 'key': 'workshop', 'sc': '01', 'start': 1326, 'end': 1452, 'src': (865, 965), 'a': (143.753, 84.871, 52.881, 108.71, 12.291, 16.38, 34.544, 0, 0), 'b': (118.916, 93.068, 47.053, 108.021, 10.252, 17.691, 34.661, 0, 0), 'sup': '1277—约 1300', 'title': '拱廊与扶壁', 'sub': '北侧祭衣间的祭坛已经祝圣，工匠继续砌筑内圈。', 'ev': -0.047, 'sun': (-0.336, -0.859, -0.603), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': -1.04, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 13, 'key': 'eastchoir', 'sc': '01', 'start': 1452, 'end': 1578, 'src': (984, 1061), 'a': (189.117, -125.121, 76.513, 105.346, 0, 28.204, 33.641, 0.003, 0), 'b': (164.882, -128.383, 65.413, 106.773, -0.217, 28.117, 32.875, 0.006, 0), 'sup': '1322 · 09 · 27', 'title': '高唱诗班祝圣', 'sub': '奠基七十四年后，三王圣龛迁入东端正中的礼拜堂。', 'ev': 0.025, 'sun': (-0.697, 0.611, -0.517), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 33, 'arc': 1.378, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 14, 'key': 'choir', 'sc': '01', 'start': 1578, 'end': 1716, 'src': (1057, 1057), 'a': (87.918, 0.143, 2.448, 116.573, 0, 8.072, 20.19, 0.041, 0), 'b': (92.035, 0.043, 3.441, 116.482, 0, 11.641, 20.037, 0.061, 0), 'sup': '1322', 'title': '先有半座大教堂', 'sub': '一道临时墙隔开东端和西边工地，一隔就是五百多年。', 'ev': 0.26, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 15, 'key': 'stalls', 'sc': '01', 'start': 1716, 'end': 1824, 'src': (1057, 1057), 'a': (92.117, 2.13, 1.763, 99.431, 5.398, 1.485, 33.934, 0, 0), 'b': (94.733, 2.143, 1.774, 101.603, 5.283, 1.442, 34.626, 0, 0), 'sup': '14 世纪初', 'title': '橡木里的座次', 'sub': '104 个座席里，特意为教皇和皇帝留了位置。', 'ev': 0.217, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 16, 'key': 'statues', 'sc': '01', 'start': 1824, 'end': 1944, 'src': (1057, 1057), 'a': (98.124, -1.613, 6.578, 109.358, -7.338, 7.197, 35.061, 0, 0), 'b': (101.133, -1.235, 7.762, 111.115, -6.981, 7.265, 35.063, 0, 0), 'sup': '1322', 'title': '十四尊彩色柱像', 'sub': '基督、圣母与十二使徒立在束柱前，头顶有天使奏乐。', 'ev': 0.193, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 17, 'key': 'cage', 'sc': '01', 'start': 1944, 'end': 2064, 'src': (1057, 1057), 'a': (131.384, -1.41, 2.08, 139.442, 0, 2.107, 28.162, 0, 0), 'b': (132.494, -2.389, 2.33, 139.376, 0.04, 2.26, 29.976, 0, 0), 'sup': '1322 起', 'title': '回廊尽头的圣龛', 'sub': '朝圣者绕到东端，隔着铁栅瞻仰圣龛。', 'ev': 0.065, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 29, 'arc': 0.112, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 18, 'key': 'base', 'sc': '01', 'start': 2064, 'end': 2172, 'src': (1153, 1153), 'a': (-50.772, -73.26, 65.914, 23.075, -9.18, 4.781, 41.18, 0, 0), 'b': (-50.666, -61.06, 55.638, 21.228, -11.847, 4.836, 40.461, 0, 0), 'sup': '约 1360', 'title': '石匠转向西端', 'sub': '一枚出土的钱币，帮人们推断出南塔地基的年代。', 'ev': -0.13, 'sun': (0.946, 0.427, -0.522), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 19, 'key': 'peter', 'sc': '01', 'start': 2172, 'end': 2280, 'src': (1345, 1345), 'a': (-9.882, -13.029, 2.886, 6.246, -11.59, 5.889, 28.411, 0, 0), 'b': (-8.742, -11.639, 4.278, 6.188, -11.589, 10.801, 27.58, 0, 0), 'sup': '约 1370—1380', 'title': '彼得门', 'sub': '西面三座大门，只有这一座在中世纪就已部分建成。', 'ev': 0.048, 'sun': (0.849, 0.573, -0.416), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 20, 'key': 'crane', 'sc': '01', 'start': 2280, 'end': 2394, 'src': (1345, 1345), 'a': (-31.36, -36.32, 70.75, 12.974, -17.611, 58.884, 34.196, 0, 0), 'b': (-20.569, -49.812, 68.236, 14.938, -17.614, 59.83, 32.116, 0, 0), 'sup': '1448—1449', 'title': '钟声先于塔尖', 'sub': '两口大钟先后铸成。南塔建到约 56 米，塔上留着木吊机。', 'ev': -0.076, 'sun': (0.854, 0.436, -0.562), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.746, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 21, 'key': 'pause', 'sc': '01', 'start': 2394, 'end': 2532, 'src': (1441, 1441), 'a': (-112.988, -162.744, 104.232, 68.013, -0.468, 23.377, 42.781, 0, 0), 'b': (-76.183, -186.328, 98.019, 73.487, 1.761, 25.211, 42.22, 0, 0), 'sup': '1520 年代', 'title': '停工三百余年', 'sub': '高耸的东端、低矮的临时屋顶和半截西塔，伴随了几代科隆人。', 'ev': -0.076, 'sun': (0.776, 0.796, -0.564), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 35, 'arc': -2.169, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 22, 'key': 'halo', 'sc': '01', 'start': 2532, 'end': 2640, 'src': (1537, 1537), 'a': (106.371, 17.91, 2.583, 115.927, 19.186, 4.146, 32.557, 0, 0), 'b': (108.529, 18.468, 2.576, 115.914, 19.23, 4.04, 33.094, 0, 0), 'sup': '1683', 'title': '十字架添上金色光轮', 'sub': '主体工程停了，堂内却多了一层巴洛克装饰。', 'ev': 0.296, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 31, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 23, 'key': 'closed', 'sc': '01', 'start': 2640, 'end': 2748, 'src': (1633, 1633), 'a': (37.222, -1.434, 2.574, 48.854, -2.146, 3.139, 24.413, 0, 0), 'b': (39.873, -2.82, 2.031, 50.334, -2.329, 2.568, 25.463, 0, 0), 'sup': '1794—1796', 'title': '礼拜中止', 'sub': '法军占领科隆两年后，教堂关闭，曾用作仓库和战俘营。', 'ev': -0.49, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 24, 'key': 'return', 'sc': '01', 'start': 2748, 'end': 2832, 'src': (1729, 1729), 'a': (133.129, -0.949, 2.289, 139.42, 0, 2.013, 31.291, 0, 0), 'b': (134.186, -0.07, 2.211, 139.418, 0.018, 2.037, 32.786, 0, 0), 'sup': '1803—1804', 'title': '重新开门', 'sub': '礼拜恢复，转移避险的圣物也回到科隆。', 'ev': 0.014, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 25, 'key': 'darmstadt', 'sc': '06', 'start': 2832, 'end': 2916, 'src': (1, 1), 'a': (-1.187, -2.144, 1.419, -0.327, -1.318, 0, 53.434, 0, 0), 'b': (-0.983, -1.937, 1.432, -0.289, -1.101, 0, 53.262, 0, 0), 'sup': '1814', 'title': '阁楼里的北塔图', 'sub': '达姆施塔特的旅店里，找到了半幅西立面图。', 'ev': 0.119, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 24, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 26, 'key': 'paris', 'sc': '06', 'start': 2916, 'end': 3018, 'src': (120, 120), 'a': (-0.331, -2.976, 1.15, -0.03, -1.224, 0, 35.767, 0, 0), 'b': (0.047, -2.719, 1.422, 0.044, -0.812, 0, 34.837, 0, 0), 'sup': '1816', 'title': '另一部分在巴黎', 'sub': '20 张羊皮纸拼成一幅 4.05 米高的图。', 'ev': 0.119, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 27, 'key': 'lodge', 'sc': '01', 'start': 3018, 'end': 3126, 'src': (1921, 1921), 'a': (196.171, -74.612, 37.019, 121.793, -4.857, 24.861, 31.626, 0, 0), 'b': (199.531, -45.285, 43.286, 119.96, -3.147, 27.914, 30.111, 0, 0), 'sup': '1822—1824', 'title': '重建营造工坊', 'sub': '续建之前，工匠先修复东端的屋顶和飞扶壁。', 'ev': 0.031, 'sun': (-0.777, 0.57, -0.795), 'power': 5.34, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 31, 'arc': -1.78, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 28, 'key': 'restart', 'sc': '01', 'start': 3126, 'end': 3246, 'src': (2017, 2017), 'a': (-45.733, -121.449, 59.226, 57.654, -10.968, 28.413, 28.232, 0.009, 0), 'b': (-17.846, -134.816, 54.734, 64.701, -10.253, 27.341, 28.408, 0.009, 0), 'sup': '1842', 'title': '普鲁士国王为续建奠基', 'sub': '科隆市民成立建堂协会，后来筹集了约六成续建经费。', 'ev': 0.081, 'sun': (0.856, 0.814, -0.655), 'power': 5.203, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 31, 'arc': -1.38, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 29, 'key': 'flag', 'sc': '01', 'start': 3246, 'end': 3330, 'src': (2113, 2113), 'a': (-11.962, -37.672, 71.443, 14.234, -16.14, 65.074, 33.637, 0, 0), 'b': (-5.841, -40.231, 70.439, 14.56, -16.202, 65.722, 33.868, 0, 0), 'sup': '1848', 'title': '奠基六百周年', 'sub': '黑、红、金三色旗升上南塔。', 'ev': -0.047, 'sun': (0.639, 0.677, -0.573), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 30, 'key': 'transept', 'sc': '01', 'start': 3330, 'end': 3444, 'src': (2133, 2215), 'a': (24.984, -161.863, 81.759, 71.727, -6.262, 28.419, 31.267, 0, 0), 'b': (53.645, -161.673, 69.373, 75.948, -7.162, 29.403, 29.99, 0, 0), 'sup': '1848—1855', 'title': '横厅逐渐成形', 'sub': '侧廊已经封顶，中殿先在三拱廊上方搭起临时屋顶。', 'ev': 0.016, 'sun': (0.432, 0.837, -0.692), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': -1.672, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 31, 'key': 'roof', 'sc': '01', 'start': 3444, 'end': 3552, 'src': (2234, 2311), 'a': (12.837, -181.315, 94.719, 69.33, 0, 43.361, 28.742, 0, 0), 'b': (-16.026, -170.361, 102.661, 67.073, 0, 46.529, 28.213, 0.018, 0), 'sup': '1860—1861', 'title': '屋架先合龙', 'sub': '总匠茨维尔纳选用铁屋架，既轻，也能减少可燃物。', 'ev': 0.018, 'sun': (0.659, 0.815, -0.573), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 33, 'arc': 1.13, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 32, 'key': 'iron', 'sc': '01', 'start': 3552, 'end': 3654, 'src': (2305, 2305), 'a': (39.862, -0.66, 36.851, 54.776, 0.092, 44.62, 19.181, 0, 0), 'b': (44.67, -0.544, 38.245, 58.635, 0.191, 47.227, 19.63, 0, 0), 'sup': '1860—1861', 'title': '仰望铁屋架', 'sub': '此时石拱顶和飞扶壁都还没建成。', 'ev': 0.013, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 33, 'key': 'open', 'sc': '01', 'start': 3654, 'end': 3774, 'src': (2391, 2408), 'a': (103.891, 0.744, 31.149, 86.556, 0, 34.961, 19.471, 0.005, 0), 'b': (99.384, -0.277, 25.124, 65.217, 0.135, 19.217, 18.836, 0.024, 0), 'sup': '1863', 'title': '中殿与唱诗班贯通', 'sub': '工匠拆去彩绘隔墙，两座西塔之间仍未完工。', 'ev': 0.204, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 34, 'key': 'takeoff', 'sc': '01', 'start': 3774, 'end': 3876, 'src': (2522, 2596), 'a': (-61.34, -81.966, 88.833, 17.211, -6.844, 44.666, 36.637, 0, 0), 'b': (-42.658, -91.136, 83.74, 18.971, -5.379, 44.639, 36.021, 0, 0), 'sup': '1868', 'title': '老吊机退场', 'sub': '吊臂几经更换，四百多年的地标终于为双塔续建让路。', 'ev': -0.047, 'sun': (0.819, 0.732, -0.561), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': -0.621, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 35, 'key': 'octagon', 'sc': '01', 'start': 3876, 'end': 3990, 'src': (2616, 2697), 'a': (-107.556, -61.948, 87.477, 23.973, -1.376, 60.343, 27.31, 0, 0), 'b': (-101.331, -81.312, 94.771, 21.316, -3.687, 71.238, 25.932, 0.051, 0), 'sup': '19 世纪 70 年代', 'title': '方塔过渡到八角层', 'sub': '方形塔身四角，各立起一簇小尖塔。', 'ev': 0.011, 'sun': (0.748, 0.51, -0.437), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 33, 'arc': 1.141, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 36, 'key': 'tracery', 'sc': '01', 'start': 3990, 'end': 4110, 'src': (2716, 2790), 'a': (-66.613, -47.169, 127.713, 15.877, -6.28, 116.429, 27.212, 0, 0), 'b': (-52.772, -77.548, 137.286, 16.342, -7.223, 123.445, 25.837, 0.051, 0), 'sup': '1876—1880', 'title': '镂空的石塔冠', 'sub': '八条石肋向塔尖收拢，光和风从肋间的花饰穿过。', 'ev': -0.061, 'sun': (0.776, 0.476, -0.417), 'power': 5.246, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 38, 'arc': 0.86, 'ease': 0.58, 'building': True, 'blend': 0},
    {'n': 37, 'key': 'finish', 'sc': '01', 'start': 4110, 'end': 4266, 'src': (2785, 2785), 'a': (-211.034, -102.256, 35.073, 49.666, -3.468, 44.775, 23.826, 0.067, 0), 'b': (-175.325, -158.74, 40.296, 50.736, -3.783, 52.136, 23.953, 0.048, 0), 'sup': '1880', 'title': '双塔封顶', 'sub': '从奠基到竣工，历时 632 年，其中三百多年主体工程停建。', 'ev': -0.046, 'sun': (0.84, 0.333, -0.447), 'power': 5.58, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 40, 'arc': 2.27, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 38, 'key': 'finial', 'sc': '01', 'start': 4266, 'end': 4356, 'src': (2785, 2785), 'a': (-10.473, -36.623, 155.819, 15.13, -15.29, 149.738, 39.743, 0, 0), 'b': (3.973, -44.176, 158.777, 15.081, -15.812, 151.667, 39.619, 0, 0), 'sup': '1880', 'title': '最后的十字花', 'sub': '南塔高 157.22 米，北塔低 4 厘米。', 'ev': 0.027, 'sun': (0.65, 0.634, -0.326), 'power': 5.496, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 37, 'arc': 0.83, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 39, 'key': 'spalling', 'sc': '01', 'start': 4356, 'end': 4458, 'src': (2977, 2977), 'a': (171.647, -79.38, 37.613, 116.988, -13.643, 28.563, 37.868, 0, 0), 'b': (157.916, -83.307, 36.281, 116.533, -13.482, 25.499, 37.354, 0, 0), 'sup': '1906', 'title': '天使的一片翅膀坠落', 'sub': '正门上方石雕坠落，工坊开始长期修护。', 'ev': 0.061, 'sun': (-0.413, 0.932, -0.621), 'power': 5.078, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 40, 'key': 'silence', 'sc': '01', 'start': 4458, 'end': 4542, 'src': (3073, 3073), 'a': (16.617, -22.439, 54.153, 14.989, -17.561, 55.609, 23.54, 0, 0), 'b': (16.273, -22.539, 54.253, 14.84, -17.493, 55.535, 24.514, 0, 0), 'sup': '1918', 'title': '空出来的钟位', 'sub': '一战期间，皇帝钟被拆解，铜材用于战争。', 'ev': 1.269, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 4},
    {'n': 41, 'key': 'peterbell', 'sc': '01', 'start': 4542, 'end': 4680, 'src': (3169, 3169), 'a': (16.273, -22.539, 54.253, 14.84, -17.493, 55.535, 24.514, 0, 0), 'b': (15.624, -22.191, 54.187, 15.041, -17.59, 55.64, 22.002, 0, 0), 'sup': '1924 · 12 · 06', 'title': '圣彼得大钟升塔', 'sub': '工匠把重约 24 吨的新钟，一路吊上南塔 53 米高的钟室。', 'ev': 1.219, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 35, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 42, 'key': 'protect', 'sc': '01', 'start': 4680, 'end': 4788, 'src': (3265, 3265), 'a': (92.932, 0.316, 3.318, 116.406, 0, 6.81, 23.411, 0, 0), 'b': (96.573, 0.037, 3.076, 116.547, 0, 6.014, 22.646, 0, 0), 'sup': '1939', 'title': '用木箱保护柱像', 'sub': '中世纪彩窗拆下转移，留在原地的雕像用木板和沙袋保护。', 'ev': 0.026, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 43, 'key': 'brick', 'sc': '01', 'start': 4788, 'end': 4872, 'src': (3361, 3361), 'a': (-13.232, 22.43, 4.929, 1.491, 24.334, 8.078, 22.789, 0, 0), 'b': (-11.758, 20.523, 6.665, 1.489, 24.785, 8.131, 22.641, 0, 0), 'sup': '1943 · 11', 'title': '用砖托住北塔', 'sub': '塔柱被炸出缺口，工人用砖紧急填补。', 'ev': -0.274, 'sun': (0.852, -0.462, -0.513), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 44, 'key': 'war', 'sc': '01', 'start': 4872, 'end': 4980, 'src': (3457, 3457), 'a': (77.443, 7.774, 12.235, 79.163, 24.076, 35.862, 18.793, 0.008, 0), 'b': (79.518, 14.518, 18.829, 79.189, 25.511, 41.198, 18.513, 0.026, 0), 'sup': '1945', 'title': '双塔尚在，拱顶残缺', 'sub': '22 跨大拱顶中，9 跨被毁，另有 6 跨严重受损。', 'ev': 0.219, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 45, 'key': 'partition', 'sc': '01', 'start': 4980, 'end': 5082, 'src': (3553, 3553), 'a': (91.224, -4.67, 5.215, 73.322, 6.672, 12.666, 17.263, 0, 0), 'b': (85.935, -5.726, 6.374, 73.34, 7.792, 14.099, 16.817, 0, 0), 'sup': '1948', 'title': '又竖起一道隔墙', 'sub': '东部先行开放，北横厅搭了临时天花，中殿仍在抢修。', 'ev': 0.193, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 29, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 46, 'key': 'reopen', 'sc': '01', 'start': 5082, 'end': 5190, 'src': (3649, 3649), 'a': (110.266, -0.218, 4.363, 26.741, 0, 12.006, 20.651, 0, 0), 'b': (105.561, 0.044, 3.548, 26.911, 0, 15.058, 21.094, 0, 0), 'sup': '1956', 'title': '中殿重新开放', 'sub': '站在唱诗班里，人们再次望见西端的大窗。', 'ev': 0.237, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 47, 'key': 'star', 'sc': '01', 'start': 5190, 'end': 5286, 'src': (3841, 3841), 'a': (123.131, -57.44, 92.547, 79.22, -0.431, 86.723, 27.236, 0.014, 0), 'b': (135.421, -44.164, 95.764, 79.254, -0.273, 87.165, 27.842, 0.008, 0), 'sup': '1965—1973', 'title': '八位天使守着交叉塔', 'sub': '早在十九世纪，塔顶就已经有了星形装饰。', 'ev': 0.016, 'sun': (-0.657, 0.721, -0.383), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': -0.54, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 48, 'key': 'heritage', 'sc': '01', 'start': 5286, 'end': 5382, 'src': (4033, 4033), 'a': (202.291, -191.794, 113.164, 69.94, 0, 59.451, 23.084, 0.029, 0), 'b': (235.466, -163.467, 109.152, 70.079, -2.11, 59.776, 23.208, 0.028, 0), 'sup': '1996', 'title': '列入世界遗产名录', 'sub': '在远处能否望见双塔，也成了日后的保护议题。', 'ev': 0.024, 'sun': (-0.414, 0.736, -0.458), 'power': 5.014, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 33, 'arc': 1.133, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 49, 'key': 'organ', 'sc': '01', 'start': 5382, 'end': 5478, 'src': (4129, 4129), 'a': (45.664, -5.184, 17.253, 60.949, 5.686, 22.978, 19.959, 0, 0), 'b': (49.764, -4.473, 17.627, 60.291, 5.871, 23.737, 17.232, 0, 0), 'sup': '1998', 'title': '悬在中殿的管风琴', 'sub': '北侧高处，新添了一座燕巢式管风琴。', 'ev': 0.061, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 31, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 50, 'key': 'replacement', 'sc': '01', 'start': 5478, 'end': 5574, 'src': (4321, 4321), 'a': (-13.232, 22.43, 4.929, 1.491, 24.334, 8.078, 22.789, 0, 0), 'b': (-11.758, 20.523, 6.665, 1.489, 24.785, 8.131, 22.641, 0, 0), 'sup': '2004—2005', 'title': '北塔换石', 'sub': '六十多年后，修复石材覆盖了战时的补砖。', 'ev': 0.05, 'sun': (0.852, -0.462, -0.513), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 51, 'key': 'glass', 'sc': '01', 'start': 5574, 'end': 5682, 'src': (4417, 4417), 'a': (77.152, -12.316, 25.676, 79.246, -36.112, 33.789, 31.582, 0, 0), 'b': (80.383, -14.879, 29.449, 79.19, -36.159, 36.762, 32.052, 0, 0), 'sup': '2007', 'title': '南横厅重新着色', 'sub': '里希特的新窗用了 72 种颜色、11,263 块玻璃。', 'ev': -0.377, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 52, 'key': 'spout', 'sc': '01', 'start': 5682, 'end': 5784, 'src': (4513, 4513), 'a': (45.068, 32.32, 19.513, 48.638, 27.514, 19.81, 74.113, 0, 0), 'b': (46.048, 32.388, 19.828, 48.664, 27.49, 19.834, 68.516, 0, 0), 'sup': '今日 · 北侧廊', 'title': '双角龙吐水兽', 'sub': '工匠补塑残损的头和翅膀，再用玄武岩雕出替身。', 'ev': -0.096, 'sun': (0.566, -0.816, -0.471), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 33, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 53, 'key': 'repair', 'sc': '01', 'start': 5784, 'end': 5898, 'src': (4513, 4513), 'a': (17.054, -76.699, 39.086, 60.853, -26.881, 26.824, 32.472, 0, 0), 'b': (29.262, -78.741, 43.001, 60.834, -28.178, 28.921, 31.368, 0, 0), 'sup': '2026', 'title': '工坊仍在工作', 'sub': '石匠和玻璃修复师仍在照料这座教堂。', 'ev': -0.037, 'sun': (0.863, 0.415, -0.65), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 34, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 54, 'key': 'evening', 'sc': '05', 'start': 5898, 'end': 6024, 'src': (1, 1), 'a': (-138.571, -178.171, 42.393, 48.844, -4.831, 57.644, 23.744, 0.043, 0), 'b': (-157.855, -153.475, 39.38, 47.214, -3.371, 58.416, 23.6, 0.041, 0), 'sup': '科隆 · 今日', 'title': '科隆大教堂', 'sub': '1880 年，建堂庆典落幕。修护的历史仍在延续。', 'ev': 1.185, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 44, 'arc': -0.87, 'ease': 0.58, 'building': False, 'blend': 0},
    {'n': 55, 'key': 'end', 'sc': '05', 'start': 6024, 'end': 6120, 'src': (1, 1), 'a': (-157.855, -153.475, 39.38, 47.214, -3.371, 58.416, 23.6, 0.041, 0), 'b': (-162.852, -145.583, 38.83, 46.91, -3.251, 58.591, 23.481, 0.041, 0), 'sup': '313 — 2026', 'title': '科隆大教堂', 'sub': '建筑史复原  ·  局部为推演  ·  史料见图册', 'ev': 1.185, 'sun': (0.79, 0.57, -0.73), 'power': 4.83, 'angle': 0.037, 'col': (1.0, 0.815, 0.623), 'ss': 44, 'arc': 0.0, 'ease': 0.58, 'building': False, 'blend': 0},
]
# 分步装配   28 镜头   24 fps   起点计入，终点不计，按 0 起帧
KINO_A=[
    {'n': 1, 'key': 's00', 'sc': '02', 'start': 0, 'end': 96, 'src': (1801, 1801), 'a': (-134.414, -156.819, 94.451, 62.711, -1.75, 57.027, 19.816, 0.029, -0.177), 'b': (-116.532, -168.516, 92.727, 62.17, -1.792, 58.253, 19.972, 0.028, -0.172), 'sup': 'KÖLNER DOM', 'title': '从基台到塔尖', 'sub': '科隆大教堂  ·  26 步模型装配', 'ev': -0.086, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 1.34, 'ease': 0.539, 'building': False, 'blend': 0},
    {'n': 2, 'key': 's01', 'sc': '02', 'start': 96, 'end': 192, 'src': (1, 1), 'a': (51.751, -52.126, 207.53, 70.412, 0, 0.07, 35.235, 0, 0), 'b': (66.809, -27.459, 201.11, 71.566, 0, 0.088, 35.779, 0, 0), 'sup': '01 / 26', 'title': '场地与零标高', 'sub': '以室内地坪为零点，定出东西中轴和横厅位置。', 'ev': -0.044, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 16, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 3, 'key': 's02', 'sc': '02', 'start': 192, 'end': 288, 'src': (23, 36), 'a': (66.809, -27.459, 201.11, 71.566, 0, 0.088, 35.779, 0, 0), 'b': (71.122, -14.038, 195.473, 72.202, 0, 0.111, 37.672, 0, 0), 'sup': '02 / 26', 'title': '基台与石铺地', 'sub': '沿十字形轮廓铺设基台，在东端收成多边形。', 'ev': -0.044, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 16, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 4, 'key': 's03', 'sc': '02', 'start': 288, 'end': 384, 'src': (110, 127), 'a': (-76.913, -124.598, 123.725, 66.831, -0.604, 6.5, 39.91, 0, 0), 'b': (-53.46, -131.922, 115.002, 69.221, 0, 6.764, 38.848, 0, 0), 'sup': '03 / 26', 'title': '中殿及交叉墩', 'sub': '沿中殿立起束柱，用四根大墩框出交叉部。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 20, 'arc': 0.801, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 5, 'key': 's04', 'sc': '02', 'start': 384, 'end': 480, 'src': (169, 202), 'a': (-53.46, -131.922, 115.002, 69.221, 0, 6.764, 38.848, 0, 0), 'b': (-18.276, -147.474, 110.124, 71.515, 0.07, 6.961, 37.782, 0, 0), 'sup': '04 / 26', 'title': '侧廊与回廊柱网', 'sub': '中轴两边各加两条侧廊，向东转成环形柱列。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 20, 'arc': 1.257, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 6, 'key': 's05', 'sc': '02', 'start': 480, 'end': 576, 'src': (243, 273), 'a': (185.297, -68.816, 60.462, 117.657, -2.523, 11.768, 35.816, 0, 0), 'b': (197.116, -41.619, 55.34, 118.284, -2.126, 12.492, 37.167, 0, 0), 'sup': '05 / 26', 'title': '东端放射礼拜堂', 'sub': '沿回廊分出七座礼拜堂，分别旋转窗墙和墙墩。', 'ev': 0.01, 'sun': (-0.694, 0.553, -0.675), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': -1.121, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 7, 'key': 's06', 'sc': '02', 'start': 576, 'end': 672, 'src': (309, 351), 'a': (13.943, -102.227, 47.667, 59.912, -4.674, 10.477, 38.222, 0, 0), 'b': (33.267, -105.993, 45.356, 67.225, -3.468, 10.952, 38.46, 0, 0), 'sup': '06 / 26', 'title': '侧廊窗墙与外墩', 'sub': '逐跨装入尖拱窗，将外侧墩柱对准柱网。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.872, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 8, 'key': 's07', 'sc': '02', 'start': 672, 'end': 768, 'src': (389, 415), 'a': (17.162, -1.057, 5.938, 52.764, -0.366, 12.954, 18.606, 0, 0), 'b': (23.814, 0.112, 6.224, 59.265, -0.119, 13.814, 18.318, 0, 0), 'sup': '07 / 26', 'title': '大拱廊及三拱廊', 'sub': '大拱廊跨过束柱，上面再加一层细密的三拱廊。', 'ev': 0.111, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 24, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 9, 'key': 's08', 'sc': '02', 'start': 768, 'end': 864, 'src': (462, 477), 'a': (52.323, -103.883, 22.92, 78.348, -32.66, 12.406, 32.722, 0, 0), 'b': (67.531, -107.41, 20.213, 79.334, -30.489, 13.441, 33.244, 0, 0), 'sup': '08 / 26', 'title': '横厅基座与门廊', 'sub': '在南北横厅装入门廊和角墩，给上层山墙留位。', 'ev': 0.01, 'sun': (0.556, 0.774, -0.602), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.895, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 10, 'key': 's09', 'sc': '02', 'start': 864, 'end': 960, 'src': (525, 575), 'a': (-72.643, -40.15, 19.944, 13.479, -1.531, 12.137, 32.377, 0, 0), 'b': (-79.622, -17.671, 15.737, 12.882, -0.54, 12.111, 34.673, 0, 0), 'sup': '09 / 26', 'title': '塔脚与西面三门', 'sub': '先定双塔塔脚，再把三重门廊嵌入厚墙。', 'ev': 0.01, 'sun': (0.885, 0.417, -0.52), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 1.287, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 11, 'key': 's10', 'sc': '02', 'start': 960, 'end': 1056, 'src': (607, 628), 'a': (28.336, -46.871, 58.13, 55.144, -9.455, 16.968, 32.353, 0, 0), 'b': (39.419, -45.027, 57.172, 61.31, -9.949, 17.613, 34.207, 0, 0), 'sup': '10 / 26', 'title': '侧廊肋架与拱壳', 'sub': '用交叉肋定位拱顶，再补齐肋间弯曲的拱壳。', 'ev': 0.01, 'sun': (0.674, 0.584, -0.834), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.434, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 12, 'key': 's11', 'sc': '02', 'start': 1056, 'end': 1152, 'src': (692, 715), 'a': (14.887, -92.633, 58.368, 67.305, -4.953, 25.746, 32.631, 0, 0), 'b': (35.158, -100.346, 55.11, 74.156, -3.159, 27.217, 32.115, 0, 0), 'sup': '11 / 26', 'title': '高侧窗与竖肋', 'sub': '竖肋接续下层的束柱，高侧窗把光引向中殿。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': -1.172, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 13, 'key': 's12', 'sc': '02', 'start': 1152, 'end': 1248, 'src': (767, 782), 'a': (45.469, -167.076, 41.713, 79.115, -32.384, 33.673, 33.937, 0, 0), 'b': (67.114, -171.253, 38.761, 79.135, -31.538, 33.939, 33.92, 0, 0), 'sup': '12 / 26', 'title': '横厅山墙和角塔', 'sub': '在门廊上方竖起巨窗、透雕山墙和两座角塔。', 'ev': 0.01, 'sun': (0.339, 0.94, -0.542), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': 0.794, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 14, 'key': 's13', 'sc': '02', 'start': 1248, 'end': 1344, 'src': (831, 841), 'a': (179.235, -80.706, 77.52, 114.169, -5.746, 20.147, 38.461, 0, 0), 'b': (193.67, -64.813, 72.776, 115.313, -5.615, 20.201, 38.677, 0, 0), 'sup': '13 / 26', 'title': '侧廊及环廊屋面', 'sub': '让低屋面随回廊转折，接好小堂与侧廊。', 'ev': 0.01, 'sun': (-0.544, 0.683, -0.748), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 25, 'arc': -1.537, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 15, 'key': 's14', 'sc': '02', 'start': 1344, 'end': 1440, 'src': (892, 909), 'a': (149.154, -78.79, 89.223, 87.239, -1.823, 42.852, 36.348, 0, 0), 'b': (134.797, -83.266, 89.891, 83.986, -1.27, 44.138, 35.179, 0, 0), 'sup': '14 / 26', 'title': '高区铁屋架', 'sub': '长堂与横厅先用铁架，唱诗班上方于 1883 年换成铁架。', 'ev': 0.01, 'sun': (-0.531, 0.55, -0.801), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': 0.501, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 16, 'key': 's15', 'sc': '02', 'start': 1440, 'end': 1536, 'src': (959, 1008), 'a': (163.212, -70.369, 38.149, 113.626, -9.415, 27.621, 35.861, 0, 0), 'b': (148.352, -75.808, 36.096, 109.289, -10.611, 27.889, 36.143, 0, 0), 'sup': '15 / 26', 'title': '双层飞扶壁', 'sub': '从外墩架起上下两道飞拱，连接高墙与外扶壁。', 'ev': 0.01, 'sun': (-0.453, 0.829, -0.534), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': 0.664, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 17, 'key': 's16', 'sc': '02', 'start': 1536, 'end': 1632, 'src': (1058, 1082), 'a': (30.71, -0.835, 10.185, 54.731, 0.342, 36.579, 18.092, 0, 0), 'b': (36.731, 0.422, 11.546, 59.665, 0.121, 40.616, 17.977, 0, 0), 'sup': '16 / 26', 'title': '高区拱顶与拱心石', 'sub': '合拢中殿高拱，最后在肋线的交点放上拱心石。', 'ev': 0.166, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 30, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 18, 'key': 's17', 'sc': '02', 'start': 1632, 'end': 1728, 'src': (1132, 1150), 'a': (51.756, -116.936, 102.499, 78.56, -0.562, 43.527, 35.62, 0, 0), 'b': (29.629, -108.816, 95.955, 71.331, -1.272, 43.681, 36.19, 0, 0), 'sup': '17 / 26', 'title': '铅板与屋脊花饰', 'sub': '铺设分片铅屋面，沿两道屋脊排列花饰。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 26, 'arc': -0.668, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 19, 'key': 's18', 'sc': '02', 'start': 1728, 'end': 1824, 'src': (1177, 1216), 'a': (126.186, -87.537, 78.103, 79.171, -1.212, 76.858, 31.073, 0, 0), 'b': (145.184, -73.331, 82.481, 79.187, -1.192, 80.635, 29.194, 0, 0), 'sup': '18 / 26', 'title': '中央交叉塔', 'sub': '在屋脊交点立起小塔，安放八位天使和塔顶的星。', 'ev': 0.01, 'sun': (-0.624, 0.719, -0.529), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': -1.253, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 20, 'key': 's19', 'sc': '02', 'start': 1824, 'end': 1920, 'src': (1248, 1296), 'a': (-121.937, -45.684, 42.596, 17.416, -2.469, 30.731, 36.727, 0, 0), 'b': (-123.964, -20.265, 40.891, 16.871, -0.795, 31.912, 36.061, 0, 0), 'sup': '19 / 26', 'title': '西立面第二层', 'sub': '接高两塔外墙，装入西大窗和中央山墙。', 'ev': 0.01, 'sun': (0.811, 0.499, -0.462), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': 1.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 21, 'key': 's20', 'sc': '02', 'start': 1920, 'end': 2016, 'src': (1320, 1364), 'a': (-111.234, -63.171, 71.161, 17.678, -1.848, 58.923, 32.224, 0, 0), 'b': (-98.656, -79.564, 78.439, 16.761, -2.473, 59.15, 32.812, 0, 0), 'sup': '20 / 26', 'title': '第三层与钟室', 'sub': '方塔继续升高，南塔内部放入钟架和钟组。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': -0.796, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 22, 'key': 's21', 'sc': '02', 'start': 2016, 'end': 2112, 'src': (1387, 1437), 'a': (-80.913, -62.157, 100.833, 17.251, -1.96, 81.426, 32.589, 0, 0), 'b': (-68.718, -76.282, 106.141, 16.221, -2.188, 84.38, 32.12, 0, 0), 'sup': '21 / 26', 'title': '八角层与扶壁塔簇', 'sub': '用角部的小尖塔衔接方形塔身与上方的八角层。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 27, 'arc': -0.776, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 23, 'key': 's22', 'sc': '02', 'start': 2112, 'end': 2208, 'src': (1466, 1505), 'a': (-78.62, -50.337, 126.921, 15.222, -3.941, 117.836, 29.582, 0, 0), 'b': (-62.338, -75.726, 135.219, 15.187, -4.497, 120.668, 29.519, 0, 0), 'sup': '22 / 26', 'title': '镂空石肋与花轮', 'sub': '每塔的八根石肋向内收拢，肋间填入透雕花轮。', 'ev': 0.01, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 29, 'arc': 0.855, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 24, 'key': 's23', 'sc': '02', 'start': 2208, 'end': 2304, 'src': (1579, 1585), 'a': (-13.638, -35.327, 155.681, 15.14, -14.861, 150.777, 39.871, 0, 0), 'b': (-1.518, -43.993, 157.872, 15.821, -15.981, 152.022, 40.093, 0, 0), 'sup': '23 / 26', 'title': '十字花封顶', 'sub': '将两朵十字花分别对准塔冠，保留四厘米高差。', 'ev': 0.01, 'sun': (0.525, 0.67, -0.351), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 28, 'arc': 1.075, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 25, 'key': 's24', 'sc': '02', 'start': 2304, 'end': 2400, 'src': (1614, 1643), 'a': (88.554, 0.213, 2.307, 113.889, -0.072, 4.376, 22.59, 0, 0), 'b': (92.578, -0.142, 2.464, 112.671, 0.184, 4.811, 23.23, 0, 0), 'sup': '24 / 26', 'title': '高祭坛与木雕座', 'sub': '沿唱诗班两边排列 104 个座席，东端装入高祭坛。', 'ev': 0.272, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 26, 'key': 's25', 'sc': '02', 'start': 2400, 'end': 2496, 'src': (1682, 1717), 'a': (113.714, -3.252, 3.335, 122.037, 0.169, 3.498, 32.643, 0, 0), 'b': (116.782, -3.779, 3.675, 122.232, 0.18, 3.764, 33.012, 0, 0), 'sup': '25 / 26', 'title': '彩雕与堂内陈设', 'sub': '把三王圣龛安在祭坛后方，补齐祭台和长椅。', 'ev': -0.151, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 27, 'key': 's26', 'sc': '02', 'start': 2496, 'end': 2592, 'src': (1746, 1802), 'a': (44.93, -5.423, 15.514, 60.411, 6.146, 22.457, 19.372, 0, 0), 'b': (49.122, -4.696, 17.143, 60.552, 6.167, 24.016, 16.822, 0, 0), 'sup': '26 / 26', 'title': '管风琴与广场比例', 'sub': '悬起燕巢式管风琴，在广场增添人物和树木。', 'ev': 0.177, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 32, 'arc': 0.0, 'ease': 0.539, 'building': True, 'blend': 0},
    {'n': 28, 'key': 's27', 'sc': '02', 'start': 2592, 'end': 2688, 'src': (1801, 1801), 'a': (-104.24, -181.729, 84.835, 60.273, -2.184, 59.316, 21.091, 0.028, -0.156), 'b': (-136.184, -179.695, 76.129, 57.394, -3.519, 61.932, 21.11, 0.032, -0.15), 'sup': 'KÖLNER DOM', 'title': '科隆大教堂', 'sub': '26 步装配完成  ·  Blender 场景 02 可逐步查看', 'ev': -0.093, 'sun': (0.727, 0.51, -0.636), 'power': 4.93, 'angle': 0.036, 'col': (1.0, 0.815, 0.623), 'ss': 34, 'arc': -1.339, 'ease': 0.539, 'building': False, 'blend': 0},
]
def kino_interp(a,b,v):return a+(b-a)*v
def kino_smooth0(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def kino_pose(shot,t):
    f=kino_interp(t,kino_smooth0(t),shot['ease'])
    if shot['key']=='open':f=.129*t+.871*kino_smooth0((t-.208)/.792)
    p=[kino_interp(a,b,f) for a,b in zip(shot['a'],shot['b'])]
    if shot['arc']!=0:
        dx=shot['b'][0]-shot['a'][0];dy=shot['b'][1]-shot['a'][1]
        k=math.sin(pi*f)*shot['arc']/(math.hypot(dx,dy)+1e-11)
        p[0]+=k*dy;p[1]-=k*dx
    rt=kino_smooth0((t-.09)/.68) if shot['building'] else f
    return p,round(kino_interp(*shot['src'],rt))

# 第二种历史观看方式。只链接历史场景的集合，改动同一批构件即可同步两场。
def close_history():
    sc=renderer(bpy.data.scenes.new('07   历史特写  ·  Zeitfenster'),1920,1440)
    sc.frame_end=S.frame_end
    for c in S.collection.children:sc.collection.children.link(c)
    col=scene_group(sc,'17/年代特写',{})
    # An eye-level reading of the historic markers, not a camera with a literal historic viewpoint.
    shots={
        550:((141.142,-11.587,10.682),(149.425,0,.871),33),
        970:((61.235,-1.702,1.877),(68.11,0,3.355),33),
        1164:((53.956,-1.814,2.691),(57.801,0,1.877),42),
        1230:((54.145,-2.311,3.251),(57.576,0,2.111),46.3),
        1265:((187.94,-81.83,61.805),(118.09,-1.884,14.757),39.937),
        1277:((142.277,79.762,44.034),(110.279,13.967,14.55),44.824),
        1300:((122.771,-61.544,42.301),(109.442,-.431,21.635),34.31),
        1322:((88.512,.021,2.86),(115.432,.081,11.037),18.97),
        1360:((-45.462,-71.774,60.064),(14.784,-12.181,5.993),40.225),
        1380:((-29.873,-22.769,4.831),(4.12,-12.286,9.459),36.147),
        1449:((-19.734,-43.672,69.343),(13.889,-17.552,59.476),34.683),
        1690:((132.347,-1.667,2.158),(139.397,0,2.515),24.181),
        1796:((38.226,-3.975,2.369),(49.35,-1.54,3.411),24.587),
        1804:((134.81,.206,1.897),(139.42,0,2.103),32.147),
        1816:((-19.734,-43.672,69.343),(13.889,-17.552,59.476),34.683),
        1824:((193.472,-53.029,42.214),(119.758,-.212,26.443),31.448),
        1842:((12.33,-108.879,34.234),(60.21,-13.695,16.54),36.333),
        1848:((-19.734,-43.672,69.343),(13.889,-17.552,59.476),34.683),
        1855:((63.989,-151.089,42.551),(79.036,-12.517,35.013),42.625),
        1860:((40.801,-.741,36.772),(54.943,.131,45.478),20.624),
        1863:((33.481,.11,2.571),(90.437,0,19.062),20.83,.074),
        1864:((132.347,-1.667,2.158),(139.397,0,2.515),24.181),
        1868:((-22.533,-57.187,70.342),(15.382,-8.831,50.232),31.376),
        1876:((-58.621,-43.747,93.631),(15.271,-2.334,83.371),26.552),
        1889:((132.347,-1.667,2.158),(139.397,0,2.515),24.181),
        1906:((167.346,-68.22,42.644),(115.29,-8.93,28.14),29.718),
        1918:((16.28,-22.501,54.233),(14.881,-17.431,55.629),25.36),
        1924:((16.28,-22.501,54.233),(14.881,-17.431,55.629),25.36),
        1939:((95.857,.16,2.678),(116.97,0,5.613),25),
        1943:((-10.25,22.85,6.67),(2.14,24.731,7.32),18.665),
        1945:((40.456,.33,7.6),(61.069,.196,30.592),20),
        1948:((100.383,-.44,3.189),(70.462,.044,14.866),19.25),
        1956:((27.343,.07,1.929),(110.629,0,16.941),19.466,.103),
        1960:((70.614,1.692,2.894),(79.422,.427,2.389),35.336),
        1971:((114.617,-43.699,85.813),(79.217,-.1,84.661),25.224),
        1973:((119.38,-2.284,2.95),(122.474,0,2.489),42.268),
        1998:((48.986,-4.682,17.338),(60.357,5.933,23.998),22.257),
        2004:((119.28,-2.523,2.667),(122.361,0,2.396),26.631),
        2005:((-10.25,22.85,6.67),(2.14,24.731,7.32),18.665),
        2007:((80.5,-13.987,27.166),(79.2,-37.181,34.819),31.417),
        2026:((11.227,-82.182,43.568),(60.643,-20.742,26.863),33.446)}
    over=S.camera
    for y,n in DATES:
        t=frame(y)
        cam=makecam_link(sc,col,'J'+str(y)+'  ·  '+n,*shots[y]) if y in shots else over
        marker=sc.timeline_markers.new(str(y)+' · '+n,frame=t)
        marker.camera=cam
    sc.camera=over
    sc.frame_set(1);S.frame_set(1)
    log('Historic close-ups',len(sc.timeline_markers))
    return sc
# 装配片开场的放样示意。格线每 10 m 一格，数字是成品的外接尺寸。
def layout_drawing(layer):
    def line(pts,w=.224,m='ruleblue',elev=.029):
        for a,b in range2(pts):
            if dist(a,b)<.0001:continue
            x,y=mp(a,b,.5)
            with local(x,y,elev,angle(a,b)):box(0,0,0,dist(a,b)+w*.452,w,.016,m)
    def cross(x,y,r):
        line(((x-r,y),(x+r,y)),.144)
        line(((x,y-r),(x,y+r)),.144)
        col(x,y,.068,r*.718,.021,'ruleblue',20)
        col(x,y,.089,r*.441,.014,'rulegold',20)
    def num(x,y,txt,H,theta=0):
        with local(x,y,0,theta):
            lengths=[.361 if t=='.' else 1.193 if t=='m' else .812 for t in txt]
            h=-sum(lengths)/2*H
            strokes={'0':'06820','1':'37 71 02','2':'685302','3':'6820 35','4':'635 82','5':'863520','6':'860253','7':'681','8':'06820 35','9':'028635','+':'17 35','-':'35'}
            for c,w in zip(txt,lengths):
                if c=='.':col(h+H*.16,0,.114,.094*H,.017,'ruleblue',10)
                elif c=='m':
                    a=[(h+u*H,y*H) for u,y in [(0,0),(0,.641),(.372,.641),(.405,.57),(.405,.017),(.405,.575),(.48,.641),(.775,.641),(.829,.574),(.829,0)]]
                    line(a,H*.103,'ruleblue',.123)
                else:
                    for st in strokes[c].split():
                        pts=[(h+H*.271*(int(t)%3),H*.5*(int(t)//3)) for t in st]
                        line(pts,H*.11,'ruleblue',.123)
                h+=H*w
    if layer==0:
        for x in np.arange(-10,161,10):line([(x,-49),(x,44)],.118,'rulethin',.007)
        for y in np.arange(-40,41,10):line([(-12,y),(162,y)],.118,'rulethin',.007)
    if layer==1:
        for p in [[(-9.,0),(151.,0)],[(X,-42.),(X,44.)]]:
            line(p,.811,'ruleblue',.027);line(p,.302,'rulegold',.047)
        cross(X,0,2.434);cross(0,0,1.342)
        poly_z([(151,0),(146.32,-1.8),(147.289,0),(146.32,1.8)],.101,.02,'ruleblue')
        num(X-11.161,2.243,'+0.00',2.61)
    if layer==2:
        for l in SIG:
            pts=[(5.32,l*25.33),(23.9,l*25.33),(23.9,l*W),(XC[7],l*W),(XC[7],l*YEND),(XC[10],l*YEND),(XC[10],l*W),(116.36,l*W)]
            line(pts,.811,'ruleblue');line(pts,.278,'rulegold',.061)
        line([(5.32,25.33),(5.32,-25.33)],.569)
        line([(5.32,25.33),(5.32,-25.33)],.206,'rulegold',.06)
        for x in XC[:3]:line([(x,-24.46),(x,24.46)],.124)
    if layer==3:
        for l in SIG:
            for v in (M,B):
                line([(XC[0],l*v),(XC[-1],l*v)],.179)
                for x in XC:cross(x,l*v,.943 if v==M else .791)
            for y in YG[2:]:
                for x in XC[7:11]:cross(x,l*y,.788)
        for x in XC[7:11]:line([(x,-YEND),(x,YEND)],.179)
    if layer==4:
        for pts in [APSE,AMB]:
            line(pts,.218)
            for x,y in pts:cross(x,y,.748)
        for j in range(7):
            a=capplan(j)
            line(a[1:5],.796);line(a[1:5],.278,'rulegold',.06)
            line(a[4:6],.225)
        cross(C[0],C[1],1.7)
    if layer==5:
        for x in (0,144.58):
            line([(x,-28),(x,-49)],.218)
            line([(x-1.043,-46.813),(x+1.043,-44.333)],.384)
        for i,j in [(-1.83,59.2),(85.38,146.51)]:line([(i,-45.576),(j,-45.576)],.264)
        num(72.41,-47.239,'144.58m',3.412)
        for y in (-43.125,43.125):
            line([(X+13,y),(157.197,y)],.212)
            line([(154.03,y-1.058),(156.566,y+1.058)],.374)
        for i,j in [(-44.667,-11.788),(10.992,44.466)]:line([(155.33,i),(155.33,j)],.262)
        num(156.69,-.362,'86.25m',3.272,pi/2)
def kino_survey(sc,groups):
    for k,col0 in [('ruleblue','142433'),('rulegold','f3c052'),('rulethin','576167')]:
        m,g,bs,out=base(k,'模型放样 · '+k,col0,.001,.81)
        if k=='rulegold':
            g.inp(bs,'Emission Color',rgba(col0));g.inp(bs,'Emission Strength',.657)
    col0=scene_group(sc,'03/放样辅助线',groups)
    for j,(t,u,desc) in enumerate([(97,222,'10 米网格'),(107,239,'东西轴线'),(121,245,'大堂基线'),(132,260,'柱列'),(144,255,'放射小堂'),(156,231,'外接尺寸')]):
        o=add_art(col0,'放样 · '+desc,layout_drawing,(j,))
        o['说明']='演示成品模型的放样。辅助细线只用于分步装配影片。'
        o.visible_shadow=False
        animate_visibility(o,[(1,False),(t,True),(u,False)],sc.frame_end)
# 两部影片的原生镜头。仅使用关键帧、视图层显隐和摄影机标记，不依赖帧处理器。
def kino_curves(block):
    an=block.animation_data
    if not an or not an.action:return []
    return [fc for layer in an.action.layers for st in layer.strips for bag in st.channelbags for fc in bag.fcurves]
def kino_keys(block,mode):
    for f in kino_curves(block):
        for k in f.keyframe_points:k.interpolation=mode
def kino_sky(sc):
    # Share the exact daytime and blue-hour node formulae. Keep a separate film world.
    sc.world=S.world.copy()
    sc.world.name='影片 · 天光 / 图纸 / 入夜'
    g=object.__new__(Graph);g.t=sc.world.node_tree
    output=next(n for n in g.t.nodes if n.type=='OUTPUT_WORLD')
    lit=output.inputs[0].links[0].from_socket
    nodes=set(g.t.nodes)
    evening=blue_hour(g)
    for n in set(g.t.nodes)-nodes:n.location.y-=1440
    room0=next(n for n in SCENES[6].world.node_tree.nodes if n.type=='BACKGROUND')
    room=g.nd('Background',345,694,{0:tuple(room0.inputs[0].default_value),1:room0.inputs[1].default_value})
    studio=g.nd('MixShader',660,387,{1:lit,2:room.outputs[0]});studio.label='图纸室'
    dusk=g.nd('MixShader',961,192,{1:studio.outputs[0],2:evening.outputs[0]});dusk.label='夜间布光'
    output.location=(1219,174);g.inp(output,0,dusk.outputs[0])
    return (studio.inputs[0],dusk.inputs[0])
def kino_visible(ob,events):
    # Construct constant curves directly. Repeated writes to hide_viewport rebuild every scene cache.
    if len(events)==1:
        if ob.hide_viewport:ob.hide_viewport=False
        if ob.hide_render:ob.hide_render=False
        return
    for prop in ('hide_viewport','hide_render'):
        ob.keyframe_insert(data_path=prop,frame=1,group='影片分切')
    for fc in kino_curves(ob):
        pts=fc.keyframe_points
        pts.add(len(events)-1)
        for key,(f,v) in zip(pts,events):
            key.co=(f,0 if v else 1);key.interpolation='CONSTANT'
        fc.update()
def kino_objects(sc,groups,branch,sources,indices,today):
    src=SCENES[branch]
    sunlight=None
    selected=sources==branch
    prefix='片' if sc.name.startswith('08') else '序'
    # Only once per render-visibility sequence, even for large instanced sets.
    tracks={}
    for o in src.objects:
        if o.type not in ('MESH','LIGHT'):continue
        skip_today=branch==1 and not copyable(o)
        f=next((c for c in kino_curves(o) if c.data_path=='hide_render'),None)
        keys=tuple((int(k.co.x),k.co.y<.5) for k in f.keyframe_points) if f else ((1,not o.hide_render),)
        ident=keys,skip_today
        if ident not in tracks:
            k=np.asarray([s[0] for s in keys])
            v=np.asarray([s[1] for s in keys],dtype=bool)
            show=selected & v[np.maximum(np.searchsorted(k,indices,'right')-1,0)]
            if skip_today:show&=~today
            ks=np.flatnonzero(np.r_[True,show[1:]!=show[:-1]])
            ev=[(int(j)+1,bool(show[j])) for j in ks]
            tracks[ident]=ev if show.any() else []
        events=tracks[ident]
        if not events:continue
        c=o.copy();c.animation_data_clear();c.name=prefix+'  '+o.name
        c['原场景']=src.name[:2];c['原物件']=o.name
        if branch==6:k='02/图纸室'
        elif branch==5:k='17/夜间投光' if c.type=='LIGHT' else '00/蓝调时刻'
        else:k=o.get('图层') or '17/日间灯光'
        scene_group(sc,k,groups).objects.link(c)
        kino_visible(c,events)
        if branch in (1,2) and c.type=='LIGHT' and c.data.type=='SUN':
            sunlight=c;c.data=o.data.copy()
    return sunlight
def kino_camera(sc,g,shot,sources,indices,today):
    n=shot['n'];k=shot['sc'];t0=shot['start'];stop=shot['end']
    label=('%02d  '%n)+shot['title']
    if k not in ('02',):label=('%02d  '%n)+shot['sup']+'  '+shot['title']
    c=makecam_link(sc,g,('H·' if k!='02' else 'M·')+label,shot['a'][:3],shot['a'][3:6],shot['a'][6])
    c.data.clip_start=.019;c.data.clip_end=3000.;c.data.display_size=.571
    c.rotation_mode='QUATERNION'
    c['镜号']=n;c['片段首帧']=t0+1;c['片段尾帧']=stop
    c['字幕']=shot['sub'];c['段落']=shot['sup']
    c['渲染参考采样']=int(shot['ss'])
    dest=sc.timeline_markers.new(label,frame=t0+1);dest.camera=c
    last=None
    for j in range(t0,stop):
        frame0=j+1
        v,s=kino_pose(shot,(j-t0)/(stop-t0-1))
        sources[j]=int(k) if k!='00' else 1
        indices[j]=s if k!='00' else FINAL
        today[j]=(k=='00')
        c.location=v[:3]
        quat=(Vector(v[3:6])-c.location).to_track_quat('-Z','Y')
        if last is not None and quat.dot(last)<0:quat.negate()
        last=quat.copy()
        c.rotation_quaternion=quat
        c.data.lens=v[6];c.data.shift_y=v[7];c.data.shift_x=v[8]
        for a in ('location','rotation_quaternion'):c.keyframe_insert(data_path=a,frame=frame0,group='运动轨迹')
        for a in ('lens','shift_x','shift_y'):c.data.keyframe_insert(data_path=a,frame=frame0,group='画幅')
    kino_keys(c,'LINEAR');kino_keys(c.data,'LINEAR')
    if n==1:sc.camera=c
def kino_light(sc,sun,switches,shots):
    assert sun
    for q in shots:
        f=q['start']+1
        sun.rotation_euler=Vector(q['sun']).to_track_quat('-Z','Y').to_euler()
        sun.keyframe_insert(data_path='rotation_euler',frame=f,group='光向')
        d=sun.data
        d.energy=q['power'];d.angle=q['angle'];d.color=q['col']
        for prop in ('energy','angle','color'):d.keyframe_insert(data_path=prop,frame=f,group='日照')
        sc.view_settings.exposure=q['ev']
        sc.view_settings.keyframe_insert(data_path='exposure',frame=f,group='曝光')
        sc.cycles.samples=q['ss']
        sc.cycles.keyframe_insert(data_path='samples',frame=f,group='采样')
        for st,code in zip(switches,('06','05')):
            st.default_value=float(q['sc']==code)
            st.keyframe_insert(data_path='default_value',frame=f,group='环境')
    for block in (sc,sun,sun.data):kino_keys(block,'CONSTANT')
    if switches:kino_keys(sc.world.node_tree,'CONSTANT')
def kino_film(montage=False):
    title='09   镜头 · 分步装配  /  Montage' if montage else '08   镜头 · 营建史  /  Baufilm'
    shots=KINO_A if montage else KINO_H
    sc=renderer(bpy.data.scenes.new(title),2560,1440)
    n=sc.frame_end=shots[-1]['end']
    sc.cycles.use_animated_seed=False;sc.cycles.seed=24
    sc.cycles.adaptive_threshold=.029;sc.cycles.adaptive_min_samples=9
    sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.glossy_bounces=2
    groups={}
    g=scene_group(sc,'17/镜头与分切',groups)
    ids=np.empty(n,np.int32);indices=np.empty(n,np.int32);today=np.zeros(n,bool)
    for v in shots:kino_camera(sc,g,v,ids,indices,today)
    log('Camera paths',title,len(shots),n)
    sun=kino_objects(sc,groups,2 if montage else 1,ids,indices,today)
    if not montage:
        kino_objects(sc,groups,6,ids,indices,today)
        kino_objects(sc,groups,5,ids,indices,today)
    else:
        kino_survey(sc,groups)
    kino_light(sc,sun,() if montage else kino_sky(sc),shots)
    sc.frame_set(1)
    log(title,len(sc.objects))
    return sc
def kino_text():
    return '两段影片  /  24 帧每秒。以下为 Blender 首帧至末帧，文字与配乐见 MP4。\n'+''.join(
        '\n'+n+'\n\n'+'\n\n'.join(('%02d    %4d — %4d    %s    %s\n      %s'%(u['n'],u['start']+1,u['end'],u['sup'],u['title'],u['sub'])) for u in shots)
        +'\n' for n,shots in [('08    营建史   ·   04:15',KINO_H),('09    分步装配   ·   01:52',KINO_A)])
# An analytical model, independent of the naturalistic materials in scenes 00–09.
# Earlier and most recent dates refer to the same materialised geometry/instance.
AGE_LEGEND=[
    (1322,'1248–1322','东端初建','237e7a'),
    (1822,'1323–1822','中世纪续建与巴洛克时期','bb573c'),
    (1867,'1823–1867','修复、长堂与横厅','4e739f'),
    (1918,'1868–1918','双塔续建与初期修缮','cf943c'),
    (1956,'1919–1956','战前与重开','76618d'),
    (9999,'1957 至今','近现代改造','8b9d42')]
def phase_number(y):
    return next(i for i,entry in enumerate(AGE_LEGEND) if y<=entry[0])
def phase_label(n):return '  '.join(AGE_LEGEND[n][1:3])
def plan_studio(sc,groups,energy=2.27):
    sc.world=bpy.data.worlds.new('象牙纸  ·  '+sc.name[:2])
    g=Graph(sc.world.node_tree)
    lp=g.nd('LightPath',-328,-146).outputs[0]
    c0=g.mix((.778,.846,.939,1),(.912,.888,.84,1),-81,105,lp)
    b=g.nd('Background',206,149,{0:c0,1:1.047})
    g.nd('OutputWorld',462,155,{0:b.outputs[0]})
    sun=bpy.data.lights.new('分图 · 斜照','SUN')
    sun.energy=energy;sun.angle=.108;sun.color=(1.,.872,.711)
    o=bpy.data.objects.new('分图 · 斜照',sun);scene_group(sc,'17',groups).objects.link(o)
    o.rotation_euler=Vector((.371,.891,-.814)).to_track_quat('-Z','Y').to_euler()
    sc.cycles.samples=48;sc.cycles.adaptive_threshold=.029
    sc.view_settings.exposure=.198
    return scene_group(sc,'17/分析机位',groups)
def phase_mat(i,j):
    key='stage_'+str(i)+'_'+str(j)
    if key in MAT:return MAT[key]
    label='分期 · '+str(i+1)+' → '+str(j+1)+' · '+AGE_LEGEND[i][1]
    m,g,bs,out=base(key,label,AGE_LEGEND[i][3],.0,.873)
    g.inp(bs,'Specular IOR Level',.183)
    if i!=j:
        for f,k in ((1,i),(96,i),(97,j)):
            color=rgba(AGE_LEGEND[k][3])
            m.diffuse_color=color
            m.keyframe_insert(data_path='diffuse_color',frame=f,group='模型日期')
            g.inp(bs,0,color)
            bs.inputs[0].keyframe_insert(data_path='default_value',frame=f,group='模型日期')
        kino_keys(m,'CONSTANT');kino_keys(m.node_tree,'CONSTANT')
    return m
def analytical_model():
    for o in SCENES[0].objects:
        if o.type=='MESH' and not o['图层'].startswith('00'):
            yield o
def phase_scene():
    sc=renderer(bpy.data.scenes.new('10   分期着色  ·  Bauphasen'),2832,2088)
    sc.frame_end=192;groups={}
    col0=plan_studio(sc,groups,2.18)
    # The material codes cover the glass as well as masonry. Relight the sealed interior.
    for x in (21.,38.,56.,74.,91.,109.,122.):
        for j in (0,1):
            d=bpy.data.lights.new('分期 · 内景光','AREA')
            d.shape='DISK';d.size=9.8
            d.energy=4104 if j else 2054
            light=bpy.data.objects.new('分期 · 内景光',d);col0.objects.link(light)
            light.location=(x,-2.073 if j else 1.04,21.82)
            light.rotation_euler=Vector((.22,.21,1. if j else -1.)).to_track_quat('-Z','Y').to_euler()
    phasecounts=[Counter(),Counter()]
    for o in analytical_model():
        years=[int(x.split('–')[0]) for x in o['年代'].split(' / ')]
        i=phase_number(years[0]);j=phase_number(years[-1])
        ob=o.copy();ob.name='期  '+o.name[3:];ob['原物件']=o.name
        ob['首次进入模型']=years[0];ob['最近一次进入']=years[-1]
        ob['分期 001']=phase_label(i);ob['分期 097']=phase_label(j)
        phasecounts[0][i]+=1;phasecounts[1][j]+=1
        dst=scene_group(sc,o['图层'],groups);dst.objects.link(ob)
        m=phase_mat(i,j)
        for slot in ob.material_slots:slot.link='OBJECT';slot.material=m
    cam=makecam_link(sc,col0,'P1  ·  西南 · 构件分期',(-91.711,-309.984,158.024),(58.58,2.81,69.43),253,0,True)
    makecam_link(sc,col0,'P2  ·  南立面 · 构件分期',(72.29,-320,76.336),(72.29,0,76.336),230.,0,True)
    makecam_link(sc,col0,'P3  ·  俯瞰高窗与扶壁',(186.21,-260.94,329.6),(57.218,4.118,65.47),269.874,0,True)
    makecam_link(sc,col0,'P4  ·  高拱复建',(36.621,.517,10.561),(70.344,-.146,45.033),17.986)
    sc.timeline_markers.new('首次进入现有模型的分期',frame=1)
    sc.timeline_markers.new('最后一次进入现有模型的分期',frame=97)
    sc['分期说明']='按当代模型的物件可见区间着色，分期可含迁移或重新装入。不表示原石开采或加工的年份。'
    for i,d in enumerate(AGE_LEGEND):
        sc['%02d · '%(i+1)+d[1]]=d[2]+'  #'+d[3]+'    '+str(phasecounts[0][i])+'  /  '+str(phasecounts[1][i])
    sc.camera=cam;sc.frame_set(1)
    log('Coded phases',phasecounts)
    return sc
# Axonometric study. Each rigid offset is a separate named parent, with shared source mesh data.
def exploded_offset(o):
    st=o['装配序号'];g=int(o['图层'][:2])
    nm=o.name;x,y,z=o.location
    if abs(y)<.001:y=(o.matrix_basis@Vector(o.bound_box[0])).y
    side=1 if y>=0 else -1
    l='北' if side>0 else '南'
    if st in (9,19,20,21,22,23):
        u=(9,19,20,21,22,23).index(st)
        zone=['塔脚与三门','第二层与西段','第三层与钟室','八角层与梯','塔盔','十字花'][u]
        h=[0,20.,42.,66.,89.,105.][u]
        return ('西端 · '+zone,(-76.,0.,h),0,u)
    if st in (8,12):
        return (l+'横厅 · '+('门廊' if st==8 else '巨窗山墙'),(0.,side*70.,0. if st==8 else 19.),1,int(st==12))
    if st==5:return ('七座小堂 · 折面',(34.,0.,0.),1,0)
    if st==6:
        if x>116.4:return ('放射墩 · 东端',(34.,0.,0.),1,0)
        if '横厅' in nm:return (l+'横厅 · 外侧墙',(0.,side*70.,0.),1,0)
        return (l+'侧廊 · 窗墙',(0.,side*19.,0.),1,0)
    if st==7:return ('大拱与三拱廊',(0.,0.,14.5),2,0)
    if st==10:
        if g==5:return ('七座小堂 · 六分拱',(34.,0.,12.5),2,0)
        return ('低区 · 四分拱与回廊',(0.,0.,12.5),2,0)
    if st==11:return ('竖肋与高窗',(0.,0.,32.),2,1)
    if st==13:
        if '祭衣间' in nm or '附楼' in nm:return ('北面 · 附楼',(13.,22.,0.),1,0)
        if '礼拜堂' in nm:return ('小堂 · 折面屋顶',(34.,0.,25.),2,1)
        return ('侧廊 · 铅瓦',(0.,0.,32.),2,1)
    if st==14:return ('高区铁屋架',(0.,0.,91.),3,1)
    if st==15:
        if '放射' in nm or x>116.4:return ('飞扶壁 · 东侧',(69.,0.,32.),2,1)
        if '横厅' in nm:return ('飞扶壁 · '+l+'横厅',(0.,side*84.,32.),2,1)
        return ('飞扶壁 · '+l+'面',(0.,side*52.,32.),2,1)
    if st==16:return ('高区 · 拱顶与拱肋',(0.,0.,62.),3,0)
    if st==17:return ('铅皮与天沟',(0.,0.,126.),3,2)
    if st==18:return ('交叉塔与天使',(0.,0.,151.),3,3)
    if st==26:return ('琴体与悬灯',(0.,0.,12.5),2,0)
    if st==2:return ('基台与铺地',(0.,0.,-13.),4,0)
    return ('柱网与堂内陈设',(0.,0.,0.),4,0)
def axon_fit(sc,cam,animated=True):
    """Calculate orthographic padding in projected space at rest and at full extension."""
    ratio=sc.render.resolution_x/sc.render.resolution_y
    mat=cam.rotation_euler.to_matrix()
    basis=np.asarray(mat,dtype=np.float64).T[:2]
    right,up=Vector(basis[0]),Vector(basis[1])
    clouds=[];travel=[]
    for ob in sc.objects:
        if ob.type!='MESH':continue
        mx=ob.matrix_basis
        corners=[mx@Vector(pt) for pt in ob.bound_box]
        vec=(ob.parent.get('分离量 · 米') if ob.parent else None) or (0.,0.,0.)
        clouds.extend(corners);travel.extend([vec]*8)
    init=np.asarray(cam.location)
    p=(np.asarray(clouds)-init)@basis.T
    q=p+np.asarray(travel)@basis.T
    def camera_config(v):
        mn=v.min(0);mx=v.max(0);x,y=(mn+mx)*.5
        w,h=mx-mn
        return Vector(init)+right*x+up*y,max(w,h*ratio)*1.114
    resting=camera_config(p)
    opened=camera_config(np.concatenate([p,q]))
    if not animated:
        cam.location,cam.data.ortho_scale=opened
        return
    for f,(loc,scale) in [(1,resting),(72,opened),(410,opened),(481,resting)]:
        cam.location=loc;cam.data.ortho_scale=scale
        cam.keyframe_insert(data_path='location',frame=f,group='构图')
        cam.data.keyframe_insert(data_path='ortho_scale',frame=f,group='构图')
def exploded_scene():
    sc=renderer(bpy.data.scenes.new('11   构造分解  ·  Explosionszeichnung'),2688,2352)
    sc.frame_end=481;g={};parents={}
    cams=plan_studio(sc,g,3.223)
    col0=scene_group(sc,'17/分解控制',g)
    for o in analytical_model():
        code,delta,a,b=exploded_offset(o)
        if code not in parents:
            parent=bpy.data.objects.new('构造 · '+code,None)
            parent.empty_display_type='PLAIN_AXES';parent.empty_display_size=.41
            parents[code]=parent;col0.objects.link(parent)
            parent['分离量 · 米']=list(delta)
            start=[14,57,93,139,1][a]
            stop=[93,139,183,239,43][a]
            # Fully open hold, then reassembly. No time remapping or dependency on scripts.
            for t,d in [(1,0),(start,0),(stop,1),(301,1),(301+round((239-stop)*.746),1),(301+round((239-start)*.746),0),(481,0)]:
                parent.location=Vector(delta)*d
                parent.keyframe_insert(data_path='location',frame=t,group='空间分解')
        obj=o.copy();obj.name='解  '+o.name[3:]
        obj['原物件']=o.name;obj['分解部件']=code
        scene_group(sc,o['图层'],g).objects.link(obj)
        obj.parent=parents[code];obj.matrix_parent_inverse=Matrix.Identity(4)
    sc.camera=makecam_link(sc,cams,'X1  ·  构造总览',(211.,-429.,237.),(63.,0,89.),302,0,True)
    makecam_link(sc,cams,'X2  ·  构造总览西南',(-134.498,-354.,228.),(57.,0.,91.),307,0,True)
    makecam_link(sc,cams,'X3  ·  轴向分解',(62.,-467.,120.),(62.,0.,99.),279,0,True)
    makecam_link(sc,cams,'X4  ·  俯视分解',(114.,-271.,446.),(60.,0.,60.),306,0,True)
    makecam_link(sc,cams,'X5  ·  屋架与高拱',(158.,-249.,209.),(86.,0.,135.),187,0,True)
    for c in [o for o in sc.objects if o.type=='CAMERA' and not o.name.startswith('X5 ')]:
        axon_fit(sc,c)
        if c.name.startswith('X2 '):sc.camera=c
    for t,n in [(1,'完整'),(43,'基础'),(93,'西段'),(139,'外墙与横厅'),(183,'低拱、扶壁与高窗'),(239,'完整分解'),(301,'开始复位'),(481,'回到原坐标')]:
        sc.timeline_markers.new(n,frame=t)
    sc['分解说明']='从第 1 帧开始分组拉开，第 239–301 帧为完整分解，第 481 帧复位。位移仅供图解，不代表建造动作。'
    sc.frame_set(239)
    log('Exploded',len(sc.objects),len(parents))
    return sc
# Axial slices in world coordinates. No boolean stack or animation code is required to read them.
SLICE_SETS=[
    ('T1','长堂横断面',0,44.637,50.68,(-128.,0,30.185),(71.,0,30.185),75.92),
    ('T2','交叉部与横厅',0,78.486,88.892,(-128.,0,54.077),(81.,0,54.077),127.73),
    ('T3','双塔向东剖切',0,14.692,23.58,(-128.,0,78.137),(87.,0,78.137),181.86),
    ('T4','南塔内的钟与梯',1,-20.66,-8.32,(15.08,-114,70.577),(15.08,0,70.577),65.29),
    ('T5','石螺梯段',1,-26.613,-24.431,(9.09,-124.,48.517),(9.09,0,48.517),11.89)]
def cut_slab(ob,role,axis,start,stop):
    import bmesh
    key,seq=('东向','X') if axis==0 else ('北向','Y')
    m=ob.matrix_basis
    axisn=Vector((1,0,0) if axis==0 else (0,1,0))
    pp=[(m@Vector(p))[axis] for p in ob.bound_box]
    if max(pp)<start-1e-5 or min(pp)>stop+1e-5:return None
    planes=[]
    for s,val,needs in [(1,start,min(pp)<start+.00005),(-1,stop,max(pp)>stop-.00005)]:
        if needs:
            p=m.inverted_safe()@(axisn*val)
            n=(m.to_3x3().transposed()@(axisn*s)).normalized()
            planes.append((p,n))
    if not planes:return ob.data
    token=('横',role,ob.data.name,tuple(tuple(round(x,6) for x in n)+(round(p.dot(n),5),) for p,n in planes))
    if token in CUTS:return CUTS[token]
    b=bmesh.new()
    b.from_mesh(ob.data)
    nmat=len(ob.data.materials)
    try:
        for p,n in planes:
            comp=list(b.verts)+list(b.edges)+list(b.faces)
            cut=bmesh.ops.bisect_plane(b,geom=comp,dist=.00001,plane_co=p,plane_no=n,clear_inner=True)
            if not b.faces:return None
            edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges:
                try:
                    for face in bmesh.ops.holes_fill(b,edges=edges,sides=0).get('faces',[]):
                        if face.is_valid:face.material_index=nmat;face.smooth=False
                except RuntimeError:pass
            orphan=[v for v in b.verts if not v.link_faces]
            if orphan:bmesh.ops.delete(b,geom=orphan,context='VERTS')
        if not b.faces:return None
        me=bpy.data.meshes.new(role+' · '+ob.data.name)
        for mat in ob.data.materials:me.materials.append(mat)
        me.materials.append(MAT['section'])
        b.to_mesh(me);me.update()
        CUTS[token]=me
        return me
    finally:b.free()
def transverse_study():
    sc=renderer(bpy.data.scenes.new('12   横向剖切与登塔  ·  Querschnitte'),2400,2280)
    sc.frame_end=480;groups={}
    col0=plan_studio(sc,groups,3.541)
    sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.rotation_euler=Vector((.842,.589,-.51)).to_track_quat('-Z','Y').to_euler()
    sc.view_settings.exposure=.314
    objs=[o for o in analytical_model()]
    for j,(tag,title,axis,a,b,loc,target,width) in enumerate(SLICE_SETS):
        f=96*j+1;count=0
        info='%s  ·  %s   %s = %g … %g m'%(tag,title,'XY'[axis],a,b)
        g=bpy.data.collections.new('12.'+info);sc.collection.children.link(g);g.color_tag='COLOR_0'+str(2+j)
        for ob in objs:
            if j==3 and (int(ob['图层'][:2]) not in (12,13,14,15) or '北塔' in ob.name):continue
            if j==4 and not('螺梯' in ob.name and '南塔' in ob.name):continue
            md=cut_slab(ob,tag,axis,a,b)
            if md is None:continue
            obj=ob.copy();obj.data=md;obj.name=tag+'  '+ob.name[3:]
            obj['原物件']=ob.name;obj['剖切范围']=info;obj['剖切机位']=tag
            g.objects.link(obj)
            states=[(1,False),(f,True)] if j>0 else [(1,True)]
            if j<4:states.append((f+96,False))
            animate_visibility(obj,states,sc.frame_end)
            count+=1
        cam=makecam_link(sc,col0,tag+'  ·  '+title,loc,target,width,0,True)
        sc.timeline_markers.new(tag+'  '+title,frame=f).camera=cam
        if not j:sc.camera=cam
        sc['剖切 '+tag]=info+'    第 %d 帧    %d 件'%(f,count)
        log('Slice',info,count)
    sc['说明']='T1 至 T3 向东望。T4 看南塔钟室与上部金属梯，T5 取石螺梯一段。后两组仅保留指定构件，方位向北。'
    sc.frame_set(1)
    return sc
# Three studies of the ridge turret, three sets of trusses, and twelve from the central tower.
# Each table entry supplies a complete selection, projected by one physical camera.
RIDGE_VIEWS=[
    ('15 世纪 · 木脊塔',1449,'rider',(49.5,-27.83,74.16),(90.37,0,61.822),33.52),
    ('1744 · 巴洛克脊塔',1744,'rider',(49.5,-27.83,74.16),(90.37,0,61.822),33.52),
    ('1812 · 截短脊塔',1812,'rider',(49.5,-27.83,74.16),(90.37,0,61.822),33.52),
    ('1322 · 唱诗班橡木架',1322,'choirtimber',(64.3,-73.11,91.21),(106.492,0,50.775),47.46),
    ('1820 年代 · 更换冷杉',1824,'choirtimber',(64.3,-73.11,91.21),(106.492,0,50.775),47.46),
    ('1883 · 由木改铁',1883,'choirtimber',(64.3,-73.11,91.21),(106.492,0,50.775),47.46),
    ('1860 · 斜柱、铁鞋与拉环',1860,'foot',(76.21,-20.61,84.2),(79.20,0,47.164),18.74),
    ('1860 · 塔身铁架',1860,'iron',(46.67,-80.34,86.13),(79.20,0,76.78),73.21),
    ('1862 · 新哥特式外衣',1862,'upper',(52.21,-65.28,89.31),(79.20,0,86.07),52.79),
    ('1961 · 卸去塔冠外饰',1961,'upper',(52.21,-65.28,89.31),(79.20,0,86.07),52.79),
    ('1966 · 星与新覆层',1966,'upper',(52.21,-65.28,89.31),(79.20,0,86.07),52.79),
    ('1967 起 · 八位天使',1973,'upper',(52.21,-65.28,89.31),(79.20,0,86.07),52.79),
    ('交叉塔 · 木钟架与螺梯',2023,'stair',(68.912,-19.486,65.057),(79.2,0,60.35),16.60),
    ('2023 · 四口唱诗钟',2023,'chimes',(81.50,-11.561,60.724),(79.20,0,62.816),8.687),
    ('铁鞋与螺杆',1860,'foot',(94.81,-15.81,50.323),(85.689,-2.685,46.015),2.91),
    ('悬在拱顶上的拉环',1860,'foot',(79.2,0,52.482),(79.2,0,45.842),3.75),
    ('铅皮包覆的木雕天使',1973,'angel',(87.969,-13.67,77.179),(81.122,-4.624,76.51),5.519),
    ('十九角的伯利恒之星',1966,'star',(80.433,-4.487,109.544),(79.2,0,108.275),2.103)]
def tower_study():
    s=renderer(bpy.data.scenes.new('13   屋架与交叉塔  ·  Dachwerk'),2320,2136)
    s.frame_end=72*len(RIDGE_VIEWS)
    g={};c=plan_studio(s,g,3.65)
    s.view_settings.exposure=.191
    sun=next(o for o in s.objects if o.type=='LIGHT')
    sun.rotation_euler=Vector((.639,.704,-.702)).to_track_quat('-Z','Y').to_euler()
    s['阅读提示']='第 1、73、145 帧比较旧脊塔，第 217、289、361 帧比较东端三代屋架，第 433 帧起拆看交叉塔。'
    def keep(ob,typ):
        gr=ob['图层'];name=ob.name
        if typ=='rider':return (gr=='02/唱诗班脊塔' or ('临时高墙' in name and ob.data.name.startswith('close_choir') and max(p[2]for p in ob.bound_box)>41) or (gr=='10/高区铅瓦' and ob.location[0]>89))
        if typ=='choirtimber':return gr=='10/高区屋架' and ('高唱诗班' in name or '后殿折扇' in name)
        if not gr.startswith('11/'):return False
        if typ=='foot':return '八只铁鞋' in name
        if typ=='iron':return gr=='11/交叉塔铁架' or '伯利恒之星' in name
        if typ=='upper':return True
        if typ=='star':return '伯利恒之星' in name
        if typ=='angel':return '铅覆天使 07' in name
        if typ=='stair':return gr=='11/交叉塔钟组' or '鼓座内的螺旋梯' in name
        if typ=='chimes':return gr=='11/交叉塔钟组'
        return False
    for o,life,_,_ in PARTS:
        keys=[state_visible(life,y) and keep(o,typ) for n,y,typ,*_ in RIDGE_VIEWS]
        if not any(keys):continue
        ob=o.copy();ob.name='研  '+o.name;ob.animation_data_clear()
        ob['原物件']=o.name;ob['图版']=' '.join('R%02d'%(i+1) for i,v in enumerate(keys) if v)
        scene_group(s,o['图层'],g).objects.link(ob)
        kino_visible(ob,[(72*i+1,v)for i,v in enumerate(keys) if not i or keys[i-1]!=v])
    for i,(title,y,typ,loc,target,scale) in enumerate(RIDGE_VIEWS):
        tag='R%02d'%(i+1)
        cam=makecam_link(s,c,tag+'  ·  '+title,loc,target,scale,0,True)
        s.timeline_markers.new(tag+'  '+title,frame=1+72*i).camera=cam
        if i==0:s.camera=cam
    s.frame_set(1)
    log('Tower study',len(s.objects),len(s.timeline_markers))
    return s
# A portable reading library. Source URLs are only text. The generator works without a network.
def reading_library():
    textblock('06  六章营建史.txt', (
        '营建史    /    01 与 07 场景的共同时间轴\n'
        '\n'
        '先按年份找帧，或在 07 跟随机位近看。早期年代、跨年事件与长期修缮只选一个观察节点。\n'
        '题下日期说明实际年代范围。节点仅是进入模型的索引。两标记间的过渡压缩了建造过程。\n'
        '\n'
        '\n'
        '第 01 章    旧堂与圣物     313 — 1230\n'
        '建在今天双塔下方的旧堂，有过两端都能举行礼仪的格局。\n'
        '\n'
        '01    313 年    主教的名字早于教堂的遗迹\n'
        '节点 313    第 1 帧    机位 H0\n'
        '\n'
        '公元 313 年，马特尔努斯（Maternus）成为文献中第一位可以指名的科隆主教。当时的科隆还是罗马城市，今天的教堂地块在城内东北角，靠近北门和城墙，周围主要是住宅。\n'
        '在城市中找到一位主教的名字，只能说明这里已有教会组织。至于他在哪里主持礼仪，考古材料还不足以把地点钉死在今天的主教座堂下面。\n'
        '\n'
        '观察    沿着有柱廊的街道看两侧低矮的残墙。地暖的小砖墩和远处的城墙交代了住宅区的尺度。\n'
        '复原范围    街道和住宅以遗址陈列方式推演。313 年是文献节点，现址是否已有教堂仍无定论。\n'
        '资料    H  ·  A    见 09 号文本。\n'
        '\n'
        '\n'
        '02    6 世纪初    看洗礼池里的两道台阶\n'
        '节点 550    第 97 帧    机位 H0  /  J550\n'
        '\n'
        '教堂东端外侧，地下保存着一座八角形洗礼池。最有说服力的细节藏在池里。两侧内壁各有台阶，受洗者可以从一侧走进水中，再从另一侧走出。\n'
        '这座十字形洗礼堂属于一组宗教建筑。考古人员还在今日唱诗班下方发现了墨洛温时期的墓葬、读经台和砌筑的神职人员座席。1866 年发现水池后，工坊在池上加建了保护建筑。\n'
        '\n'
        '观察    特写中，池壁在立柱之间向内弯曲。俯看两组相对的踏步，再向外找十字形墙基。\n'
        '复原范围    550 是第六世纪的定位帧。柱高和水面用于解释礼仪，池下更早的罗马遗构用途未定。\n'
        '资料    B  ·  A  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '03    约 800—873 年    两座后殿面对面\n'
        '节点 873    第 193 帧    机位 H0\n'
        '\n'
        '约在 800 年，一座总长约 95 米的加洛林时期巴西利卡在这里兴建。873 年举行祝圣礼。后世把这座建筑称作“旧堂”，以区别于后来占据同一地点的哥特式主教座堂。\n'
        '西端唱诗班奉圣彼得为主保，东端奉献给圣母。两端各有半圆形后殿，西面另有一座开敞的柱廊庭院。若沿中殿走到尽头再转身，另一端仍是礼仪空间。\n'
        '\n'
        '观察    从西庭往东数屋顶。中间一列高出两侧低廊，圆拱窗排在上层，西端双塔的尺度也很克制。\n'
        '复原范围    平面类型和双向礼仪有据。红瓦、塔顶的轮廓、立面开窗和室内陈设按类型推演。\n'
        '资料    H  ·  O  ·  A    见 09 号文本。\n'
        '\n'
        '\n'
        '04    约 970 年    一件木雕穿过两座教堂\n'
        '节点 970    第 289 帧    机位 H0  /  J970\n'
        '\n'
        '大主教盖罗（Gero）捐建的巨型十字架，原在旧堂中央、他的墓旁。雕像垂下头，双臂悬在横木上。身体下沉的重量使人能够从远处辨认受难的姿势。\n'
        '1248 年的火灾中，人们把它抢救出来。约 1270 年，它移至新堂圣斯德望小堂的祭坛上方，约 1350 年又移到十字架小堂东墙。今天看到的金色放射光轮还要再等三个多世纪。\n'
        '\n'
        '观察    先看旧堂内朴素的十字架，再切到今日机位 B4。木雕四周后来加入了光轮和深色背景。\n'
        '复原范围    用不同对象表达几次迁移。木雕按姿态简化，旧堂的摆位与台座为示意。\n'
        '资料    G  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '05    10—11 世纪    在旧堂两侧各加一廊\n'
        '节点 1050    第 385 帧    机位 H0\n'
        '\n'
        '旧堂扩建时，在已有的两条侧廊外又各加了一条。中殿夹在四条较低的侧廊之间。今天的哥特式长堂也有五廊，但两者的柱距、采光和拱顶做法不同。\n'
        '十一世纪中叶，东面又有一处庭院通往阶梯圣母教堂（St. Maria ad Gradus）。沿着这条路，原来朝向城市边缘的东端也成为一处通道。相邻的教堂在 1817 年被拆除。\n'
        '\n'
        '观察    与 873 年对照，观察南面加宽的屋面、下移的檐口和东端新出现的柱廊。\n'
        '复原范围    1050 代表一段扩建期。只画出东庭及联系方向，未将相邻教堂和整片城区纳入模型。\n'
        '资料    H  ·  O    见 09 号文本。\n'
        '\n'
        '\n'
        '06    1164 年 7 月 23 日    圣物从米兰转到科隆\n'
        '节点 1164    第 481 帧    机位 H0  /  J1164\n'
        '\n'
        '皇帝腓特烈一世攻下米兰后，科隆大主教赖纳尔德·冯·达塞尔获得一批相传属于东方三王的圣物。1164 年 7 月 23 日，圣物抵达科隆。此时迎接它们的仍是旧堂。\n'
        '朝圣者不断到来，在亚琛加冕的君王也常绕道科隆礼拜。陈放圣物、组织行进、让人们在不打断日常礼仪的情况下走近祭坛，成为理解新堂东端布局的线索。\n'
        '\n'
        '观察    看木箱和后面的十字架。一件已经在旧堂近两百年，另一件刚刚到来。金制圣龛还没有出现。\n'
        '复原范围    抵达日期见地方史料。圣物身份按宗教传统表述，运输箱和陈放位置是叙事示意。\n'
        '资料    T5  ·  H  ·  T2    见 09 号文本。\n'
        '\n'
        '\n'
        '07    12 世纪末至 13 世纪初    金匠建造的小教堂\n'
        '节点 1230    第 577 帧    机位 H0  /  J1230\n'
        '\n'
        '尼古拉·冯·凡尔登的工坊及其后继者把金银锤成浅浮雕，在小柱、拱券和线脚上嵌入宝石、古代刻石和珐琅。两座并排的下层龛体上又立起一座，轮廓像带着两条侧廊的小教堂。\n'
        '座堂的藏品目录将主要制作期定在约 1190 至 1220 年，营建通史给出的跨度更宽。这里取 1230 年为已经能看到成品的观察点，方便与稍后的迁移对照。\n'
        '\n'
        '观察    从山墙端绕至长边，逐一数下层拱券。这个数目会在圣物迁出科隆后改变，直到二十世纪修复。\n'
        '复原范围    龛体分层和开间有据。圣像、宝石、屋脊和珐琅花样均作独立造型，未复制原作纹样。\n'
        '资料    T  ·  T5  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '\n'
        '第 02 章    从东端奠基     1248 — 1525\n'
        '东端已经响起圣歌时，西边的钟楼还在打地基。\n'
        '\n'
        '08    1248 年 8 月 15 日    一场失控的火，一条新的轴线\n'
        '节点 1248    第 673 帧    机位 H0\n'
        '\n'
        '拆除旧堂东部时，工匠试图用火让旧结构倒下，火势却蔓延到西段。三王圣龛和盖罗十字架及时获救。西半部经过抢修，继续容纳每日弥撒和定时祈祷。\n'
        '同年 8 月 15 日，大主教康拉德·冯·霍赫施塔登为新堂奠基。首任总匠格哈德主持工程，借鉴亚眠主教座堂与巴黎圣礼拜堂等法国盛期哥特式建筑，从东端唱诗班开工。\n'
        '\n'
        '观察    在西段的临时封墙外，找到两排平行基础。直线行至东端折向内侧，形成未来的环廊。南面另有石匠棚。\n'
        '复原范围    日期指奠基礼。模型呈现火灾之后的工地，地基轮廓、拆除中间状态和石棚位置经简化。\n'
        '资料    C  ·  H  ·  P    见 09 号文本。\n'
        '\n'
        '\n'
        '09    约 1265 年    回廊先让人走起来\n'
        '节点 1265    第 769 帧    机位 H0  /  J1265\n'
        '\n'
        '把唱诗班想成一座尚未封顶的建筑，就能明白外围回廊的价值。最先完成的部分很可能是环形通道及七座放射状礼拜堂。内侧依然搭着脚手架时，外侧已经可以安设祭坛、举行弥撒。\n'
        '同一时期的座堂也承担公共事务。1266 年，一份涉及犹太社群墓地安葬权和商货关税等事项的特许状以铭文形式在堂内公布。石墙既承托屋顶，也能承载公开的法律文本。\n'
        '\n'
        '观察    在东端绕行一圈。七座小堂各朝一个方向开窗，背后共用一条连续通道。第 04 场景能看清它们与柱网的关系。\n'
        '复原范围    约 1265 年是研究推定的阶段。七座小堂合并呈现，彩窗、木拱胎与内圈围护为示意。\n'
        '资料    H  ·  P  ·  J1    见 09 号文本。\n'
        '\n'
        '\n'
        '10    1277 年 9 月 26 日    先为一个祭坛举行祝圣礼\n'
        '节点 1277    第 865 帧    机位 H0  /  J1277\n'
        '\n'
        '在科隆居住的多明我会学者、主教大阿尔伯特（Albertus Magnus）主持了祭衣间祭坛的祝圣礼。祭衣间位于唱诗班北侧，今天这里用作圣体小堂。\n'
        '在一项横跨数代的工程里，一间小堂、一座祭坛、整个唱诗班可以分别启用。到十三世纪末和十四世纪初，部分大主教的遗骸又从旧堂迁往新礼拜堂，安葬于新造的墓室和墓碑下。\n'
        '\n'
        '观察    从东北角找一座贴着回廊的小型附屋。它比相邻的木脚手架低很多，显示出已使用部分和施工面的高度差。\n'
        '复原范围    日期对应祭坛祝圣。附屋只表现外部体量和窗洞，内部布置及墓葬未逐项重建。\n'
        '资料    H  ·  P    见 09 号文本。\n'
        '\n'
        '\n'
        '11    约 1300 年    石兽怎样把雨水送离墙面\n'
        '节点 1300    第 961 帧    机位 H0  /  J1300\n'
        '\n'
        '石匠在尖拱和柱头以外，还要解决屋面排水。沟槽把水送向外缘，伸出墙身的石质吐水口让水在空中落下。正因需要向外悬挑，躯干修长的兽形特别适合这种构件。\n'
        '工坊保存着约 1300 年以龙岩山粗面岩雕成的魔鬼形吐水兽。和它年代接近的还有唱诗班柱像。馆藏目录把这组人物的制作与安置追溯到约 1280 年。\n'
        '\n'
        '观察    沿着小堂檐口搜寻向外伸的短影。视线再往上移，内圈的木架还穿出低屋顶。今日北侧廊的大型双角龙是后来的作品。\n'
        '复原范围    小兽用同类造型示意排水位置。脚手架高度和分年顺序经过推演，未模拟雨水流动。\n'
        '资料    Sp  ·  Cf  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '12    1322 年 9 月 27 日    石墙两边，相差五个世纪\n'
        '节点 1322    第 1057 帧    机位 H0  /  J1322\n'
        '\n'
        '内唱诗班约 1320 年建成，两年后祝圣。三王圣龛随行列移入正东轴线上的圣母小堂。向西的出口暂时封墙，隔开尚未完成的横厅与长堂，直到 1863 年才完全拆通。\n'
        '黑色石材祭坛与白色卡拉拉大理石雕像形成鲜明对照。环顾两侧，104 个木雕座席的底架经树轮定年落在 1308 至 1311 年之间，其中还有为教皇和皇帝预留的专席。\n'
        '\n'
        '观察    先看高祭坛，再抬头数十四尊柱像。三王圣龛此时在祭坛更东边的小堂里，需绕到回廊，才能从栅栏外看见。\n'
        '复原范围    祝圣是集中的展示节点，座席、柱像和隔墙分期简化。旧堂残段的拆除压缩在此后一个区间。\n'
        '资料    Ca  ·  Ch  ·  Cf  ·  H  ·  L    见 09 号文本。\n'
        '\n'
        '\n'
        '13    约 1360 年    地基里的一枚钱币\n'
        '节点 1360    第 1153 帧    机位 H0  /  J1360\n'
        '\n'
        '南塔基础上层发现的钱币给施工测年提供了线索。钱币必须先铸成，再进入填筑层，因而能为这部分基础确定年代下限。结合地层位置，研究者判断基础在 1360 年左右接近完成。\n'
        '当时的总匠是萨伏依的米夏埃尔。东端投入使用后，工程已沿南横厅和南侧廊方向展开。面向西侧的新塔脚，为下一代雕刻门廊的石匠准备了承重基础。\n'
        '\n'
        '观察    视线从宽大的南塔基座沿一串较细的墩基向东移动，远处是已经建成的唱诗班。这两端将在很久以后才连成完整室内。\n'
        '复原范围    基础和钱币断代依据座堂资料。地面只标示部分墩基，未模拟地下桩基、地层或钱币本身。\n'
        '资料    H  ·  A    见 09 号文本。\n'
        '\n'
        '\n'
        '14    约 1370—1380 年    彼得门从墙里退了进去\n'
        '节点 1380    第 1249 帧    机位 H0  /  J1380\n'
        '\n'
        '面向西立面时，右手边是南塔。塔下彼得门的雕饰出自与帕勒家族有关的工匠。座堂十二处门廊中，只有这一处在中世纪已经部分完成。十九世纪的门廊设计以它为重要参照。\n'
        '沿门洞往里走，最外圈的尖拱最大，下一圈略小，直到内侧的门扇。连续后退的拱圈为雕像留出位置，也把厚墙转化成一段可行走、能避雨的门廊。\n'
        '\n'
        '观察    看门框侧边的人像与上方沿拱线排列的小像，再找山花中的透雕。今日 A4 机位适合检查拱券层次。\n'
        '复原范围    年代指中世纪雕饰的主要制作期。模型表现门廊的层次和节奏，未逐尊区分中世纪原作与后补雕刻。\n'
        '资料    Pe  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '15    1448—1449 年    钟声响起时，塔只建了三分之一\n'
        '节点 1449    第 1345 帧    机位 H0  /  J1449\n'
        '\n'
        '普雷蒂奥萨和斯佩齐奥萨两口大钟先后在工地铸成，铸钟坑仍可在中殿下方的考古区看到。此时南塔很可能已经升至约 56.14 米，之后数百年基本维持这个高度。\n'
        '塔顶是一台可以转向的木吊机。约 9.70 米见方的橡木底框斜放在塔顶，一根超过 15 米的木轴带着吊臂旋转。吊索把石料提起来，另外的牵引绳再把石料拉向需要的位置。\n'
        '\n'
        '观察    切换到特写，看斜放的底座、低矮的塔顶棚、吊臂和悬垂的石块。两口大钟藏在它们下方的塔身里。\n'
        '复原范围    1449 表示铸钟完成时的状态。脚踏轮原貌已佚，传动、臂长及吊石位置均为推演。\n'
        '资料    H  ·  Q  ·  Ks  ·  A    见 09 号文本。\n'
        '\n'
        '\n'
        '16    1520 年代起    中殿的屋顶一度只有十五米高\n'
        '节点 1525    第 1441 帧    机位 H0\n'
        '\n'
        '南塔工程停顿后，石匠仍在北侧工作。约 1520 年以后，大规模续建逐渐中断，直到十九世纪。中殿与横厅的临时屋顶大多从约 15 米高的柱头上方起坡，下面露着屋架。\n'
        '反差最大的是西面。南塔已过 56 米，北塔多数外墙只有约 5 米，兼作北侧廊尽头的东墙却超过 20 米。维持建筑和安排小修的机构仍然存在，礼拜生活也在继续。\n'
        '\n'
        '观察    从左至右辨认截短的南塔、长条低屋顶和高出一截的唱诗班。再转到北面，找先行起拱的两跨侧廊。\n'
        '复原范围    1525 是停建阶段的索引年。各工种停下的时间不同，模型也没有给整个工地指定一个停工日。\n'
        '资料    H  ·  C  ·  Q    见 09 号文本。\n'
        '\n'
        '\n'
        '\n'
        '第 03 章    未完工的岁月     1690 — 1824\n'
        '木吊机停在半截塔上，堂里的圣物和城里的政权几经变迁。\n'
        '\n'
        '17    1668—约 1690 年    旧石墙里的巴洛克新装\n'
        '节点 1690    第 1537 帧    机位 H0  /  J1690\n'
        '\n'
        '十七世纪中叶，三王圣龛的旧围栏年久失修。1668 年，雕刻家赫里贝特·诺伊斯受托制作新龛室。他把黑色抛光石灰岩、白色和彩色大理石组合在一起，还用上了旧围栏的铁件。\n'
        '差不多在同一个时期，盖罗十字架也换了背景。1683 年，座堂教士海因里希·梅林捐建大理石祭坛和放射状光轮。那圈金光与它围住的木雕，年代相差约七百年。\n'
        '\n'
        '观察    把特写和 1322 年的轴线小堂作比较。黑色细栏外面多了成对的红柱和白色檐部，金制圣龛仍在中央。\n'
        '复原范围    1690 节点合并了两项独立改造。门柱、栅格和檐部的组合为概括表达，未重制背墙浮雕。\n'
        '资料    T3  ·  G    见 09 号文本。\n'
        '\n'
        '\n'
        '18    1794—1796 年    圣龛离开，礼拜中止\n'
        '节点 1796    第 1633 帧    机位 H0  /  J1796\n'
        '\n'
        '法军 1794 年占领科隆前数周，座堂珍宝和三王圣龛已被送往阿恩斯贝格附近的韦丁豪森修院。原有的营建管理机构解散，档案被运往巴黎，许多记录从此散失。\n'
        '1796 年，教堂停止举行礼拜，先后被用作仓库和战俘营。部分铅屋面和青铜制品被熔作材料。1797 至 1798 年的冬天，关押在堂里的俘虏还把部分木制陈设拿去取暖。\n'
        '\n'
        '观察    镜头停在低矮的长堂里，临时屋架压在头顶，货箱堆进了本来留给人通行的位置。\n'
        '复原范围    用途变化据史料。箱子的数量、摆法和室内光照仅用于说明空间被占用的状态。\n'
        '资料    H  ·  C  ·  T2    见 09 号文本。\n'
        '\n'
        '\n'
        '19    1803—1804 年    圣物回来，圣龛短了一格\n'
        '节点 1804    第 1729 帧    机位 H0  /  J1804\n'
        '\n'
        '1803 年，教堂以堂区教堂的身份重新举行礼拜。1804 年主显节，人们庆祝座堂珍宝回到科隆。直到 1821 年科隆总教区恢复，这里才重新成为主教座堂。\n'
        '出逃辗转之后，金龛比先前少了一个开间。这里的“开间”指相邻两根小柱之间的一格。十九世纪回到巴洛克龛室中的那件金工，已经和中世纪的轮廓不同。\n'
        '\n'
        '观察    从栅格之间观察龛体，再看 1230 年和 1973 年。模型用六格与七格两套长边表达缩短与复原。\n'
        '复原范围    1804 标记回归，不能用来给每项金工修理断年。旅行中拆装和遗失的细节没有逐件模拟。\n'
        '资料    H  ·  T  ·  T2    见 09 号文本。\n'
        '\n'
        '\n'
        '20    1814—1816 年    图纸回来了，吊臂却不见了\n'
        '节点 1816    第 1825 帧    机位 H0  /  J1816\n'
        '\n'
        '1814 年，达姆施塔特“葡萄”旅店的阁楼里发现了西立面图 F 的北塔部分。1816 年，中部和南塔部分又在巴黎的古董商那里出现。整图高约 4.05 米，由 20 张羊皮纸拼合。\n'
        '这张图为日后的西面双塔提供了设计依据。与此同时，普鲁士当局在 1816 年拆下了腐朽的吊臂。市民抗议，加上一笔遗赠，新臂终于在 1819 年装回去。\n'
        '\n'
        '观察    在场景 06 比较第 1 帧和第 73 帧。回到场景 07 看 1816 年，南塔上只剩机座，长长的吊臂暂时消失了。\n'
        '复原范围    发现经过有文献。图 F 的确切绘制年代有不同意见。墨线按模型重绘，两片并置用于说明图纸关系。\n'
        '资料    F  ·  Fx  ·  Q    见 09 号文本。\n'
        '\n'
        '\n'
        '21    1822—1824 年    石匠名册上的第一个名字\n'
        '节点 1824    第 1921 帧    机位 H0  /  J1824\n'
        '\n'
        '苏尔皮茨·博瓦塞雷借版画和交游推动续建，1812 年就提出重设常设工坊。申克尔在 1816 年的勘查中警告，屋顶和唱诗班飞扶壁的状况已经十分危险。\n'
        '1822 年秋，阿勒特专职筹备修复。现存石匠名册第一条记录写于 1824 年 6 月 15 日，登记的是彼得·施图姆。8 月 2 日，西边有了固定石匠作坊。此后近二十年，重点在于修好旧作。\n'
        '\n'
        '观察    向东端看，脚手架贴着早已投入使用的礼拜堂和扶壁。对照 1842 年，施工重心随后转向西南侧。\n'
        '复原范围    用一组脚手架表示跨多年的维修区。名册所载西面作坊不在这组脚手架的位置。\n'
        '资料    Y3  ·  H  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '\n'
        '第 04 章    复工与封顶     1842 — 1880\n'
        '中世纪的图纸、十九世纪的铁屋架和科隆市民的筹款，在同一座建筑里相遇。\n'
        '\n'
        '22    1842 年 9 月 4 日    国王奠基，市民筹款\n'
        '节点 1842    第 2017 帧    机位 H0  /  J1842\n'
        '\n'
        '普鲁士国王腓特烈·威廉四世为续建工程奠基，希望把教堂建成跨越教派的民族纪念物。同年，科隆市民成立中央建堂协会。到完工时，协会已筹集续建所需经费的约六成。\n'
        '为这次仪式，工坊再次更换塔顶木吊机的吊臂，象征性地把一块石料提升到南塔上。日常施工却先集中在长堂与横厅，第一件大事是将半截建筑真正接起来。\n'
        '\n'
        '观察    先看南塔上重新出现的吊臂，再沿南侧脚手架观察木拱胎。木架勾出拱券弧线，石块在拱券合拢前由它承托。\n'
        '复原范围    日期对应续建奠基礼。施工用木架按构造逻辑布置，未重现仪式现场、观礼人群和全部旗饰。\n'
        '资料    C  ·  H  ·  P2  ·  Q    见 09 号文本。\n'
        '\n'
        '\n'
        '23    1848 年 8 月 15 日    六百周年，临时屋顶下的庆典\n'
        '节点 1848    第 2113 帧    机位 H0  /  J1848\n'
        '\n'
        '开工六百年后，长堂和横厅的侧廊都已有了拱顶。较高的中央部分砌过了三拱廊，在这一带上方先放一道向下敞开的临时屋架。上面继续施工，下面已经能举行典礼。\n'
        '8 月 15 日，座堂举行内部祝圣礼。同在这一年，革命席卷欧洲，黑、红、金三色旗也升上了科隆那台著名的吊机。国王曾经使用的营建标志，又有了新的政治含义。\n'
        '\n'
        '观察    在总览中比较 1525 年和这一年的屋顶高度。切到特写，找到吊机上的旗帜和后面已经封闭的东端。\n'
        '复原范围    庆典有明确日期。升旗记录只按年份表达。旗面姿态、固定点和临时屋顶的接缝为示意。\n'
        '资料    H  ·  C  ·  Q    见 09 号文本。\n'
        '\n'
        '\n'
        '24    1842—1855 年    从广场看南横厅\n'
        '节点 1855    第 2209 帧    机位 H0  /  J1855\n'
        '\n'
        '从南面走近，最先进入视野的是横厅的三道门、上方的巨窗和尖山墙。南横厅立面主要在 1842 至 1855 年间建成，是十九世纪续建较早完成的大块立面。\n'
        '横厅立面宽 39.95 米，高 69.95 米。两角细长的塔状构件把中间开窗的部分夹在当中。这里尤其适合区分石作和玻璃的年代，今天的彩色方格还要等一个半世纪才出现。\n'
        '\n'
        '观察    朝正南立面看，中央门上方没有一整圈独立的大圆形玫瑰窗。花饰嵌在尖拱窗头，下面是向上延伸的细长竖梃。\n'
        '复原范围    1855 年据南面断代。北横厅和局部装饰合并呈现，两面并非在同一天撤架。\n'
        '资料    Y2  ·  D  ·  Su    见 09 号文本。\n'
        '\n'
        '\n'
        '25    1860—1861 年    石拱顶上方是铁架\n'
        '节点 1860    第 2305 帧    机位 H0  /  J1860\n'
        '\n'
        '长堂与横厅的高墙达到设计高度，总匠恩斯特·弗里德里希·茨维尔纳采用铁结构承托屋面和交叉塔。他的理由是减少费用、自重和可燃材料。这一决定曾遭到坚持使用木材的支持者反对。\n'
        '屋架安装时，下面的高拱顶和外侧的飞扶壁还未全部到位。那段时间从室内抬头，能看到今天被拱壳遮住的三角形铁架。1860 年 10 月 15 日，茨维尔纳亲手安放了塔顶镀金铜星。\n'
        '\n'
        '观察    在仰视镜头里找外露的铁架。到场景 13 的 289 帧，东端仍是木架。转到 361 帧，再看它换成铁架后的样子。\n'
        '复原范围    铁架和星先到位，外饰延续到 1862 年初。铆钉、支座、侧向支承与杆件规格为概括表达。\n'
        '资料    H  ·  Z  ·  Z2  ·  Ri  ·  Rt    见 09 号文本。\n'
        '\n'
        '\n'
        '26    1863 年 7—9 月    最后一跨合拢，隔墙退场\n'
        '节点 1863    第 2401 帧    机位 H0  /  J1863\n'
        '\n'
        '7 月 3 日，长堂与横厅的最后一座大拱顶在交叉部合拢。工坊随即拆除阻隔内外五百多年的临时墙，9 月 12 日完成。原来画在墙顶的基督、彼得与保罗大型壁画也随之消失。\n'
        '从西面进入，视线终于能穿过中殿、交叉部和高唱诗班。此时仍未完成的是两座西塔之间的区域。人们先获得了接近完整的室内，十七年后才获得今天熟悉的城市轮廓。\n'
        '\n'
        '观察    先在场景 01 用 K6 从第 2397 帧进到 2398 帧看拆墙。再回场景 07，抬头看拱顶如何遮住 1860 年外露的铁架。\n'
        '复原范围    开通日期来自工坊记录。临时墙上部的画面依据旧照和色稿重绘，颜色、细节与安放高度为推演。\n'
        '资料    L  ·  H  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '27    1864 年    圣龛被移走，龛室留在原地\n'
        '节点 1864    第 2497 帧    机位 H0  /  J1864\n'
        '\n'
        '距离三王圣物抵达科隆已过七百年。长期放在东端圣母小堂的三王圣龛，这一年被移入珍宝室。游客若仍沿中世纪的路线走到回廊尽头，看到的是留在原处的巴洛克龛室。\n'
        '后来人们很容易把三王圣龛、它的外罩和所在的小堂当成一个整体。这里有三层不同的实体，一件可以移动的金工、一座可以拆装的石围护，以及仍属于哥特式建筑的固定空间。\n'
        '\n'
        '观察    两次特写使用相同的观察位置。对照 1690 年，红色石柱和铁格栅依然在场，中央金色的龛体已经离开。\n'
        '复原范围    工程只显示龛体移出后的空位。珍宝室的室内布局与搬运过程未建。\n'
        '资料    T3  ·  T2  ·  Sk    见 09 号文本。\n'
        '\n'
        '\n'
        '28    1868 年 3 月    拆吊机也得先搭支架\n'
        '节点 1868    第 2593 帧    机位 H0  /  J1868\n'
        '\n'
        '揭开机房的石板屋面后，工匠发现许多梁已经腐朽，连十九世纪更换的部分也不例外。为防止构件失稳，他们先把整座设备撑住。3 月 13 日拆下吊臂，继而移除中心转轴，当月末完成拆卸。\n'
        '一些还能利用的木料被制成椅子、十字架和小型吊机模型。与此同时，续建工地已经在用沿轨道行走的卷扬设备和蒸汽机，吊运方式发生了变化。\n'
        '\n'
        '观察    找出原来木吊机下方的方塔。机座已不见，沿塔身四周的高架向上延伸，北塔也进入集中施工期。\n'
        '复原范围    拆卸次序据当年施工报告的整理。脚手架为示意，轨道和蒸汽设备仅作文字说明。\n'
        '资料    Q  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '29    19 世纪 70 年代    怎样从方塔砌到八角塔\n'
        '节点 1876    第 2689 帧    机位 H0  /  J1876\n'
        '\n'
        '从方形下层过渡到八角形上层，四个角会留下空余。科隆两座塔各用四组约 30 米高的独立尖塔来处理这些角部。它们的体量足以与一座小教堂的钟塔相比。\n'
        '理查德·福伊格特尔领导最后的高空工程。西立面图提供了延续中世纪设计的依据，工坊在最忙的时候同时雇用五百多人。木架升到近百米，石匠才能在上面继续收紧塔冠。\n'
        '\n'
        '观察    绕过密集的施工架，在中央八边形与外圈尖塔之间寻找空隙。装配第 21 步移除了木架，轮廓更容易看清。\n'
        '复原范围    1876 是展现上层施工的年代切片。双塔实际进度不同，架体及分层界面作了概括。\n'
        '资料    Sp  ·  F  ·  H  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '30    1880 年 10 月 15 日    六百三十二年后的庆典\n'
        '节点 1880    第 2785 帧    机位 H0\n'
        '\n'
        '从 1248 年奠基算起，632 年过去了，其中超过三百年主体工程处于停顿。南塔高 157.22 米，北塔 157.18 米。两座开放式塔冠由石肋、透空花饰和最顶端的十字花组成。\n'
        '10 月 15 日举行竣工庆典，帝国借此彰显统一。普鲁士国家与天主教会的“文化斗争”尚在继续，科隆大主教没有出席。典礼结束后，拆架和室内装饰还持续了多年。\n'
        '\n'
        '观察    从西正立面沿塔冠外轮廓向上看。每座塔的八条石肋向顶点靠拢。再切到 E1，从塔内仰看透雕之间的天空。\n'
        '复原范围    节点取竣工庆典日期，略去收尾工作架。唱诗班的木屋架到 1883 年才换成铁架，可在场景 01 的第 2817 帧查看。\n'
        '资料    C  ·  D  ·  P1  ·  H  ·  Ri    见 09 号文本。\n'
        '\n'
        '\n'
        '\n'
        '第 05 章    风化与战争     1889 — 1956\n'
        '从正门落下的石雕，到战争里塌落的拱顶，工坊的任务从建造转向修护。\n'
        '\n'
        '31    1889 年    一座被拆开的巴洛克龛室\n'
        '节点 1889    第 2881 帧    机位 H0  /  J1889\n'
        '\n'
        '三王圣龛移走二十五年后，原地空着的巴洛克龛室被拆除。石件没有全部消失。1920 年，正面改作祭坛，安装在北横厅。到 2014 年，背墙也回到了教堂。\n'
        '背墙浮雕描绘圣物在 1164 年来到科隆，人物却穿着十七世纪的衣装，背景还出现了未完工的哥特式西立面。艺术家把旧事搬到了自己熟悉的城市里。\n'
        '\n'
        '观察    把 1690、1864、1889 三张特写连续翻过。先消失的是里面的金龛，后消失的是红柱围护，最后留下石墙和窗户。\n'
        '复原范围    地方文化资料也有 1894 年的说法。这里采用座堂针对龛室背墙的藏品记录所列的 1889 年。\n'
        '资料    T3  ·  T2    见 09 号文本。\n'
        '\n'
        '\n'
        '32    1906 年 5 月 20 日    一把雨伞挡住的石雕\n'
        '节点 1906    第 2977 帧    机位 H0  /  J1906\n'
        '\n'
        '庆典之后，工匠还在收尾。约 1,350 平方米的镶嵌地坪到 1899 年才完成。总匠福伊格特尔在 1902 年去世前，终于把整项工程看作结束了。\n'
        '四年后，一场主日大礼弥撒结束，正门上方一尊天使像的翅膀坠落。一把雨伞缓冲了冲击，现场无人受伤。伯恩哈德·赫特尔借此推动工坊扩充，长期的石材修护从此成为核心工作。\n'
        '\n'
        '观察    先在西门上方判断落石风险，再切换特写。画面中的施工架在东端，那里是此后三十多年更新飞扶壁的主要区域。\n'
        '复原范围    特写记录维修工作的方向。没有模拟石雕坠落，地坪也采用新绘几何纹样。\n'
        '资料    C  ·  H  ·  Mo    见 09 号文本。\n'
        '\n'
        '\n'
        '33    1918 年 3—7 月    大钟在钟室里被拆成块\n'
        '节点 1918    第 3073 帧    机位 H0  /  J1918\n'
        '\n'
        '安德烈亚斯·哈姆在 1874 年铸成的皇帝钟，钟口直径约 3.42 米，重约 26.25 吨。它的青铜钟身与风化的石墙不同，在第一次世界大战中被视作可征用的金属。\n'
        '根据总教区钟谱，座堂参议会作出决定后，这口钟于 1918 年春夏在钟室内就地分解，铜块无偿交付军用。钟架、楼梯和相邻的钟还在，中央却空了出来。\n'
        '\n'
        '观察    先在场景 01 选择 1880 年与 B5，再依次输入 1918 年、1924 年的帧号。看同一个钟位怎样由有到无，再换上一口新钟。\n'
        '复原范围    皇帝钟与圣彼得钟分别建模。口径依资料设定，钟身浮雕、铭文和悬挂五金作简化。\n'
        '资料    Ki  ·  K  ·  Ks    见 09 号文本。\n'
        '\n'
        '\n'
        '34    1923—1925 年    铭文上的年份早了一年\n'
        '节点 1924    第 3169 帧    机位 H0  /  J1924\n'
        '\n'
        '圣彼得大钟的铭文写着原计划的 1922 年，实际铸造日期是 1923 年 5 月 5 日，地点在图林根的阿波尔达。1924 年 11 月 30 日，这口约 24 吨的钟在西门前受祝圣。\n'
        '12 月 6 日，八名工人操作两台手摇绞盘、十根绳索，把钟提到 53 米高的钟室。每米要花约五分钟。平安夜试敲时绳索断裂。直到 1925 年 10 月，科隆人才又听见它的钟声。\n'
        '\n'
        '观察    对照上一张空钟架。看钟口外翻的厚缘、上方吊耳、背后的支撑和右边楼梯。模型里同一钟位的两口钟不会一起出现。\n'
        '复原范围    大钟专题和百年纪念册写 10 月 28 日，钟组名录却记全钟齐鸣为 10 月 10 日。两种记载并存，正文只采用月份。\n'
        '资料    K  ·  Ks  ·  Ki  ·  D  ·  Kb    见 09 号文本。\n'
        '\n'
        '\n'
        '35    1939 年秋    能搬的撤走，搬不走的包起来\n'
        '节点 1939    第 3265 帧    机位 H0  /  J1939\n'
        '\n'
        '战争爆发后，座堂人员陆续拆卸中世纪彩窗，转移珍宝。部分文物保存在北塔下面专用的防护空间，另一些被送到远离科隆的地方。留在原位的作品另做防护。\n'
        '1939 年 10 月，十四尊唱诗班柱像被分别包进木护箱，空隙填沙以缓冲冲击。一张室内照片中有没有这些木箱，后来甚至可以帮助研究者判断拍摄年代。\n'
        '\n'
        '观察    沿两排唱诗座往前看，彩色人像的位置变成成列的木箱，祭坛前堆有沙袋。再抬头看被临时封护的窗。\n'
        '复原范围    保护措施跨越多个时间点。模型把主要行动合并展示，木箱、运输箱和沙袋的数量与构造为推演。\n'
        '资料    Bs  ·  Sw  ·  H  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '36    1943 年 6 月与 11 月    四跨拱顶和一根塔柱\n'
        '节点 1943    第 3361 帧    机位 H0  /  J1943\n'
        '\n'
        '6 月底，北横厅四跨大拱顶在空袭中坍塌，厚重的横拱部分留存。11 月 3 日，又一枚炸弹在北塔角柱上炸出约十米高的缺口。塔还站着，内部与塔脚都已受创。\n'
        '营造工坊迅速组织抢修。据前总建筑师肖克－韦尔纳介绍，当年的账目记有约 27,000 块从威斯巴登调来的砖。红砖补块后来得到一个外号，意思近似“给大教堂补牙”。\n'
        '\n'
        '观察    在场景 07 贴近北塔看砖块与旧石交界。切到场景 01 的 K2，穿过幸存横拱之间的空隙，可以望见上方的铁架。\n'
        '复原范围    该节点合并两次空袭。砖补表现外露面，北横厅按四跨毁损处理，横拱、残茬和碎石位置为推演。\n'
        '资料    W  ·  W2  ·  W4  ·  W5    见 09 号文本。\n'
        '\n'
        '\n'
        '37    1945 年    站着的双塔，敞开的拱顶\n'
        '节点 1945    第 3457 帧    机位 H0  /  J1945\n'
        '\n'
        '战时座堂受到 14 枚重型爆破弹和 70 多枚燃烧弹命中。22 跨大拱顶里，9 跨被毁，另有 6 跨严重受损。大量十九世纪玻璃和旧管风琴损失，提前拆走的中世纪作品多得以保存。\n'
        '战后，修复与发掘同时展开。1946 年起，考古人员在地坪以下持续工作，调查区后来扩展至约 4,000 平方米。今天能够讲述罗马街区和旧堂的许多细节，就得益于这些地层。\n'
        '\n'
        '观察    沿中殿向上看。一块块浅色拱壳之间露出深色空隙，斜撑在更高处交叉。切换到 K1 还能看到北横厅失去的拱面。\n'
        '复原范围    模型撤去九跨拱壳。北横厅四跨有记录，其余五跨以中殿代表性位置示意。六跨重损未逐道模拟裂缝。\n'
        '资料    H  ·  C  ·  W  ·  W3  ·  A    见 09 号文本。\n'
        '\n'
        '\n'
        '38    1948 年 8 月 15 日    又一面隔墙，又一次局部开放\n'
        '节点 1948    第 3553 帧    机位 H0  /  J1948\n'
        '\n'
        '在奠基七百周年，修复后的唱诗班和临时整修的横厅重新开放。约 45 米高的隔墙把长堂工地挡在西边。北横厅原来的四跨大拱仍未恢复，工匠在三拱廊高度搭起临时天花。\n'
        '三王圣龛这时放到了中世纪高祭坛后方。交叉部东北角的新管风琴面对一片缩小的礼仪空间。等到隔墙打开，人们才会知道它的声音能否充满整座大堂。\n'
        '\n'
        '观察    从高唱诗班向西看隔墙。再切到 K3，临时天花从高窗下方横过北横厅，新管风琴悬在它的下方。\n'
        '复原范围    隔墙与天花有档案依据，板材、支撑和接缝为推演。从局部开放到 1956 年间的零星施工合并表示。\n'
        '资料    W3  ·  W4  ·  W6  ·  T2  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '39    1956 年夏    听得见整座长堂吗\n'
        '节点 1956    第 3649 帧    机位 H0  /  J1956\n'
        '\n'
        '在科隆举行天主教徒大会之际，损伤严重的长堂重新开放。隔墙退去，从祭坛边又可以沿完整的中轴望到西端。四面洞开的临时工区恢复为连续的礼仪空间。\n'
        '这给管风琴提出了新问题。原来服务于东端的乐器突然需要覆盖更长的距离、更大的室内容积。管风琴制造商的回顾把隔墙拆除视为声场变化的重要时刻。几十年后，中殿还将添置第二座大琴。\n'
        '\n'
        '观察    对照 1948 年与 1956 年。场景 01 可固定在 K1 机位观察北侧临时天花消失，再用 A6 顺着长堂看向东端。\n'
        '复原范围    重新开放不等于所有战痕都已消失。北塔砖补仍然可见。此处只讨论声音传播的空间条件，未作声学仿真。\n'
        '资料    C  ·  W3  ·  W4  ·  Or    见 09 号文本。\n'
        '\n'
        '\n'
        '\n'
        '第 06 章    一座仍在使用的教堂     1960 — 2026\n'
        '祭台、管风琴和彩色方窗加入古老的建筑，守护它的工作也延伸到城市的天际线。\n'
        '\n'
        '40    1960 年起    第二个祭坛为什么在十字正中\n'
        '节点 1960    第 3745 帧    机位 H0  /  J1960\n'
        '\n'
        '从西门向东走，中殿与横厅交汇的正方形空间叫交叉部。1956 年大会时这里使用临时祭台。此后，艺术家埃尔马尔·希勒布兰德为这里设计了祭坛、四座立式烛台和两座读经台。\n'
        '祭坛下部是铸造青铜板，上部透雕出葡萄枝、果实与鸟的图案，台面用带纹理的大理石。它与更东面的中世纪高祭坛同时存在。沿中轴观察，可以清楚区分两处礼仪中心。\n'
        '\n'
        '观察    在特写里沿青铜基座向上找石质台板。场景 04 的平面上，交叉部祭台正对四根大墩围出的中心。\n'
        '复原范围    座堂资料把整组作品分列在 1960 与 1971 年。模型按主要阶段表现，纹饰、烛台与读经台均经概括。\n'
        '资料    V  ·  Ca  ·  P    见 09 号文本。\n'
        '\n'
        '\n'
        '41    1965—1973 年间    八位天使与十九角星\n'
        '节点 1971    第 3841 帧    机位 H0  /  J1971\n'
        '\n'
        '高 109.12 米的交叉塔最初带有新哥特式锌制装饰。战火损坏了它的外饰，主要铁结构得以保留。战后总建筑师威利·韦雷斯选择更简洁的外形，八尊覆铅木天使接替了原来的尖山花。\n'
        '顶部的星却比天使早一个世纪。直径约 1.46 米的镀金铜星有十九个尖角，指向东方三王循星而来的传统故事。仰头看星，再低头看圣龛，可以在建筑的两个尺度上读到同一主题。\n'
        '\n'
        '观察    对照 1863 年的塔身和今日 B6。注意屋脊交点、竖直开口、八个外伸的天使和最高处的小星。\n'
        '复原范围    1966 年星已复位，1967 年天使登塔。1971 为观察点。不同资料给出的完工口径有别，塔身改造与收尾可计至 1973 年。\n'
        '资料    Z2  ·  Z  ·  W3  ·  D  ·  WD  ·  Rv  ·  Ve  ·  Ve2  ·  Vc    见 09 号文本。\n'
        '\n'
        '\n'
        '42    1961—1973 年    为圣龛补回一个开间\n'
        '节点 1973    第 3937 帧    机位 H0  /  J1973\n'
        '\n'
        '三王圣龛在 1794 年外迁后缩短了一格。1961 至 1973 年的修复使它大致恢复原来的比例。修复师面对的既有中世纪金工，也有历次拆卸、重组和修补留下的痕迹。\n'
        '恢复长度没有改变它在教堂中的新位置。圣龛仍立在高祭坛后方，远远就能沿着中轴看见。回廊里的朝圣者和中殿里的礼拜者，今天都能在不同距离看到这座金色小堂。\n'
        '\n'
        '观察    从长边数拱券，再切到 1804 年的缩短形态。比较时要看相邻小柱的数量，别用两个不同镜头中的画面宽度估算实长。\n'
        '复原范围    参考目录所述的长度变化重建两个版本。个别宝石、原件归属和修复工序不在模型的考证范围内。\n'
        '资料    T  ·  T2  ·  T4    见 09 号文本。\n'
        '\n'
        '\n'
        '43    1996 年    一座建筑，三项遗产标准\n'
        '节点 1996    第 4033 帧    机位 H0\n'
        '\n'
        '科隆大教堂以第 i、ii、iv 条文化标准列入《世界遗产名录》。评估关心建筑创造力、主教座堂类型的发展，也看重横跨中世纪与近代的信仰实践。\n'
        '西立面和东端看起来连贯，实际隔着不同的施工制度。从屋架材料、某一道柱像的年代、曾经拆掉的隔墙入手，反而最容易看见这种漫长的延续。\n'
        '\n'
        '观察    绕到东端，从放射礼拜堂、斜跨侧廊的飞扶壁一直看到最远的西塔。约 43.35 米的中殿内高与 19.80 米的侧廊内高可以在纵剖上直接比较。\n'
        '复原范围    列入名录是制度性事件。画面用完成后的建筑说明价值，广场人物、灯具与铺装提供比例，未按 1996 年逐项考据。\n'
        '资料    U  ·  D  ·  C    见 09 号文本。\n'
        '\n'
        '\n'
        '44    1998 年    一座三十吨的琴从上面挂下来\n'
        '节点 1998    第 4129 帧    机位 H0  /  J1998\n'
        '\n'
        '中殿北侧添置了一座燕巢式管风琴。乐器重约 30 吨，设有 56 个音栓。人们从下面只能看到突出墙面的琴箱和音管，它真正的悬挂结构还要向上追到拱顶之上的屋架。\n'
        '制作工坊把钢骨架悬挂在上部结构，并用横向连接限制摇摆。这样做让地面仍能通行，也给横厅原有的管风琴增加了一个位于长堂上空的声音来源。\n'
        '\n'
        '观察    在 B3 机位看音管长短的层次，再打开纵剖 C2。分清挂在中殿北侧的这座琴，与交叉部东北角较早设置的另一座琴。\n'
        '复原范围    重建琴箱、外露音管与支承的相对位置。琴内风道、传动系统、音栓机构和固定节点没有完整建模。\n'
        '资料    Or  ·  W4    见 09 号文本。\n'
        '\n'
        '\n'
        '45    2004—2006 年    视线越过莱茵河\n'
        '节点 2004    第 4225 帧    机位 H0  /  J2004\n'
        '\n'
        '2004 年，莱茵河对岸道依茨一带的高层开发计划引发担忧。世界遗产委员会把科隆大教堂列入《濒危世界遗产名录》。即使教堂本身没有动过一块石头，远望双塔的城市背景也可能改变。\n'
        '2006 年，委员会决定将教堂移出濒危名录，并继续关注右岸规划。同一时期，教堂内部也调整了观看方式。2004 年启用的新展座让朝圣者可以从三王圣龛下方穿过。\n'
        '\n'
        '观察    总览看双塔和交叉塔的高差，特写看高祭坛后方的新展座。相较 1973 年，龛体抬高，底下留出通道。\n'
        '复原范围    模型没有重建道依茨高楼方案，因而不能用于视廊评估。室内外两件事同年发生，彼此没有因果关系。\n'
        '资料    U  ·  U4  ·  T2    见 09 号文本。\n'
        '\n'
        '\n'
        '46    约 2004—2005 年    补砖应该保留下来吗\n'
        '节点 2005    第 4321 帧    机位 H0  /  J2005\n'
        '\n'
        '北塔角柱上的红砖曾经是最显眼的战争痕迹。修复时，工坊让外侧重现与周围协调的石材表面。要不要把一大块不同颜色的砖留作纪念，在当时和后来都引起争论。\n'
        '前总建筑师芭芭拉·肖克－韦尔纳回忆这场争论时，认为整座城市的战后拼补也在见证战争。对今天的观察者而言，若只看修好的塔脚，已经很难知道原来缺口有多大。\n'
        '\n'
        '观察    把 1943 年与这一年的特写放在一起。取景位置相同，可先用右侧窗框定位，再查看红砖所在的角柱表面。\n'
        '复原范围    资料分别在 2004 年和 2005 年记述砖面消失或覆石。工程取 2005 为完成节点，表示外观变化，未判断每块内填砖的去留。\n'
        '资料    W2  ·  W    见 09 号文本。\n'
        '\n'
        '\n'
        '47    2007 年    光落在一万多块方格上\n'
        '节点 2007    第 4417 帧    机位 H0  /  J2007\n'
        '\n'
        '格哈德·里希特设计的南横厅新窗覆盖约 106 平方米。11,263 块边长约 9.6 厘米的方形玻璃分成 72 种色调。部分色序由随机过程确定，镜像秩序又把两侧联系起来。\n'
        '走近时能辨出一个个色块，退远后却会先看见竖梃和尖拱。十九世纪的石质窗格限定了玻璃的边界，二十一世纪的色彩改变了阳光进入横厅的方式。\n'
        '\n'
        '观察    用 B7 放大观察，再回到 1855 年和 1956 年的南立面。尽量把注意力固定在同一片石窗框内。\n'
        '复原范围    方格总数、颜色种数和边长是实物资料。工程以独立种子和自定色板生成新图案，色序与方格总数均非原作复刻。\n'
        '资料    Su  ·  Y2    见 09 号文本。\n'
        '\n'
        '\n'
        '48    2026 年    工坊今天修到哪里了\n'
        '节点 2026    第 4513 帧    机位 H0  /  J2026\n'
        '\n'
        '工坊 2026 年度记录把南横厅西侧 A8 至 A9 飞扶壁列为重点，同时在工场准备相邻 B7 至 B9 部分的修复。正在使用的教堂需要定期检查石材、接缝、玻璃和排水构件。\n'
        '北侧廊的一只双角龙便保留着修复方法的线索。原件的头和部分翅膀损失后，工匠在 1996 至 1997 年间参照旧石膏模型补塑，再用更耐久的玄武岩雕出替身。\n'
        '\n'
        '观察    在 01 或 07 找到南横厅西侧的临时工作架，切到 00 看撤架后的石面。再去 E3，观察龙口怎样把水引向墙外。\n'
        '复原范围    工作架只指示修护区域，不代表某一天的现场搭设。双角龙是同题独立雕塑，尺度和姿态按观察需要调整。\n'
        '资料    Y  ·  Y2  ·  Sp    见 09 号文本。\n'
        ))
    textblock('07  分步构建与核对.txt', (
        '分步建模    /    02 装配，09 运镜\n'
        '\n'
        '每步列出几何怎样生成、该看哪里和对应函数。各步骤以完工帧为准。物体数按本步新增的网格物体统计。\n'
        '在 04 源码文本中搜索 def 加函数名。若要重新生成工程，请参考 11 号文本中的命令。\n'
        '\n'
        '\n'
        '01    场地与零标高    先给整座建筑找准方向\n'
        '\n'
        '02 就位范围 1–1 帧    完工标记 1 帧    09 镜头 97–192 帧\n'
        '新增 3 个物体    展开 5,921 个多边形    关联历史观察点 2026\n'
        '\n'
        '场景用米作单位。把西立面最西端定在 X = 0，向东取正，向北为 +Y。先搭展台与广场，在车站一侧分两段降下台阶。所有室内标高都从教堂地坪 Z = 0 量起。\n'
        '到场景 09 第 183 帧看十米网格。十字交点在 X = 79.20 米。尺寸标到建筑外缘，展台和行人都在量取范围之外。\n'
        '函数    podium()    plaza()    layout_drawing()\n'
        '\n'
        '\n'
        '02    基台与石铺地    把十字平面拆成几块地坪\n'
        '\n'
        '02 就位范围 25–34 帧    完工标记 73 帧    09 镜头 193–288 帧\n'
        '新增 5 个物体    展开 46 个多边形    关联历史观察点 1248\n'
        '\n'
        '从西向东排列四片矩形地坪。中间一片向南北伸出形成横厅，最东一片到 X = 116.36 米为止。沿七座小堂外缘依次取点，闭合最后一块多边形铺地。\n'
        '从正上方看地坪与横厅的接缝。基台只铺到墙身附近，西面折角扶壁和东端尖出的石作还会继续向外伸。\n'
        '函数    paving()    baseplate()    capplan()\n'
        '\n'
        '\n'
        '03    中殿及交叉墩    把圆柱拆成柱心和附柱\n'
        '\n'
        '02 就位范围 112–125 帧    完工标记 145 帧    09 镜头 289–384 帧\n'
        '新增 22 个物体    展开 66,820 个多边形    关联历史观察点 1300\n'
        '\n'
        '沿轴线两侧 Y = ±7.40 米排柱。把柱脚、柱身和柱头的不同半径连成一条纵剖折线，绕竖轴旋转得到柱心，再环列粗细相间的附柱。中央四墩另加高柱芯，接住交叉部。\n'
        '在平面里放大一个柱脚。四根主附柱分朝四个方向，细柱、环带和柱头叶饰共同形成束柱。改动柱距时同时检查肋拱端点。\n'
        '函数    pier()    lathe()    body()\n'
        '\n'
        '\n'
        '04    侧廊与回廊柱网    把两排侧廊转成环廊\n'
        '\n'
        '02 就位范围 171–200 帧    完工标记 217 帧    09 镜头 385–480 帧\n'
        '新增 74 个物体    展开 189,572 个多边形    关联历史观察点 1265\n'
        '\n'
        '接着在两侧约 15.45 米和 23.03 米处安排次柱与附墙柱。到东端改用两圈折线，内圈半径 7.39 米，外圈约 15.64 米。靠直段的第一跨单独拉长。\n'
        '在 04 场景用 D1 沿中轴走一遍。五廊在纵向平行，东头变成环绕祭坛的通道。回廊弯折处的柱线决定后面每块窗墙的方向。\n'
        '函数    body()    pier()    off()\n'
        '\n'
        '\n'
        '05    东端放射礼拜堂    为七座小堂分别定一个局部方向\n'
        '\n'
        '02 就位范围 245–271 帧    完工标记 289 帧    09 镜头 481–576 帧\n'
        '新增 55 个物体    展开 196,156 个多边形    关联历史观察点 1265\n'
        '\n'
        '取七条朝向，按 30° 递转。每堂用六个角点，内侧接环廊，外侧折成窗墙。靠近直段的首尾两堂裁平西缘。按各段端点求中点、长度与旋角，放入窗、翼墙和小尖塔。\n'
        '外墙几道折角会随光线分别变亮。框选同名窗时留意共享网格，若只想改一堂，先复制为单用户。六分拱壳留到第 10 步。\n'
        '函数    capplan()    lower_window()    chap_spur()\n'
        '\n'
        '\n'
        '06    侧廊窗墙与外墩    让窗墙真正开孔\n'
        '\n'
        '02 就位范围 311–349 帧    完工标记 361 帧    09 镜头 577–672 帧\n'
        '新增 88 个物体    展开 405,200 个多边形    关联历史观察点 1300\n'
        '\n'
        '先确定每跨净宽、起拱高度和顶端，再用两段圆弧合成尖拱。分开生成两侧墙垛与上方拱肩，把有窗格的透光面放在石框之后。沿外侧接入扶壁底座和出水兽。\n'
        '从窗孔旁横向移动，前后几层窗线应彼此错开。半跨为 a，起拱线以上的高度为 h 时，两侧圆弧共用半径 R = (a² + h²) / (2a)。\n'
        '函数    arch()    spandrel()    lower_window()    abutment()\n'
        '\n'
        '\n'
        '07    大拱廊及三拱廊    把墙面分为拱廊、三拱廊和高窗\n'
        '\n'
        '02 就位范围 391–413 帧    完工标记 433 帧    09 镜头 673–768 帧\n'
        '新增 138 个物体    展开 614,063 个多边形    关联历史观察点 1322\n'
        '\n'
        '沿柱头连接相邻柱心。在尖拱轮廓上逐道扫出石线脚，用拱肩补足上部墙体。大拱上方排列尺度更细的尖拱和短柱，构成三拱廊，侧面的承肋柱束继续向上。\n'
        '从中殿向侧廊看，最下面的大拱可以通行。上方那道窄廊的节奏更密，名称“三拱廊”不表示每跨只能开三个孔。\n'
        '函数    arcade()    triforium()    respond()\n'
        '\n'
        '\n'
        '08    横厅基座与门廊    先完成南北横厅的下层\n'
        '\n'
        '02 就位范围 464–475 帧    完工标记 505 帧    09 镜头 769–864 帧\n'
        '新增 16 个物体    展开 924,584 个多边形    关联历史观察点 1855\n'
        '\n'
        '在交叉部南北各接出四跨，两端以横厅正面封边。将门洞、侧部窗墙和角部支墩绕竖轴转到各自朝向。南北入口共用一组基本尺度，门楣与雕刻层次由各自参数控制。\n'
        '从横厅中轴看两端。门洞与后面的通道要相对，高处给尖拱巨窗和山墙留出净空。此时看到的局部空隙会在第 12 步补齐。\n'
        '函数    transepts()    tran_bases()    portal()\n'
        '\n'
        '\n'
        '09    塔脚与西面三门    在厚墙里一层层退进\n'
        '\n'
        '02 就位范围 527–573 帧    完工标记 577 帧    09 镜头 865–960 帧\n'
        '新增 53 个物体    展开 815,852 个多边形    关联历史观察点 1380\n'
        '\n'
        '用成组的折角扶壁、塔脚巨墩和塔厅拱跨建立双塔底部。按中门、左右侧门分别设跨宽，向里逐层退进门柱与拱券。沿拱弧排列小像，每尊像上再搭一座华盖。\n'
        '在 00 场景用 A4 看南塔下的彼得门，再用 B9 看中门。外墙转角处能看到石线脚与人物的真实厚度。雕像是概括性造型。\n'
        '函数    portal()    archivolt()    effigy()    west()\n'
        '\n'
        '\n'
        '10    侧廊肋架与拱壳    从边拱和对角肋求出拱壳\n'
        '\n'
        '02 就位范围 609–626 帧    完工标记 649 帧    09 镜头 961–1056 帧\n'
        '新增 70 个物体    展开 234,472 个多边形    关联历史观察点 1265\n'
        '\n'
        '矩形跨取四角，回廊用梯形，小堂用六边形。每个角沿弯曲的对角肋升到拱心，边界尖拱与肋线之间再按高度插值成曲面。低区起拱约 12.87 米，顶高约 19.80 米。\n'
        '从上往下看拱壳的脊线，再从侧廊仰看凸出的石肋。曲面与肋条都在同一片网格中，拆分编辑时可按相连部分选择。\n'
        '函数    rectbay()    vault()    sweep()\n'
        '\n'
        '\n'
        '11    高侧窗与竖肋    让高侧窗接在柱束上\n'
        '\n'
        '02 就位范围 694–713 帧    完工标记 721 帧    09 镜头 1057–1152 帧\n'
        '新增 95 个物体    展开 485,844 个多边形    关联历史观察点 1322\n'
        '\n'
        '把高窗下的承肋柱从三拱廊旁继续升高。每跨按实际长度单独计算窗洞，再把细长竖梃、尖拱、窗头花饰和金属拉条装进石框。不同方向的窗共用图案生成和贴图规则。\n'
        '把相机放在中殿，视线沿柱束上移。最高一层是直接对外采光的高侧窗。想改变颜色时，先分清玻璃材质、贴图和石窗格。\n'
        '函数    respond()    clere()    window()\n'
        '\n'
        '\n'
        '12    横厅山墙和角塔    在巨窗上安置透雕山墙\n'
        '\n'
        '02 就位范围 769–780 帧    完工标记 793 帧    09 镜头 1153–1248 帧\n'
        '新增 20 个物体    展开 580,920 个多边形    关联历史观察点 2007\n'
        '\n'
        '下部门廊就位后，先立横厅两角的塔柱与梯塔，再把竖向窗组嵌入正中。窗头上方接三角形山墙，在外缘排列叶饰，山墙和角塔之间保留透空。\n'
        '取 A8 正对南横厅。大圆花嵌在尖拱轮廓内。石框和玻璃可分期替换，今天看见的彩色方格比十九世纪的石作晚得多。\n'
        '函数    tran_window()    tranframe()    tran_crest()\n'
        '\n'
        '\n'
        '13    侧廊及环廊屋面    低屋面沿着东端转弯\n'
        '\n'
        '02 就位范围 833–839 帧    完工标记 865 帧    09 镜头 1249–1344 帧\n'
        '新增 11 个物体    展开 137,220 个多边形    关联历史观察点 1277\n'
        '\n'
        '沿中殿两侧铺斜屋面，在横厅转角收头。东端以小堂的平面点为基础，逐片接出折面与排水边。北侧祭衣间和附楼同组放入，体量与细部按可见外观概括。\n'
        '从东端略高处观察每片斜面。低屋脊应落在三拱廊以下，避免把高侧窗遮住。附楼屋顶和主堂的连结也能在这个角度看清。\n'
        '函数    lowroof()    lowchevet()    sacristy()\n'
        '\n'
        '\n'
        '14    高区铁屋架    先架屋顶骨架，给拱顶留出空间\n'
        '\n'
        '02 就位范围 894–907 帧    完工标记 937 帧    09 镜头 1345–1440 帧\n'
        '新增 5 个物体    展开 20,454 个多边形    关联历史观察点 1860\n'
        '\n'
        '先做一榀三角桁架。下弦横过两面高墙，斜向杆件接到屋脊，再用竖杆与交叉斜撑分格。沿长堂、横厅与唱诗班分段布置铁架。后殿转角处改用折扇形。塔间段放在第 19 步。\n'
        '在场景 03 的 C3 看拱顶、铁架与铅皮之间的间隔。到场景 13 的 R04 至 R06，对照唱诗班橡木、冷杉、铁架三代构造。连接件为示意。\n'
        '函数    truss()    framing()    east_frames()    east_fan()\n'
        '\n'
        '\n'
        '15    双层飞扶壁    把高墙、过渡墩和外扶壁连成一组\n'
        '\n'
        '02 就位范围 961–1006 帧    完工标记 1009 帧    09 镜头 1441–1536 帧\n'
        '新增 228 个物体    展开 1,889,272 个多边形    关联历史观察点 1300\n'
        '\n'
        '给每道长堂扶壁标出高墙、两条侧廊之间和外墙外侧三个点。靠内和靠外各跨一次，每跨分上下两道飞拱。东端各组绕后殿转向，横厅较窄，改成单跨双层。\n'
        '从 A7 沿飞拱看过去。下层靠近高拱的起拱区，上层接近高窗顶。斜拱将侧向作用传向墩体，石作表现用于理解构造，未作受力验算。\n'
        '函数    flyers()    flying()    stack_pier()\n'
        '\n'
        '\n'
        '16    高区拱顶与拱心石    在屋架下合上高拱顶\n'
        '\n'
        '02 就位范围 1060–1080 帧    完工标记 1081 帧    09 镜头 1537–1632 帧\n'
        '新增 20 个物体    展开 86,480 个多边形    关联历史观察点 1863\n'
        '\n'
        '沿约 31.76 米高的起拱线布置拱脚，把中殿与横厅各跨推到约 43.35 米。狭长跨里，纵拱与横拱的起点和曲线不同。后殿改用放射状肋线，在交点下方放置拱心石。\n'
        '从堂内看，铁屋架被遮在拱壳之上。对比 15 和 16 步的仰视，再打开 03 纵剖看两套结构之间的空隙。拱壳和拱心石同组就位。\n'
        '函数    vault()    rectbay()    square()\n'
        '\n'
        '\n'
        '17    铅板与屋脊花饰    让两条大屋脊在交叉部相遇\n'
        '\n'
        '02 就位范围 1134–1148 帧    完工标记 1153 帧    09 镜头 1633–1728 帧\n'
        '新增 6 个物体    展开 66,876 个多边形    关联历史观察点 1860\n'
        '\n'
        '沿总轴和横厅各建一条双坡屋面，把长坡拆成板带并抬起接缝。后殿用扇形折面围合。到两条屋脊的交叉区，单独补上四向连接与天沟，最后排入脊饰。\n'
        '对照 14、16、17 步，辨认桁架、拱壳和铅皮三层不同的几何。这里为了看清结构把外皮留到最后，十九世纪真实工序见 1860 年和 1863 年。\n'
        '函数    roof_main()    roof_apse()    crossing_roof()    crest()\n'
        '\n'
        '\n'
        '18    中央交叉塔    在中轴和横轴交点立小塔\n'
        '\n'
        '02 就位范围 1179–1214 帧    完工标记 1225 帧    09 镜头 1729–1824 帧\n'
        '新增 21 个物体    展开 118,196 个多边形    关联历史观察点 1971\n'
        '\n'
        '在 X = 79.20、Y = 0 处排出八只铁鞋，接上拉杆和中心环。向上架斜柱、带木钟架的鼓座、通廊和八片格构梁。塔冠装八尊天使，顶部的镀金星有十九个尖角。\n'
        '在 B6 看 109.12 米高的交叉塔。到场景 13 对照 R08 的铁架、R09 的新哥特式装饰与 R12 的新塔身。R13 与 R14 可见木钟架与四口唱诗钟。\n'
        '函数    iron_foundation()    drum_frame()    tower_lattice()    new_spire()    stellated_star()\n'
        '\n'
        '\n'
        '19    西立面第二层    补齐两座塔之间的最后几跨\n'
        '\n'
        '02 就位范围 1250–1294 帧    完工标记 1297 帧    09 镜头 1825–1920 帧\n'
        '新增 61 个物体    展开 558,779 个多边形    关联历史观察点 1868\n'
        '\n'
        '接高方塔巨墩、塔内墙与折角扶壁，穿插楼板和楼梯外壳。在两塔中间嵌入西大窗与山墙。同时回补西端塔间的两跨高拱、铁架与屋面，接上已经完成的中殿。\n'
        '用 A2 正投影检查西大窗对中，切到 A6 确认最西两跨与中殿接续。约在 1863 年，隔墙已拆，塔间的体量还留待西面续建。\n'
        '函数    west_middle()    west_pediment()    west_window_lacing()\n'
        '\n'
        '\n'
        '20    第三层与钟室    把楼梯、钟架和钟体分开\n'
        '\n'
        '02 就位范围 1322–1362 帧    完工标记 1369 帧    09 镜头 1921–2016 帧\n'
        '新增 41 个物体    展开 625,980 个多边形    关联历史观察点 1924\n'
        '\n'
        '继续砌起第三层方塔，加入转角塔墩与石螺旋梯。南塔内先放钟架，再把钟冠、钟腰和外翻的钟唇做成一条径向剖面，旋转成钟。各钟的吊耳与支撑朝向相应的架梁。\n'
        '用 B5 观察钟室。场景 07 中的 1918 年与 1924 年指向同一钟位，先见空架，再见圣彼得大钟。模型没有模拟摇钟和钟声。\n'
        '函数    third_storey()    tower_spiral()    belltower()    bell()\n'
        '\n'
        '\n'
        '21    八角层与扶壁塔簇    把方塔转换成八角形\n'
        '\n'
        '02 就位范围 1389–1435 帧    完工标记 1441 帧    09 镜头 2017–2112 帧\n'
        '新增 48 个物体    展开 660,848 个多边形    关联历史观察点 1876\n'
        '\n'
        '保留方塔四角的扶壁塔簇，在中间设八角平台。将一段钟廊透窗绕竖轴复制八次，再加外附柱、栏杆和内护栅。金属梯绕过中心空隙，分段升到观景层。\n'
        '从 E2 向上看梯段与平台的相交关系。模型按 386 级石梯与 147 级金属梯分组，合计 533 级。分段与北塔的对应做法是示意。\n'
        '函数    bell_face()    belfry_forest()    upper_platform()    steel_stair()\n'
        '\n'
        '\n'
        '22    镂空石肋与花轮    用石肋和中空花轮织出塔冠\n'
        '\n'
        '02 就位范围 1468–1503 帧    完工标记 1513 帧    09 镜头 2113–2208 帧\n'
        '新增 32 个物体    展开 298,144 个多边形    关联历史观察点 1880\n'
        '\n'
        '把塔冠分成八个扇区，高度越大，截面半径越小。沿各扇区边界扫出带线脚的主肋，在肋背插入卷叶。按每层可用净宽缩放窗花，把花轮跨接到两侧肋条。\n'
        '每塔有八件主肋和八组花轮。用 E1 从南塔里面仰望，可以透过孔洞见到天空。若调整收分，主肋和花轮要继续使用同一半径函数。\n'
        '函数    helmrad()    helmrib()    helmface()\n'
        '\n'
        '\n'
        '23    十字花封顶    把最后四厘米留在塔尖\n'
        '\n'
        '02 就位范围 1581–1583 帧    完工标记 1585 帧    09 镜头 2209–2304 帧\n'
        '新增 2 个物体    展开 17,860 个多边形    关联历史观察点 1880\n'
        '\n'
        '将十字花分成竖向石芯、三层伸臂与向外翻起的叶片。环绕石芯排列长短交错的枝条，再把同一组网格放到两个不同的顶座上，保留南北两塔的标高差。\n'
        '以教堂室内地坪为零，南塔最高点 157.22 米，北塔 157.18 米。透视中几乎看不出这四厘米，核对《构件索引》两件十字花的最高 Z 值即可。\n'
        '函数    capstone()    leaf()    west()\n'
        '\n'
        '\n'
        '24    高祭坛与木雕座    让木雕座席围合高唱诗班\n'
        '\n'
        '02 就位范围 1616–1641 帧    完工标记 1657 帧    09 镜头 2305–2400 帧\n'
        '新增 182 个物体    展开 588,851 个多边形    关联历史观察点 1322\n'
        '\n'
        '先抬高祭坛区，铺阶步和几何镶嵌纹样，再放高祭坛与烛台。沿两侧分排布置 104 个木雕座、端板和隔屏。在柱身前安放彩绘人物与华盖，补入拱肩绘饰。\n'
        '从 B1 顺着座席望向祭坛。每个座位可单选。柱像会在历史场景里被战时护箱遮护，别把它和 25 步装入的侧堂陈设混在一起。\n'
        '函数    stall()    high_altar()    pillar_icon()    mosaic()\n'
        '\n'
        '\n'
        '25    彩雕与堂内陈设    把圣龛做成一座微型教堂\n'
        '\n'
        '02 就位范围 1684–1715 帧    完工标记 1729 帧    09 镜头 2401–2496 帧\n'
        '新增 168 个物体    展开 437,376 个多边形    关联历史观察点 1973\n'
        '\n'
        '圣龛下层并列，上层架在两者中间。用小拱券划开立面，在每一格内布置金像、细柱与宝石，外加展示架。再放入长椅、侧祭台、墓葬与盖罗十字架等陈设。\n'
        '在 B2 看金龛，再到 K5 对照迁移前后的轴线小堂。圣龛、龛室、铁栅和今天的展架分别建模，不能当成一件永久固定的物体。\n'
        '函数    shrine()    gold_elevation()    pedestal()    gero_cross()\n'
        '\n'
        '\n'
        '26    管风琴与广场比例    用管风琴和行人校准尺度感\n'
        '\n'
        '02 就位范围 1748–1800 帧    完工标记 1801 帧    09 镜头 2497–2592 帧\n'
        '新增 196 个物体    展开 287,799 个多边形    关联历史观察点 1998\n'
        '\n'
        '沿北侧高处安装燕巢式管风琴，按音管分组调整管径与长度，补入悬挂灯具。在广场布置座凳、灯杆、树和行人。人物的姿态、衣色和朝向来自固定随机种子。\n'
        '先从 B3 看琴体与拱廊的相对尺度，再回到 A1 看广场的 106 个人物。完成状态与 00 场景的建筑和陈设相同。历史场景另有维修脚手架。\n'
        '函数    nestorgan()    organ_pipes()    casual_person()    site()\n'
        ))
    textblock('08  专题与两份名录.txt', (
        '十八个专题    /    人物、材料与城市史\n'
        '\n'
        '每篇提供一个可回看的年份和机位。结尾附总建筑师名录及今日钟组。\n'
        '\n'
        '\n'
        '01    堂名与礼仪    同一座堂里的两条路线\n'
        '相关节点 1164    01 或 07 第 481 帧\n'
        '\n'
        '教堂的正式名称是 Hohe Domkirche Sankt Petrus，主保圣人是使徒彼得。旧堂的双向祭坛、哥特式西面的彼得门以及后来以他命名的圣彼得大钟，让一个名字出现在好几种建筑尺度上。\n'
        '另一条线索从三王圣物的迁入开始。祭坛旁有神职人员使用的座席，唱诗班外围另有回廊。1322 年后，朝圣者可以绕到最东侧的小堂，隔着栅栏瞻仰金龛。\n'
        '今天，圣龛陈列在高祭坛之后。2005 年 8 月 18 日，本笃十六世在科隆世界青年日期间到访这里。中殿尽头那座小小的金色建筑仍是很多人前来朝圣的目的地。\n'
        '\n'
        '看平面时先沿中殿走向祭坛，再沿侧廊绕到祭坛背面。两条视线指向同一件圣物。\n'
        '资料    Da  ·  Pe  ·  Ks  ·  T  ·  T2  ·  V2  ·  V3    见 09 号文本。\n'
        '\n'
        '\n'
        '02    营造者    谁在管理这座工地\n'
        '相关节点 1824    01 或 07 第 1921 帧\n'
        '\n'
        '中世纪的总匠本是石匠师傅。到了主持大教堂这样的工地时，主要职责已经转向设计、安排工序和监督工匠。筹款、记账由座堂参议会中负责营建财务的人员承担。\n'
        '格哈德奠定总体布局，东部底层的回廊和小堂与他有关。工坊根据建筑形式判断，他熟悉法国北部盛期哥特式教堂。对更高位置的窗和三拱廊，工坊只作可能归属的判断。\n'
        '十九世纪的续建先由阿勒特负责整修，茨维尔纳推进新屋架和横厅，福伊格特尔接手高拱与双塔。工程完成之后，这一职位继续负责修护。\n'
        '\n'
        '名录按工坊公布的任职线索整理。中世纪的“某年前”是档案上下限，不能读成精确交接日。阿勒特当时的职衔为工程主管。\n'
        '资料    Ma  ·  Ge  ·  Y3  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '03    材料与地理    石头从哪里来\n'
        '相关节点 1906    01 或 07 第 2977 帧\n'
        '\n'
        '中世纪工坊在波恩附近的龙岩山开采粗面岩，地面以上的大部分石墙与柱子用它砌筑。地基里另有柱状玄武岩和凝灰岩，拱顶也用凝灰岩。看起来连续的一根灰色轮廓，内部材料并不单一。\n'
        '十九世纪续建时，长堂、横厅大量使用施莱特多夫砂岩，双塔外部多用奥伯恩基兴砂岩。小尺度石像与华盖则适合细致加工的法国石灰岩。\n'
        '二十世纪先后常用克伦斯海姆贝壳灰岩和隆多夫玄武岩熔岩。自二十世纪九十年代起，工坊注重让替换材料的外观、地质性质接近旧料，来源也延伸至意大利和捷克。\n'
        '\n'
        '模型按表面明暗、纹理和风化程度分材质。上面的材料史不能拿来给渲染图中每块石头标产地。\n'
        '资料    St  ·  Sp  ·  Y2    见 09 号文本。\n'
        '\n'
        '\n'
        '04    城市与记忆    石刻中的权利，木雕中的偏见\n'
        '相关节点 1322    01 或 07 第 1057 帧\n'
        '\n'
        '1266 年，大主教恩格尔贝特二世颁布一份针对科隆教区犹太人的特许状。它刻在两块法国石灰岩板上，高逾两米，涉及城墙外墓地的安葬权、商品关税和借贷等事项。\n'
        '向堂内走几步，历史留下了另一类证据。十四世纪初唱诗座席的五百多件小像和浮雕里，有的以歧视性形象污蔑犹太人。如今，座堂在专题导览中解释这些图像怎样传播偏见。\n'
        '一件文书和一组雕刻出现在同一座建筑里。只读特许状，会漏掉公共图像传播的敌意。只读这些木雕，也不能还原当时社群的法律和经济处境。\n'
        '\n'
        '图中只指明唱诗座席所在的区域。特许状全文和带有歧视内容的原雕刻均未照搬进模型。\n'
        '资料    J1  ·  J2  ·  Ch    见 09 号文本。\n'
        '\n'
        '\n'
        '05    同机位观察    金龛、外罩和空位\n'
        '相关节点 1864    01 或 07 第 2497 帧\n'
        '\n'
        '中世纪高唱诗班祝圣时，圣物迁入最东侧的轴线小堂。小堂有自己的窗、地面和祭台。铁栅后的金龛是可以抬走的器物。\n'
        '十七世纪，旧围护被多色石材的龛室取代。1794 年避险时，工匠和教士带走了圣物与圣龛。1804 年圣物归来，龛体在拆装之后短了一个开间。\n'
        '1864 年，龛体移入珍宝室。石质外罩在小堂里又留了多年。此后外罩被拆开，背墙仍以另一种形式存留。1948 年，高祭坛后方成为圣龛新的陈列位置。\n'
        '\n'
        '四幅图都用 K5。第三幅的空栅与第四幅里连外罩也腾空的小堂，分别对应搬走器物和拆走围护。\n'
        '资料    T  ·  T2  ·  T3  ·  Sk    见 09 号文本。\n'
        '\n'
        '\n'
        '06    塔顶机械    木吊机怎样转向\n'
        '相关节点 1449    01 或 07 第 1345 帧\n'
        '\n'
        '四根约 9.70 米长的橡木梁搭成斜置方框，上面是逐层收窄的机架。中间一根超过 15 米长的木轴，下端包在铁套内，尖端坐进承窝。转动这根轴，吊臂和屋顶小罩可以一起转过整圈。\n'
        '吊臂与轴固定，不能像现代起重机那样随意变幅。石块升到塔顶附近，工人还要用另外的绳索把它牵到砌筑位置。最晚一根吊臂装于 1842 年，报道给出的臂长约 13.15 米。\n'
        '设备停用后成了城市地标。1816 年拆去腐朽吊臂，1819 年又补装。到了 1868 年，拆卸者必须先加固腐朽的木梁，才敢卸掉吊臂和转轴。\n'
        '\n'
        '吊机的轴端铁套留存至今。原有脚踏轮已经遗失，模型依据文字推演。机构为静态分期，未做承载或绳索动力学求解。\n'
        '资料    Q  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '07    西立面图 F    一幅图怎样在两座城市重聚\n'
        '相关节点 1816    01 或 07 第 1825 帧\n'
        '\n'
        '科隆大教堂保存下来的七幅中世纪建筑图中，西立面图 F 的画幅尤其大。它由二十张羊皮纸接成，通高约 4.05 米，描绘从入口到双塔尖的完整立面。\n'
        '图纸曾经失散。1814 年在达姆施塔特旅馆阁楼找到北塔部分。两年后，中段与南塔部分在巴黎重新出现。对十九世纪的续建者而言，这张图把残缺的塔脚和计划中的高空轮廓连在了一起。\n'
        '在 06 场景把时间轴从第 1 帧拖到第 73 帧。桌上出现的第二组图纸有自己的纸面与墨线。近看纸边和门窗的中轴，可以理解为什么要把两张残片合在一起读。\n'
        '\n'
        '图面以模型的立面模数独立重绘。纸缝、墨迹、图版宽度和制图桌为示意。发现年份与图纸绘成年代须分开。\n'
        '资料    F  ·  Fx  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '08    消失的隔墙    一幅无法搬走的画\n'
        '相关节点 1863    01 或 07 第 2401 帧\n'
        '\n'
        '临时墙朝东的一面画有基督、彼得与保罗。颜料直接画在建筑石材上，难以整幅揭取。1863 年拆墙前，总建筑师福伊格特尔让人摄影、绘制彩色记录，并描摹三位主要人物。\n'
        '这套记录包括由 57 张透明纸组成的 25 幅描图，最大一幅长达 4.62 米。基督像记录较完整，两位使徒只描到腰部。捐献者和盾徽等细节没有留下同样的描图。\n'
        '2025 年，工坊重新拍摄描图并进行数字拼合。这次模型重新铺排蓝底方格、金色星空和人物色面，让观看者站回唱诗班，以约十五米高的画面感受它与尖拱之间的尺度。\n'
        '\n'
        '第 2397 帧仍有画，第 2398 帧拆墙。模型用 1380 作为壁画已经出现的观察节点，创作年份、尺寸、色彩与细部均留有不确定性。\n'
        '资料    L  ·  Ma  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '09    剖面阅读    拱顶之上还有一座屋顶\n'
        '相关节点 1860    01 或 07 第 2305 帧\n'
        '\n'
        '中殿内部净高 43.35 米，侧廊约 19.80 米，高差给高侧窗留出了空间。站在中殿仰望，眼睛看到的是石拱的内表面。上方另有一个不易从堂内看见的屋架空间。\n'
        '拱壳与肋、墙和柱共同工作。长堂两侧有双排侧廊，飞拱从高墙分两段跨出，经中间支墩抵达外扶壁。东端则要绕过转折中的回廊和小堂，扶壁改变朝向。\n'
        '十九世纪工地有过一个适合观察结构的阶段。铁架已经立起，下方拱顶还未合拢，光从高窗照到屋架。今天切开模型，才能同时看清弧形的拱壳、三角桁架和最外面的金属屋面。\n'
        '\n'
        '在场景 03 的 C3 看拱顶上方的铁桁架。场景 11 的 X5 将铅皮、铁架与石拱壳分别拉开。三代屋架的更替见专题 17。\n'
        '资料    D  ·  H  ·  Z  ·  Z2  ·  P    见 09 号文本。\n'
        '\n'
        '\n'
        '10    登塔与透雕    爬到石塔冠的里面\n'
        '相关节点 1880    01 或 07 第 2785 帧\n'
        '\n'
        '今天公开的登塔路线在南塔内。先沿石质旋梯爬到将近 75 米，最后一段换为金属梯。登上约百米高的观景平台，已经走过 533 级台阶，离塔尖却还有约五十多米。\n'
        '视线向上，塔顶的透空石作更像一组逐层缩小的窗。模型把八条主要棱肋和夹在其间的八组透雕分开建模。花轮的尺寸随高度递减，中央空间一直向上收束。\n'
        '正面看双塔会觉得完全等高。座堂公布的南北塔高度却相差四厘米。模型以内地坪为基准，末端十字花共用同一套造型，把安放标高错开 0.04 米。\n'
        '\n'
        '在 E2 抬头找金属折返梯，在 E1 仰望花轮。两塔的梯段均为结构示意，分配的级数和路线不可当作游客通道图。\n'
        '资料    Cl  ·  D  ·  R  ·  F    见 09 号文本。\n'
        '\n'
        '\n'
        '11    钟组名录    最老的钟不一定最早就位\n'
        '相关节点 1924    01 或 07 第 3169 帧\n'
        '\n'
        '今天的十二口钟分属两处。八口悬在西端南塔，另四口在屋脊交点的交叉塔。铸造、升塔、挪换钟架和第一次敲响往往分属不同年份。\n'
        '以圣彼得大钟为例。1923 年铸造，1924 年升入钟室。第一次试鸣遇到绳索断裂，次年十月才听到成功的钟声。前一口皇帝钟已在 1918 年拆解。\n'
        '最轻的克拉拉钟只有约 70 千克，1621 年铸成。它在十九世纪就曾挂在交叉塔，后来在南横厅外用作警报钟。2023 年 3 月，清洁和更换钟锤后，它重新回到交叉塔。\n'
        '\n'
        '钟组表列圣彼得钟口径 3,210 毫米，座堂专题与文字说明写 3.22 米。表格保留目录数值，模型取 3.22 米。克拉拉钟只表现 2023 年复位后的状态。\n'
        '资料    Ks  ·  K  ·  Ki  ·  Kl    见 09 号文本。\n'
        '\n'
        '\n'
        '12    北横厅的战争与修复    同一片横厅，四个时刻\n'
        '相关节点 1943    01 或 07 第 3361 帧\n'
        '\n'
        '从交叉部向北抬头。1939 年，四跨肋拱仍在头顶。1943 年 6 月底，爆炸使四跨拱顶坍塌，并毁掉了原有的管风琴。部分横拱留存，拱面之间露出原本藏在高处的铁屋架。\n'
        '1948 年重新开放东部时，这里的大拱顶尚未复原。三拱廊高度的一道临时天花把礼仪空间与高空工地分开。交叉部东北角安装了新的管风琴。\n'
        '1956 年，长堂、横厅与东部重新贯通。临时板顶和隔墙退出，新的琴体却留在原位。从这个固定的观察点，能同时辨认屋顶高度、窗上玻璃与琴体的变化。\n'
        '\n'
        '用 K1 比较四个年份，K2 专看幸存横拱，K3 专看低天花与琴。石块、孔洞和覆盖板的轮廓依据照片与文字推演。\n'
        '资料    W  ·  W3  ·  W4  ·  W5  ·  W6    见 09 号文本。\n'
        '\n'
        '\n'
        '13    战争与公共记忆    墙上的两类痕迹\n'
        '相关节点 2005    01 或 07 第 4321 帧\n'
        '\n'
        '纳粹时期，营造工坊受国家管理。总建筑师彼得·菲瑟尼希在采访中说，三十年代后半期，一些员工曾在更换的石头上把纳粹标记与年份刻在一起。工坊选择保留痕迹，在屋顶导览中说明来历。\n'
        '北塔角柱有另一块更醒目的补丁。1943 年 11 月，工人为防止失稳，用砖填补炸出的巨大缺口。它在战后留了六十余年，逐渐成为那代人记住战争的一个地点。\n'
        '2004 至 2005 年，工坊用修复石作恢复角部轮廓。曾经公开讨论的问题仍然成立。对刚刚修复过的建筑，后来的参观者还能从哪里辨认它经历过哪些事？\n'
        '\n'
        '两幅补砖对照图来自模型。纳粹时期的石刻仅在文字中说明。两种痕迹产生的背景不同，也没有被用同一种方式处理。\n'
        '资料    Ns  ·  W2  ·  W    见 09 号文本。\n'
        '\n'
        '\n'
        '14    玻璃与石格    一座窗洞里的三个年代\n'
        '相关节点 2007    01 或 07 第 4417 帧\n'
        '\n'
        '从广场看南横厅，先读十九世纪的尖拱和细长竖梃。换到室内，玻璃的变化才占据视野。原有彩窗在战争中损毁，修复后曾由浅色玻璃占据这片巨大开口。\n'
        '2007 年，格哈德·里希特设计的新窗启用。11,263 块边长约 9.6 厘米的方玻璃分属 72 种颜色。局部使用随机排列，镜像关系又使大尺度的窗格相互呼应。\n'
        '渲染时先用独立的色序生成方格，再沿高窗的尖拱轮廓裁切。观察时可先退到交叉部，看整体色带与光，再靠近看金属分格和石梃如何把图案切成几段。\n'
        '\n'
        '上述方块数量和尺寸指真实作品。模型用独立配色与排列来表现光感。石格、临时封护、战后浅窗及现代彩色层可以分开辨认。\n'
        '资料    Su  ·  Y2  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '15    日常维护    修好一只走兽，需要几代工匠\n'
        '相关节点 2026    01 或 07 第 4513 帧\n'
        '\n'
        '这只双角龙从北侧廊探出头，口部伸到墙面以外，目的是把水引离石墙。原件的头部和翅膀受损。工坊借助旧模型补出残缺形状，再雕制耐候的替代品。\n'
        '1996 年列入世界遗产的是大教堂这座建筑。2020 年 12 月 17 日，德国、法国、奥地利、瑞士、挪威共十八家营造工坊联合申报的工艺和传习实践，又被联合国教科文组织列为优秀保护实践。\n'
        '在 2026 观察点，南横厅西侧仍有工作架。工地会改变，修护也会继续。看完这一组图，再回到 1248 年的放线和石料场，能看到两代工坊面对的是同一块场地。\n'
        '\n'
        '2026 年状态以公开工坊信息为依据。维修架表示工作范围，位置与工序均有概括，无法据此判断任一日期的实时围挡。\n'
        '资料    Sp  ·  Y  ·  Y2  ·  U  ·  U5  ·  U6    见 09 号文本。\n'
        '\n'
        '\n'
        '16    旧脊塔    屋脊上的两口小钟\n'
        '相关节点 1449    01 或 07 第 1345 帧\n'
        '\n'
        '两座大塔还没升起来时，唱诗班西端的屋脊上已经有一座小木塔。它位于临时山墙后方。站在西面往东看，山墙上的大星和屋顶的小塔会上下相接，位置比今天的交叉塔更靠东。\n'
        '1744 年，工匠用巴洛克式小塔取代旧塔，塔里悬着两口钟。1809 年底部才添过一层铅皮。两年后勘查，六根主柱已经虫蛀松脱，唱诗班最西端的一根屋梁被压得向南下沉、折断。\n'
        '勘查者建议赶在冬天前卸掉塔身。命令直到 1812 年 6 月才下达，工匠把塔拆到新包铅皮的部位为止。从山墙后露出的那一截残脚，可以帮助辨认完工之前的屋顶景象。\n'
        '\n'
        '场景 13 的前 3 个机位共用视角。第一张选 1449 年说明晚期中世纪的状况。早期塔形、钟位、各段高度和残脚移除时间均有推演。\n'
        '资料    Rv  ·  Z  ·  Rw    见 09 号文本。\n'
        '\n'
        '\n'
        '17    屋架与铅皮    庆典过后三年，屋顶还在换梁\n'
        '相关节点 1880    01 或 07 第 2785 帧\n'
        '\n'
        '约 1300 年，唱诗班的橡木屋架上已经铺了铅板。法国占领时期失修，工匠到十九世纪二十年代又用冷杉木修换屋架。1860 年长堂架起第一批铁桁架时，东端还保留着木结构。\n'
        '1859 年 9 月 14 日，工地向科隆的机器制造厂订购铁件。次年 4 月 5 日吊上第一榀桁架，10 月 15 日星已升到交叉塔顶。铺铅板和装塔身外饰的工作一直持续到 1862 年初。\n'
        '1880 年双塔举行竣工庆典，唱诗班直到 1883 年才由木架改成铁架。支架数次更替，最外层一直离不开铅。工坊估计今日各处屋面合计约 12,000 平方米，铅板总重约 600 吨。\n'
        '\n'
        '在场景 13 依次输入 217、289、361 帧。三张图只抽出同一段唱诗班屋架。1824 年代表一段修护期，杆件密度和节点均作图解。\n'
        '资料    Rm  ·  Rw  ·  Ri  ·  Rt  ·  H    见 09 号文本。\n'
        '\n'
        '\n'
        '18    交叉塔    八只铁鞋如何托起第三座塔\n'
        '相关节点 1971    01 或 07 第 3841 帧\n'
        '\n'
        '茨维尔纳确定塔的外形，理查德·福伊格特尔绘制铁结构图。八根铸铁斜柱长约 8 米，直径约 54 厘米。每只柱脚铁鞋都连着一根直径约 8 厘米的拉杆，拉向拱顶上方的中心环，约束柱脚向外张开。\n'
        '斜柱托住一圈平台。往上是角柱长 12.40 米的八角鼓座、开敞的通廊和由八片格构梁拼合的塔冠。格构梁每隔约 3.2 米用环带和斜撑连在一起。四口唱诗钟安置在鼓座内的木架上。\n'
        '1961 年拆去受损塔冠的锌饰。工匠在 1965 年摘下旧星，修整、重新镀金，次年 7 月又将它安回去。1967 年，八尊覆铅木天使登塔。在交叉部仰望，整套铁鞋和拉杆都被石拱顶挡住。\n'
        '\n'
        '在场景 13 找 R07、R08 和 R15。再翻到 R18，数一数正二十面体上伸出的十九个尖角。余下一面连接安装座。塔内节点与四钟的次序均作示意。\n'
        '资料    V40  ·  V41  ·  V41b  ·  V42  ·  Rv  ·  Rt  ·  Kb  ·  Z  ·  Z2  ·  Kl  ·  Ve  ·  Ve2  ·  Vc    见 09 号文本。\n'
        '\n'
        '\n'
        '总建筑师名录    /    参见资料 Ma 与 Ge\n'
        '工坊的中世纪任期常用档案上、下限表示，空白期不据此推算。\n'
        '\n'
        '01    1248 至 1271 年前    Gerhard\n'
        '02    1271 年前至 1308 年前    Arnold\n'
        '03    1308 年前至 1331    Johann\n'
        '04    1331 至 1333 年 6 月前    Rutger\n'
        '05    1353 年前至 1380/81    Michael von Savoyen\n'
        '06    1395 年前至 1412    Andreas von Everdingen\n'
        '07    1424 年前至 1445    Nikolaus von Bueren\n'
        '08    1452 年前至 1469    Konrad Kuyn\n'
        '09    1471 年前至 1491 年后    Johann von Frankenberg\n'
        '10    1823 — 1833    Friedrich Adolph Ahlert\n'
        '11    1833 — 1861    Ernst Friedrich Zwirner\n'
        '12    1861 — 1902    Richard Voigtel\n'
        '13    1903 — 1927    Bernhard Hertel\n'
        '14    1928 — 1944    Hans Güldenpfennig\n'
        '15    1944 — 1972    Willy Weyres\n'
        '16    1972 — 1998    Arnold Wolff\n'
        '17    1999 — 2012    Barbara Schock-Werner\n'
        '18    2012 — 2015    Michael Hauck\n'
        '19    2016 起    Peter Füssenich\n'
        '\n'
        '\n'
        '今日钟组    /    参见资料 Ks、K 与 Kl\n'
        '下列年份为铸造时期，直径按座堂钟组表记录。\n'
        '\n'
        '西面南塔\n'
        '01    Petersglocke    1923    24,000 千克    3,210 毫米\n'
        '02    Pretiosa    1448    10,500 千克    2,392 毫米\n'
        '03    Speciosa    1449    5,600 千克    1,945 毫米\n'
        '04    Dreikönigenglocke    1880    3,800 千克    1,740 毫米\n'
        '05    Ursulaglocke    1862    2,550 千克    1,600 毫米\n'
        '06    Josephglocke    1998    2,110 千克    1,468 毫米\n'
        '07    Kapitelsglocke    1911    1,400 千克    1,287 毫米\n'
        '08    Aveglocke    1911    780 千克    1,080 毫米\n'
        '\n'
        '交叉塔\n'
        '09    Angelusglocke    14 世纪    762 千克    1,047 毫米\n'
        '10    Mettglocke    1719    280 千克    788 毫米\n'
        '11    Wandlungsglocke    14 世纪    428 千克    806 毫米\n'
        '12    Klaraglocke    1621    70 千克    486 毫米\n'
        ))
    textblock('09  资料与原文链接.txt', (
        '资料索引    /    06 和 08 号文本的出处代号\n'
        '\n'
        '直接链接用于查阅原文。模型、图纸重绘、场景照明及历史推演由本工程生成。\n'
        '\n'
        'H    科隆主教座堂 · 营建史\n'
        'https://www.koelner-dom.de/erleben/geschichte\n'
        '年表  313  550  873  970  1050  1164  1230  1248  1265  1277  1300  1322  1360  1380  1449  1525  1796  1804  1824  1842  1848  1860  1863  1868  1876  1880  1906  1939  1945     专题  02  06  07  08  09  14  17\n'
        '\n'
        'D    科隆主教座堂 · 建筑尺寸\n'
        'https://www.koelner-dom.de/erleben/der-dom-in-zahlen\n'
        '年表  1855  1880  1924  1971  1996     专题  09  10\n'
        '\n'
        'P    大教堂竞赛文件 · 平面，第 13 页\n'
        'https://api.koelner-dom.de/uploads/240108_WD_Koelner_Dom_Auslobung_85a1c59f74.pdf#page=13\n'
        '年表  1248  1265  1277  1960     专题  09\n'
        '\n'
        'A    科隆主教座堂 · 考古\n'
        'https://www.koelner-dom.de/erleben/domgrabung\n'
        '年表  313  550  873  1360  1449  1945\n'
        '\n'
        'B    营造工坊 · 洗礼堂遗址\n'
        'https://www.koelner-dombauhuette.de/wissenswertes/baptisterium\n'
        '年表  550\n'
        '\n'
        'O    科隆主教座堂 · 旧堂的规模\n'
        'https://www.koelner-dom.de/kunstwerke/themenrundgang-der-alte-dom/pracht-und-groesse\n'
        '年表  873  1050\n'
        '\n'
        'F    科隆主教座堂 · 西立面图 F\n'
        'https://www.koelner-dom.de/kunstwerke/riss-f\n'
        '年表  1816  1876     专题  07  10\n'
        '\n'
        'Fx    科隆主教座堂 · 中世纪营造图展\n'
        'https://www.koelner-dom.de/aktuelles/aufgerissen-die-mittelalterlichen-baurisse-des-koelner-domes\n'
        '年表  1816     专题  07\n'
        '\n'
        'Q    科隆总教区 · 中世纪吊机\n'
        'https://www.erzbistum-koeln.de/news/Vor-150-Jahren-verschwand-ein-Koelner-Wahrzeichen-der-Baukran-auf-dem-Dom/\n'
        '年表  1449  1525  1816  1842  1848  1868     专题  06\n'
        '\n'
        'K    科隆主教座堂 · 圣彼得大钟\n'
        'https://www.koelner-dom.de/erleben/petersglocke\n'
        '年表  1918  1924     专题  11\n'
        '\n'
        'Ks    科隆主教座堂 · 钟组名录\n'
        'https://www.koelner-dom.de/erleben/domgelaeut\n'
        '年表  1449  1918  1924     专题  01  11\n'
        '\n'
        'Ki    科隆总教区 · 皇帝钟，第 53 至 55 页\n'
        'https://thema.erzbistum-koeln.de/glockenbuch/glockenbuecher/07_glockenbuch_koeln.pdf#page=53\n'
        '年表  1918  1924     专题  11\n'
        '\n'
        'W    德国天主教门户 · 战损与抢修\n'
        'https://katholisch.de/artikel/636-zwischen-truemmern\n'
        '年表  1943  1945  2005     专题  12  13\n'
        '\n'
        'U    联合国教科文组织 · 世界遗产 292\n'
        'https://whc.unesco.org/en/list/292/\n'
        '年表  1996  2004     专题  15\n'
        '\n'
        'U4    联合国教科文组织 · 景观保护\n'
        'https://whc.unesco.org/en/decisions/1079/\n'
        '年表  2004\n'
        '\n'
        'Su    科隆主教座堂 · 南横厅窗\n'
        'https://www.koelner-dom.de/kunstwerke/suedquerhausfenster\n'
        '年表  1855  2007     专题  14\n'
        '\n'
        'Y    营造工坊 · 2026 年报\n'
        'https://www.koelner-dombauhuette.de/aktuelles/detail/koelner-domblatt-2026-erschienen\n'
        '年表  2026     专题  15\n'
        '\n'
        'Sk    科隆主教座堂 · 珍宝馆\n'
        'https://www.koelner-dom.de/aktuelles/die-koelner-domschatzkammer-feiert-25-jaehriges-jubilaeum\n'
        '年表  1864     专题  05\n'
        '\n'
        'T    科隆主教座堂 · 三王圣龛\n'
        'https://www.koelner-dom.de/kunstwerke/dreikoenigenschrein\n'
        '年表  1230  1804  1973     专题  01  05\n'
        '\n'
        'T2    库拉迪格 · 朝圣与圣龛迁移\n'
        'https://www.kuladig.de/Objektansicht/Drucken/O-32620-20120123-3?pm=modellkommunen-rlp#page=3\n'
        '年表  1164  1796  1804  1864  1889  1948  1973  2004     专题  01  05\n'
        '\n'
        'T3    科隆主教座堂 · 三王纪念堂背墙\n'
        'https://www.koelner-dom.de/kunstwerke/rueckwand-des-dreikoenigenmausoleums\n'
        '年表  1690  1864  1889     专题  05\n'
        '\n'
        'T4    科隆城市资料 · 圣龛尺寸\n'
        'https://www.cityinfo-koeln.de/php/dreikoenigenschrein_im_koelner_dom%2C2915%2C717.html\n'
        '年表  1973\n'
        '\n'
        'G    科隆主教座堂 · 盖罗十字架\n'
        'https://www.koelner-dom.de/kunstwerke/gerokreuz\n'
        '年表  970  1690\n'
        '\n'
        'Ch    科隆主教座堂 · 木雕座席\n'
        'https://www.koelner-dom.de/kunstwerke/chorgestuehl\n'
        '年表  1322     专题  04\n'
        '\n'
        'Cf    科隆主教座堂 · 十四尊柱像\n'
        'https://www.koelner-dom.de/kunstwerke/chorpfeilerfiguren\n'
        '年表  1300  1322\n'
        '\n'
        'Ca    科隆主教座堂 · 高祭坛\n'
        'https://www.koelner-dom.de/kunstwerke/hochaltar\n'
        '年表  1322  1960\n'
        '\n'
        'V    科隆主教座堂 · 交叉部祭坛\n'
        'https://www.koelner-dom.de/kunstwerke/volksaltar\n'
        '年表  1960\n'
        '\n'
        'Or    主教座堂音乐处 · 中殿管风琴\n'
        'https://www.koelner-dommusik.de/orgeln/domorgeln/langhausorgel\n'
        '年表  1956  1998\n'
        '\n'
        'Z    光照工程记录 · 交叉塔之星\n'
        'https://www.on-light.de/home/news/article/weihnachtliche-botschaft-der-stern-von-bethlehem-auf-dem-koelner-dom.html\n'
        '年表  1860  1971     专题  09  16  18\n'
        '\n'
        'R    科隆城市导览 · 主要尺寸\n'
        'https://www.stadtgeschichten-stadtfuehrungen.koeln/koeln-wissen/342-koelner-dom-gigant-aus-stein\n'
        '专题  10\n'
        '\n'
        'WD    德语建筑综述 · 历史图像与尺寸\n'
        'https://de.wikipedia.org/wiki/K%C3%B6lner_Dom\n'
        '年表  1971\n'
        '\n'
        'Sp    营造工坊 · 吐水兽与石雕档案\n'
        'https://www.koelner-dombauhuette.de/php/bildlupe/index.php?id=141\n'
        '年表  1300  1876  2026     专题  03  15\n'
        '\n'
        'Cl    科隆主教座堂 · 南塔登临\n'
        'https://www.koelner-dom.de/besuchen/turmbesteigung\n'
        '专题  10\n'
        '\n'
        'Bs    波恩大学 · 战时保护柱像\n'
        'https://www.khi.uni-bonn.de/de/paul-clemen-museum/objekte-des-monats/objekt-des-monats-dezember\n'
        '年表  1939\n'
        '\n'
        'Sw    战时德国彩玻璃保护 · Vidimus\n'
        'https://www.vidimus.org/issue-146/stained-glass-germany-wwii/\n'
        '年表  1939\n'
        '\n'
        'C    座堂参议会 · 工坊历史年表\n'
        'https://www.koelner-dom.de/downloads/daten-zur-dombauhuette.pdf\n'
        '年表  1248  1525  1796  1824  1842  1848  1863  1876  1880  1906  1939  1945  1948  1956  1996\n'
        '\n'
        'L    营造工坊 · 隔墙与壁画\n'
        'https://www.koelner-dombauhuette.de/wissenswertes/wandmalerei-chortrennmauer\n'
        '年表  1322  1863     专题  08\n'
        '\n'
        'Y2    营造工坊 · 现行修护工程\n'
        'https://www.koelner-dombauhuette.de/planung-bauerhalt/aktuelle-arbeiten\n'
        '年表  1855  2007  2026     专题  03  14  15\n'
        '\n'
        'Y3    营造工坊 · 重建二百周年\n'
        'https://www.koelner-dombauhuette.de/aktuelles/detail/200-jahre-wiederbegruendung-der-koelner-dombauhuette\n'
        '年表  1824     专题  02\n'
        '\n'
        'J1    科隆主教座堂 · 1266 年特许状\n'
        'https://www.koelner-dom.de/kunstwerke/der-dom-und-die-juden/judenprivileg\n'
        '年表  1265     专题  04\n'
        '\n'
        'J2    科隆主教座堂 · 木雕中的反犹图像\n'
        'https://www.koelner-dom.de/kunstwerke/der-dom-und-die-juden/chorgestuehl\n'
        '专题  04\n'
        '\n'
        'P1    德国史文献与图像 · 1880 年庆典\n'
        'https://germanhistorydocs.org/de/reichsgruendung-bismarcks-deutschland-1866-1890/theodor-fontane-zum-koelner-domfest-15-oktober-1880.pdf#page=1\n'
        '年表  1880\n'
        '\n'
        'P2    莱茵地区历史门户 · 市民建堂协会\n'
        'https://www.rheinische-geschichte.lvr.de/Epochen-und-Themen/Themen/der-koelner-zentral-dombauverein-im-19.-jahrhundert/DE-2086/lido/65cb4027dd9c26.97613871\n'
        '年表  1842\n'
        '\n'
        'W2    座堂电台 · 前总建筑师谈补砖\n'
        'https://www.domradio.de/artikel/ehemalige-dombaumeisterin-ueber-den-koelner-dom-als-friedens-symbol\n'
        '年表  1943  2005     专题  13\n'
        '\n'
        'Pe    科隆主教座堂 · 彼得门\n'
        'https://www.koelner-dom.de/kunstwerke/petersportal\n'
        '年表  1380     专题  01\n'
        '\n'
        'Mo    科隆主教座堂 · 马赛克地坪\n'
        'https://www.koelner-dom.de/kunstwerke/fussbodenmosaik\n'
        '年表  1906\n'
        '\n'
        'T5    莱茵地区历史门户 · 东方三王\n'
        'https://www.rheinische-geschichte.lvr.de/Persoenlichkeiten/drei-koenige-/DE-2086/lido/57c697b3d2b761.11135223\n'
        '年表  1164  1230\n'
        '\n'
        'Z2    座堂电台 · 总建筑师解读交叉塔\n'
        'https://www.domradio.de/artikel/ein-symbol-fuer-das-was-menschen-gemeinsam-schaffen-koennen-dombaumeister-fuessenich\n'
        '年表  1860  1971     专题  09  18\n'
        '\n'
        'W3    营造工坊 · 韦雷斯与战后复建\n'
        'https://www.koelner-dombauhuette.de/wissenswertes/biographien/biographie-willy-weyres\n'
        '年表  1945  1948  1956  1971     专题  12\n'
        '\n'
        'W4    克莱斯管风琴厂 · 1948 年的临时顶与隔墙\n'
        'https://klais.de/m.php?sid=111\n'
        '年表  1943  1948  1956  1998     专题  12\n'
        '\n'
        'W5    历史照片说明 · 受损的北横厅拱顶\n'
        'https://www.deutsche-staedte.de/koeln/domgeschichte.php?start=50667Koeln\n'
        '年表  1943     专题  12\n'
        '\n'
        'W6    营造工坊 · 战后档案目录，第 83 页\n'
        'https://www.koelner-dombauhuette.de/fileadmin/user_upload/2Findbuch_DBA_nach_1945.pdf#page=83\n'
        '年表  1948     专题  12\n'
        '\n'
        'Da    科隆总教区 · 主保圣人及正式堂名\n'
        'https://www.erzbistum-koeln.de/presse_und_medien/magazin/feste-kirchenjahr/Peter-und-Paul-Das-Hochfest-fuer-die-Apostelfuersten-Petrus-und-Paulus/\n'
        '专题  01\n'
        '\n'
        'Ma    营造工坊 · 历任总建筑师与职掌\n'
        'https://www.koelner-dombauhuette.de/wissenswertes/biographien\n'
        '专题  02  08\n'
        '\n'
        'Ge    营造工坊 · 首任总匠格哈德\n'
        'https://www.koelner-dombauhuette.de/wissenswertes/biographie-gerhard\n'
        '专题  02\n'
        '\n'
        'St    营造工坊 · 采石场和历代石材\n'
        'https://www.koelner-dombauhuette.de/bauerhalt/gewerke/stein\n'
        '专题  03\n'
        '\n'
        'Ns    座堂电台 · 彼得·菲瑟尼希谈战争痕迹\n'
        'https://www.domradio.de/artikel/dombaumeister-findet-immer-noch-kriegsschaeden-am-koelner-dom\n'
        '专题  13\n'
        '\n'
        'V2    教廷 · 2005 年 8 月 18 日科隆之行\n'
        'https://www.vatican.va/content/benedict-xvi/de/speeches/2005/august/documents/hf_ben-xvi_spe_20050818_cologne-cathedral.html\n'
        '专题  01\n'
        '\n'
        'V3    教廷 · 座堂参议长致辞与朝圣\n'
        'https://www.vatican.va/gmg/documents/gmg_2005_20050818_omaggio-prevosto_ge.html\n'
        '专题  01\n'
        '\n'
        'U5    联合国教科文组织 · 营造工坊技艺\n'
        'https://ich.unesco.org/en/RL/cathedral-workshops-01558\n'
        '专题  15\n'
        '\n'
        'U6    营造工坊 · 欧洲五国联合申报\n'
        'https://www.koelner-dombauhuette.de/aktuelles/detail/bauhuetten\n'
        '专题  15\n'
        '\n'
        'Kl    座堂参议会 · 克拉拉钟回到交叉塔\n'
        'https://www.koelner-dom.de/uploads/PM_Generalueberholte_Klaraglocke_im_Vierungsturm_des_Koelner_Domes_aufgehaengt_073ef56121.pdf#page=1\n'
        '专题  11  18\n'
        '\n'
        'Kb    座堂参议会 · 圣彼得钟百年纪念册，第 7–10 页\n'
        'https://www.koelner-dom.de/uploads/EGT_Glockenkonzert_845aa6c1b2.pdf#page=7\n'
        '年表  1924     专题  18\n'
        '\n'
        'Ri    座堂电台 · 屋架与 1883 年换架\n'
        'https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt\n'
        '年表  1860  1880     专题  17\n'
        '\n'
        'Rt    座堂电台 · 交叉塔与 1860 年施工进程\n'
        'https://www.domradio.de/ort/vierungsturm-des-koelner-doms\n'
        '年表  1860     专题  17  18\n'
        '\n'
        'Rm    营造工坊 · 石材中的铁与屋面铅板\n'
        'https://www.koelner-dombauhuette.de/bauerhalt/gewerke/metall\n'
        '专题  17\n'
        '\n'
        'Rw    营造工坊 · 木材与十九世纪初的修护\n'
        'https://www.koelner-dombauhuette.de/bauerhalt/holz\n'
        '专题  16  17\n'
        '\n'
        'Rv    交叉塔综述 · 历代脊塔、梯与塔架\n'
        'https://de.wikipedia.org/wiki/Vierungsturm_des_K%C3%B6lner_Domes\n'
        '年表  1971     专题  16  18\n'
        '\n'
        'V40    福伊格特尔 · 1862 年图版 40，外观\n'
        'https://commons.wikimedia.org/wiki/File:Cologne_Cathedral,_Crossing_Tower,_with_details,_1860.jpg\n'
        '专题  18\n'
        '\n'
        'V41    福伊格特尔 · 1862 年图版 41，下部剖面\n'
        'https://commons.wikimedia.org/wiki/File:Cologne_Cathedral,_Crossing_Tower,_cutaway_drawing_of_base_with_details_of_frame,_1860.png\n'
        '专题  18\n'
        '\n'
        'V41b    福伊格特尔 · 八角底座与拉环平面\n'
        'https://commons.wikimedia.org/wiki/File:Cologne_Cathedral,_Crossing_Tower,_ground_frame_with_stabilization_ring,_1860.jpg\n'
        '专题  18\n'
        '\n'
        'V42    福伊格特尔 · 1862 年图版 42，塔冠铁架\n'
        'https://commons.wikimedia.org/wiki/File:Cologne_Cathedral,_Crossing_Tower,_cutaway_drawing_of_tip_with_details_of_frame,_1860.jpg\n'
        '专题  18\n'
        '\n'
        'Ve    Fritz Jörn · 交叉塔廊上的天使\n'
        'https://commons.wikimedia.org/wiki/File:EngelVierungsturmDomKoeln.jpg\n'
        '年表  1971     专题  18\n'
        '\n'
        'Ve2    Fritz Jörn · 翼片、衣褶与光环近照\n'
        'https://commons.wikimedia.org/wiki/File:EngelVierungsturmDomKoeln_(Detail).jpg\n'
        '年表  1971     专题  18\n'
        '\n'
        'Vc    CEphoto, Uwe Aranas · 交叉塔全景\n'
        'https://commons.wikimedia.org/wiki/File:Cologne_Germany_Ridge-turret-of-Cologne-Cathedral-01.jpg\n'
        '年表  1971     专题  18\n'
        ))
    textblock('11  几何原理与重建.txt', (
        '建筑几何、材质与修改\n'
        '\n'
        '参数中的长度使用米。几何以图解和视觉还原为目标，未逐石测绘，亦未作承载验证。\n'
        '\n'
        '\n'
        '01    基准和模数    地坪以上的柱网如何定位\n'
        '\n'
        'X 轴向东，Y 轴向北。西立面外缘设为 X = 0，室内地坪设为 Z = 0。交叉部中心在 (79.20, 0) 米。长堂柱列使用 Y = ±7.40、±15.45、±23.025 米三道控制线。塔心设在 (15.08, ±15.92) 米。\n'
        'XC 存放西向东的柱网位置。先让相邻两条轴线共用一个边界点，再用它们之间的净距生成拱券和窗。七个放射小堂转为极坐标放样。一个小堂转动时，柱、拱脚、窗和屋面一起跟随。\n'
        '这些数值是公开尺寸约束下的模型定位参数。移动某条轴线后，检查邻跨尺寸、转角、临时屋顶和历史场景中的旧构件。仅改 XC 列表不会同步更新所有历史细节。\n'
        '\n'
        'XC    M    B    W    X    TX    TY    capplan()    body()\n'
        '\n'
        '\n'
        '02    双圆心尖拱    由开间和拱高确定轮廓\n'
        '\n'
        '设拱口半宽为 a，起拱线至拱顶的高差为 h。左半拱圆心落在起拱线上，距左拱脚 R。拱顶也在圆上，因此 R² = (R − a)² + h²。整理得 R = (a² + h²) / (2a)。\n'
        '示例取 a = 3 米，h = 5 米，得到 R = 17/3 米。相对中线的两个圆心在 ±8/3 米。先画半边再镜像，删除重复的顶点。各道线脚保留圆心，改变半径，让套在一起的门券沿曲线保持等距。\n'
        '在 arch() 调 n 可改变弧段取样数。增加 n 后，先看彼得门的斜视轮廓，再查花窗和拱肩的接合。它们需要共用起拱线和内轮廓。\n'
        '\n'
        'arch()    archpt()    apath()    mold()    tracery()    archivolt()\n'
        '\n'
        '\n'
        '03    肋架与曲面    从一条边肋走到拱心\n'
        '\n'
        '先取每跨凸多边形和拱心投影。分割每条边，用半边上的点与对角肋上对应的点构成一列曲面。两片相邻的拱壳共享同一条肋的几何轨迹。\n'
        '高区目标标高为 43.35 米，低区为 19.80 米。代码用 √[u(1 + k − ku)] 控制由拱脚上升至拱心的曲率。边拱的 k 取决于跨度和起拱线，对角线另取 0.872。参数 u 从 0 变到 1。\n'
        '肋条另行扫掠，顶部设拱心石。改变拱高后，同时检查高窗上缘、屋架底弦和飞拱落点。这里重建形状，没有求解荷载、推力线或节点承载力。\n'
        '\n'
        'vault()    rectbay()    square()    chevet_joint()    sweep()\n'
        '\n'
        '\n'
        '04    八角塔冠    让花轮跟着肋条收窄\n'
        '\n'
        '在 Z = 97.25 至 149.22 米之间，八角形内切半径从 7.43 米线性减至 0.773 米。外接半径等于内切半径除以 cos(π/8)。八条主肋取外接半径，各面窗花从内切半径推算可用宽度。\n'
        '竖向的每个区段分别扫出石芯、圆角小肋和卷叶。旋转 45° 形成下一个扇区。要检验镂空，选 E1 仰望石冠，再切到 A5，从外侧看花轮之间的天空。\n'
        '两塔上方的十字花共享一份网格。要改高度差，移顶座的安放位置即可。若编辑器里直接改网格，所有关联实例都会改变。\n'
        '\n'
        'HELMB    HELMT    HR    helmrad()    helmrib()    helmface()    capstone()\n'
        '\n'
        '\n'
        '05    材质与摄影    在风化表面读出石缝\n'
        '\n'
        '石材节点从几何位置读取不同尺度的噪声。低频层控制大块色差，中频层加入石粒，凹凸层刻画砂眼和灰缝。沿高度拉长的噪声表示冲刷和积垢。移动构造分组时，世界坐标纹理会重新取样。\n'
        '程序把五套新绘玻璃图案存入工程。它们包括人物、菱格、方格、轮花与高窗组合。方格窗只重建构图逻辑和光色。调节点前先复制材质，避免同时改变其他场景。\n'
        '工作台用较亮的实体色预览。按 F12 看 Cycles 图像，石材、金属和彩窗会参与着色。暗部有分期控制的摄影补光。05 是独立夜景，10 使用专门的分期色，均不能据此测算现场照度。\n'
        '\n'
        'stone()    glass_atlas()    glass()    fill_lights()    illumination()    blue_hour()\n'
        '\n'
        '\n'
        '06    可见性与复制    一套构件怎样讲两条时间线\n'
        '\n'
        '每件历史物体有一个或多个起止年区间，起年计入，止年退出。相邻年代标记相隔 96 帧，主要构件在到达标记前错开就位。输入标记帧查看完整状态。帧之间的过渡仅供观察。\n'
        '装配场景只取今日模型，按工序再排序。相邻完工标记相隔 72 帧。08 与 09 使用独立的摄影机和物体显隐关键帧，镜头指向、曝光与环境也已存入工程。\n'
        '03 和 04 将世界剖面转换到局部坐标，在相交网格上切开并尽量填补切口。未切中的保留部分仍可共享网格。改动后需要重新生成剖面。\n'
        '\n'
        'key_history()    assembly_key()    timeline_adjust()    kino_film()    section_me()\n'
        '\n'
        '\n'
        '07    编辑与重建    先小改，再从空白会话生成\n'
        '\n'
        '想只改一扇窗，先另存工程，选择它，在物体数据属性点网格名旁的用户数，把这份网格设为单用户。需要让相同窗同步变化时保留关联。场景 01 与 07 使用同一批物体。\n'
        '在独立的 Blender 后台进程中运行随附脚本。使用空白启动文件，设置不同的输出名。脚本会清空该后台会话。默认拒绝覆盖同名文件，命令行路径含空格时要加双引号。\n'
        '运行结束后核对南北塔顶、平面与纵剖的切面，再查第 2397 至 2398 帧的临时墙和第 3361 帧的北横厅。几何改变可能要求重调特写相机和局部照明。\n'
        '\n'
        '--out    --stats    --no-copy\n'
        '\n'
        '\n'
        '重新生成工程\n'
        '\n'
        '在放有 Koelner_Dom.py 的目录里，用命令行执行下列一条命令。\n'
        'blender -b --factory-startup -t 12 --python-exit-code 1 -P Koelner_Dom.py -- --out rebuilt.blend --stats rebuilt.json\n'
        '\n'
        'macOS 默认安装位置可用\n'
        '"/Applications/Blender.app/Contents/MacOS/Blender" -b --factory-startup -t 12 --python-exit-code 1 -P Koelner_Dom.py -- --out rebuilt.blend --stats rebuilt.json\n'
        '\n'
        'Blender 5.2 LTS 实测。脚本使用 Blender 自带的 bpy、bmesh、mathutils 和 NumPy。无需联网、插件或外部纹理。\n'
        '--stats 写出 JSON 统计。--no-copy 仅生成历史几何与年代关键帧，省略完整工程中的其余场景、分镜、工作区设置与文本。\n'
        '默认生成全部 14 个场景。仅在确认可以覆盖已有文件时才使用 --force。\n'
        ))
    atlas_library()

def atlas_library():
    ps,ex=SCENES[10:12]
    rows=['分期与构造分解    /    场景 10 与 11','',
        '10    分期着色    ·    默认 P1 看全景。P2 为南立面，P3 为东南俯视，P4 为中殿高拱。',
        '第 1 帧使用物件首次出现的时间，第 97 帧改按最后一次进入的时间。两帧都是同一套今日构件。',
        '对象跨期迁回或经历修复后重新加入时，两种日期会不同。表中数字是物体实例数，不能折算为原石保存率。',
        '一个对象可包含多个部件，钟、座席和后加设施也计入，广场和行人未计入。','',
        '色组    首次与最近一次进入的物体数']
    total=[0,0]
    for j,item in enumerate(AGE_LEGEND):
        cs=[sum(o.type=='MESH' and o.get(k)==phase_label(j) for o in ps.objects) for k in ['分期 001','分期 097']]
        rows.append('   '.join([item[1],item[2],'#'+item[3].upper(),str(cs[0]),'/',str(cs[1])]))
        for u in (0,1):total[u]+=cs[u]
    rows+=['合计    %s    /    %s'%tuple(total),'','',
        '11    构造分解    ·    依次查看 1、43、93、139、183 与 239 帧，至 301 帧保持完全展开，481 帧复位。',
        'X1 至 X4 为总览。X5 只拍屋架与高拱。拉开距离用于展示层次，不代表施工顺序与真实移动路径。',
        '在大纲视图中搜索“构造 · ”。选择父级空物体编辑位置关键帧，即可移动整组。',
        '以下偏移按向东 X、向北 Y、垂直 Z 的顺序列出，单位米。','']
    groupcounts=Counter(o.parent for o in ex.objects if o.type=='MESH')
    for i,ob in enumerate(sorted(groupcounts,key=lambda x:x.name)):
        off=', '.join('%g'%v for v in ob['分离量 · 米'])
        rows.append('%02d    %s    %d 件    (%s)'%(i+1,ob.name[5:],groupcounts[ob],off))
    textblock('10  分期与构造分解.txt',chr(10).join(rows))

# Native Blender navigation and reproducibility; no handlers, drivers or auto-executed scripts.
def textblock(name,value):
    tx=bpy.data.texts.new(name)
    tx.write(value.strip()+'\n')
    tx.cursor_set(0,character=0)
    tx.use_module=False
    return tx
def preset(sh):
    sh.type='SOLID';sh.light='STUDIO';sh.studio_light='outdoor.sl'
    sh.color_type='MATERIAL';sh.use_world_space_lighting=False
    sh.show_cavity=True;sh.cavity_type='SCREEN'
    sh.curvature_ridge_factor=1.117;sh.curvature_valley_factor=1.366
    sh.background_type='VIEWPORT';sh.background_color=(.457,.512,.576)
    sh.show_shadows=True;sh.shadow_intensity=.347
    sh.show_specular_highlight=True;sh.show_object_outline=False
def add_guide():
    desc={
        '00':'今日全貌。日光场景移除了工坊脚手架，供观察石作与单独编辑。',
        '01':'营建史。由西南方向看体量的变化，48 个年代标记，帧距为 96。',
        '02':'分步装配。当代成品依 26 个建模步骤依次就位，帧距为 72。',
        '03':'纵剖。沿 Y = 0.2073 m 纵切，保留北半部，赭金色表示切面。',
        '04':'平面。沿 Z = 3.4512 m 剖切，正东向右，正北向上。',
        '05':'蓝调时刻。建筑照明的独立表现方案。',
        '06':'西立面图 F。第 1 帧看北塔图，第 73 帧起看两片并列。墨线和纸缝为新绘。',
        '07':'历史特写。与 01 同步的年代索引。场景内的相机跟随标记自动切换。',
        '08':'营建史影片的原生镜头。55 个片段，6,120 帧，4 分 15 秒。详见 05 号文本。',
        '09':'装配影片的原生镜头。28 个片段，2,688 帧，1 分 52 秒。含辅助放样线。',
        '10':'分期着色。第 1 帧按每件物体首次进入模型的年代，第 97 帧改按最近一次进入的年代。',
        '11':'构造分解。1 帧完整，239 至 301 帧拉开，481 帧复位。X1 至 X5 五个角度。',
        '12':'横向剖切。第 1、97、193 帧分别看中殿、横厅与西塔。289 帧看钟室，385 帧看石螺梯。',
        '13':'旧脊塔、屋架与交叉塔。1 至 145 帧看脊塔三代，217 至 361 帧看唱诗班换架，433 帧起拆读塔身。每 72 帧换图。'}
    for sc in SCENES:
        key=sc.name[:2]
        sc['阅读提示']=desc[key]
        sc['单位与朝向']='米。东为 +X，北为 +Y，教堂地坪 Z = 0。' if key not in ('06','08') else '图纸横置于桌面，塔尖朝向 +Y。建筑以米为单位，向东为 +X。'
        sc.render.image_settings.compression=30
        sc.sync_mode='FRAME_DROP' if key in ('08','09') else 'NONE'
        sc.render.use_persistent_data=False
    # Lift only the viewport swatches, independent of the physically shaded Cycles materials.
    for m in bpy.data.materials:
        d=m.diffuse_color
        if any(x in m.name for x in ['烟黑墙','斑驳粗','受雨棱','积垢与基脚','石灰岩 · 切面']):
            d[:3]=[.12+c*1.69 for c in d[:3]]
        if '铅板' in m.name:d[:3]=[.168,.227,.291]
        if '玻璃' in m.name:d[:3]=[.058,.102,.164]
    for sc in SCENES:
        ground=next((o for o in sc.objects if '摄影地面' in o.name),None)
        if ground:
            sc.view_layers[0].update()
            for o in sc.objects:
                if '摄影地面' in o.name:o.hide_set(True,view_layer=sc.view_layers[0])
        preset(sc.display.shading)
        sc.display.render_aa='8'
    if opts.no_copy:return
    introduction="""科隆大教堂    /    KÖLNER DOM
营建史、分步建模与建筑剖切     ·     Blender 5.2 LTS

从顶部场景菜单选择编号。工程已经内置网格、材质与彩窗图像，可直接播放。
需要观察年代变化时切换到 01 或 07，时间轴的当前帧框可直接填入下方示例。
指针移到时间轴后按 Home 显示全部关键帧。播放按钮从当前帧开始，起点为 1。
默认实体视图用了较亮的材质预览色。彩玻璃、石色风化、夜景灯光以 Cycles 渲染为准。
影棚地面默认在视口隐藏，渲染时生效。相机视图以外也可自由旋转。要看坐标轴和选中状态，请打开视图叠加层。
小像和石雕很多，首次切换可能需要等几秒。静看时可直接定位标记。

""" + '\n'.join(n+'    '+desc[n] for n in sorted(desc))+"""

可直接查看的对照
""" + '\n'.join('%4d 年    第 %4d 帧    %s'%(y,frame(y),dict(DATES)[y]) for y in [1248,1322,1525,1848,1860,1880,1939,1943,1945,1956,2007,2026])+"""

选择物件，在自定义属性中查看图层路径、年代和装配工序。年代取起年，止年起退出。
01 与 07 共用集合。00、02、03、04、05、08、09、10、11、12、13 中未切断的构件共用几何数据，但各有独立物体。
编辑网格前若要保留其他场景，可在物体数据属性中把网格复制为单用户。
剪切场景是定版网格。构件修改后需重建剖面才能得到新的切口。
A 组为建筑，B 组为陈设，E 组为登塔与吐水兽。各机位取景说明见 03 号文本。

比例依据公开尺寸、平面与照片。早期遗址、工地、临时设施和战损位置为阶段性推演。
石像、吐水兽、地坪与彩玻璃图案为独立造型。场地用于表示尺度，附楼省略了部分内部结构。
日期之间压缩了实际年距。物件的出现与撤换，表示选定的历史状态与位置。
装配顺序服务模型编辑和结构讲解。工程未作结构计算，不适合作施工或精密测绘依据。
08 和 09 包含两部影片的原生镜头、曝光与显隐动画。中文字幕和音乐在随附 MP4 中。
在 Blender 中按数字键盘 0 进入相机。影片场景按 24 帧/秒播放，预览时可跳帧。
场景 09 第 183 帧看总长、横厅宽度和十米网格。场景 11 的位移由 35 个空物体驱动。
场景 12 的 T1 至 T3 均向东望，T4 与 T5 向北望。剖切范围可在物件属性中查到。
场景 13 的 R01 至 R18 分组显示同一模型的历代形制，1153 帧看天使，1225 帧看星。
石料、彩窗与摄影照明是为观察建筑设计的表现方案。史料和建模说明可在工程内直接阅读。
在 Scripting 工作区的文本编辑器左上方切换文本，所有场景都无需开启自动运行脚本。
06    六章营建史与 48 个年代的观察指引
07    逐步制作、核对方法及源程序函数
08    十八篇专题、历任总建筑师与十二口钟
09    资料索引与原始链接
10    分期颜色、构造分解与组别
11    几何原理、改模、灯光、重建方法

若需重新生成，从新建的后台会话运行随附的 Koelner_Dom.py。
脚本含有清空启动数据的操作，已设置后台保护和目标文件覆盖保护。
"""
    guide=textblock('00  从这里开始.txt',introduction)
    textblock('01  历史年表.txt','01 营建史   ·   07 历史特写\n按节点索引定位，时间间隔不等长。\n\n'+'\n'.join(
        '%02d     %4d 年     第 %4d 帧     %s'%(j+1,y,frame(y),msg) for j,(y,msg) in enumerate(DATES)))
    textblock('02  装配与构件.txt','02 分步装配   以每一阶段已完成的标记为准\n\n'+'\n'.join(
        '%02d     第 %4d 帧     %-12s   新增 %d 个网格物体'%(j+1,astep(j),msg,sum(o.get('装配序号')==j+1 for o in SCENES[2].objects)) for j,msg in enumerate(BUILD_NAMES)))
    textblock('03  摄影机.txt','在各场景的场景属性中可选择摄影机。07 已按年代绑定机位。\n'+'\n'.join(
        '\n'+sc.name+'\n'+'\n'.join('  '+o.name for o in sorted(sc.objects,key=lambda o:o.name) if o.type=='CAMERA')
        for sc in SCENES if sc.name[:2] in ('00','03','04','05','06','10','11','12','13'))+'\n\n01    H0  营建总览\n01    K1  1939 至 1956 北望对照，K2  1943 横拱，K3  1948 临时顶\n01    K4  回望隔墙，K5  轴线小堂，K6  隔墙壁画（推演）\n02    B0  装配总览\n07    J 加年份为特写，H0 表示全貌')
    textblock('04  Koelner_Dom.py',Path(__file__).read_text(encoding='utf-8'))
    textblock('05  影片分镜.txt',kino_text())
    reading_library()
    # Camera view in Layout. Workbench is fast to navigate without precompiling shader graphs.
    c=SCENES[0].camera
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='TEXT_EDITOR':
                s=area.spaces.active;s.text=guide;s.show_line_numbers=False;s.show_word_wrap=True
            if area.type!='VIEW_3D':continue
            s=area.spaces.active
            s.clip_start=.055;s.clip_end=5200.
            if not screen.name.startswith(('Layout','Modeling')):continue
            preset(s.shading)
            s.overlay.show_overlays=False
            s.show_region_ui=False
            s.use_local_camera=False;s.camera=c
            r=s.region_3d
            r.view_location=(66.38,0,63.28)
            r.view_rotation=c.rotation_euler.to_quaternion()
            r.view_distance=238.4;r.view_perspective='CAMERA' if screen.name.startswith('Layout') else 'PERSP'
            r.view_camera_zoom=-9.12
            r.view_camera_offset=(0,0)
    bpy.context.view_layer.objects.active=None
def record():
    if not opts.stats:return
    target=Path(opts.stats).expanduser().resolve()
    if target==OUT or target==Path(__file__).resolve() or target.exists() and not opts.force:
        raise ValueError('记录文件已存在或路径冲突，请指定新的 --stats 路径。')
    target.parent.mkdir(parents=True,exist_ok=True)
    rec={'version':bpy.app.version_string,'scenes':[],'years':[],'assembly':[],'components':[],
         'packed_images':sorted(im.name for im in bpy.data.images if im.packed_file),
         'materials':len(bpy.data.materials),'data_meshes':len(bpy.data.meshes),
         'data_polygons':sum(len(me.polygons) for me in bpy.data.meshes)}
    for sc in SCENES:
        obs=[o for o in sc.objects if o.type=='MESH']
        meshes=set(o.data for o in obs)
        rec['scenes'].append(dict(name=sc.name,objects=len(sc.objects),mesh_objects=len(obs),
          unique_meshes=len(meshes),unique_polys=sum(len(me.polygons) for me in meshes),
          all_polys=sum(len(o.data.polygons) for o in obs),lights=sum(o.type=='LIGHT' for o in sc.objects),
          camera=sc.camera.name,cameras=sorted([o.name for o in sc.objects if o.type=='CAMERA']),
          markers=len(sc.timeline_markers),first=sc.frame_start,last=sc.frame_end))
    for y,n in DATES:
        obs=[o for o,life,_,_ in PARTS if state_visible(life,y)]
        rec['years'].append(dict(year=y,label=n,frame=frame(y),objects=len(obs),polys=sum(len(o.data.polygons) for o in obs)))
    if not opts.no_copy:
        for j,msg in enumerate(BUILD_NAMES):
            obs=[o for o in SCENES[2].objects if o.get('装配序号')==j+1]
            rec['assembly'].append(dict(step=j+1,name=msg,frame=astep(j),objects=len(obs),polys=sum(len(o.data.polygons) for o in obs)))
    for o,life,st,sq in PARTS:
        idx=assembly_key(o,st) if is_today(o,life) else None
        rec['components'].append(dict(name=o.name,mesh=o.data.name,group=o['图层'],periods=life,
           phase=idx+1 if idx!=None else None,step=BUILD_NAMES[idx] if idx!=None else '',
           origin=[round(float(v),5) for v in o.location],faces=len(o.data.polygons)))
    target.write_text(json.dumps(rec,ensure_ascii=False,indent=1),encoding='utf-8')
    log('Report',target)
materials()
site()
west()
enrich()
ascent()
body()
waterspouts()
flyers()
transepts()
roofs()
crossing()
olds()
works()
magi()
sanctuary()
nave_furniture()
milestones()
fill_lights()
illumination();cameras()
key_history()
SCENES=scene_build()
if not opts.no_copy:SCENES.extend([kino_film(),kino_film(True),phase_scene(),exploded_scene(),transverse_study(),tower_study()])
add_guide()
record()
save()
