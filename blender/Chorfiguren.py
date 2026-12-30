# -*- coding: utf-8 -*-
"""Chorpfeilerfiguren | 科隆大教堂 · 十四尊柱像与十二位乐师
独立的程序雕塑与复原研究。模型以米为单位。请在 Blender 5.2 后台运行。
使用方法见随附说明。 --base 为可选的 Koelner_Dom.blend 主工程。
未输入主工程时，仅建立陈列与工序场景。脚本不向输入文件写入任何内容。
"""
from pathlib import Path
import bpy, numpy as np, math, argparse, json, time, os, sys
from contextlib import contextmanager
from math import sin,cos,pi,tau,atan2,sqrt,hypot,asin,exp,floor,radians as rad,degrees
from mathutils import Matrix, Vector, Euler
from mathutils.geometry import tessellate_polygon
T0=time.perf_counter()
def log(*args):print('FIG %7.2fs'%(time.perf_counter()-T0),*args,flush=True)
A=argparse.ArgumentParser(description=__doc__)
A.add_argument('--out',default='')
A.add_argument('--base',default='')
A.add_argument('--force',action='store_true')
A.add_argument('--pieces',default='all')
A.add_argument('--preview',default='')
A.add_argument('--views',default='bust')
A.add_argument('--size',type=int,default=880)
A.add_argument('--samples',type=int,default=10)
A.add_argument('--metal',action='store_true')
A.add_argument('--body',action='store_true')
A.add_argument('--stats',default='')
A.add_argument('--fast',action='store_true')
A.add_argument('--yaw',type=float,default=0)
opt=A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background:raise RuntimeError('请从空白后台会话启动脚本。')
if not opt.out and not opt.preview:opt.out=str(Path(__file__).with_suffix('.blend'))
if opt.out:
    out=Path(opt.out).expanduser().resolve()
    if out.suffix.lower()!='.blend':raise ValueError('输出工程需使用 .blend 后缀。')
    if opt.base and out==Path(opt.base).expanduser().resolve():raise ValueError('请输入新的文件名。')
    if out.exists() and not opt.force:raise FileExistsError('若要替换旧的输出工程，请加 --force，或另选文件名。')
    out.parent.mkdir(parents=True,exist_ok=True)
if opt.base and not Path(opt.base).expanduser().is_file():raise FileNotFoundError('未找到主工程。')
pieces=list(range(14)) if opt.pieces=='all' else sorted(set(int(x)for x in opt.pieces.split(',')))
if not pieces or min(pieces)<0 or max(pieces)>13:raise ValueError('柱像编号为 00 至 13。')
if not opt.preview and (opt.body or len(pieces)<14):
    raise ValueError('--body 和 --pieces 用于单件 --preview。输出工程需完整建立 14 尊。')
if opt.preview and opt.out:raise ValueError('--preview 与 --out 请分开执行。')
if opt.base and opt.preview:raise ValueError('单件预览不需要 --base。')
if opt.stats:
    dest=Path(opt.stats).expanduser().resolve()
    if dest.suffix.lower()!='.json' or dest==Path(__file__).resolve() or dest.exists() and not opt.force:
        raise ValueError('请指定可用的 .json 统计路径。已有输出需加 --force。')
    dest.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
CURRENT={}
if opt.base:
    bpy.ops.wm.open_mainfile(filepath=str(Path(opt.base).expanduser().resolve()),load_ui=False,use_scripts=False)
    CURRENT={int(s.name[:2]):s for s in bpy.data.scenes if s.name[:2].isdigit()}
    if set(CURRENT)!=set(range(14)) or not all(('柱像 · %02d'%j) in CURRENT[1].objects for j in range(14)):
        raise ValueError('请指定随附的 14 场景 Koelner_Dom.blend。')

bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
S=bpy.data.scenes.new('陈列') if CURRENT else bpy.context.scene;S.name='14   近观  ·  Chorpfeilerfiguren'
S.unit_settings.system='METRIC';S.unit_settings.scale_length=1
SIG=(-1,1);Z=(0,0,1)
def sat(t,a=0.,b=1.):return max(a,min(b,t))
def mix(a,b,t):return a*(1-t)+b*t
def ease(x):
    x=sat(x);return x*x*(3-2*x)
def gauss(t):return exp(-t*t)
def lerp(a,b,t):return tuple(mix(x,y,t) for x,y in zip(a,b))
def normal(a):
    d=math.hypot(*a)
    return tuple(x/max(d,1e-9) for x in a)
def circle(n,a=0):
    return ((sin(a+tau*j/n),-cos(a+tau*j/n)) for j in range(n))
def fr(n):return (i/n for i in range(n+1))
def curve(v,steps=5):
    """通过型三次样条。支点可带宽度、颜色和其他随参数变化的值。"""
    v=np.array(v,np.float64)
    a=np.concatenate([2*v[:1]-v[1:2],v,2*v[-1:]-v[-2:-1]])
    c=np.asarray([a[:-3],a[1:-2],a[2:-1],a[3:]])
    t=np.arange(steps,dtype=np.float64)/steps
    q=np.asarray([-t**3+2*t**2-t,3*t**3-5*t**2+2,-3*t**3+4*t**2+t,t**3-t**2])*.5
    out=np.einsum('ti,tjk->jik',q,c)
    return np.concatenate([out.reshape((-1,v.shape[1])),v[-1:]]).tolist()
def profile(p,t):
    """分段三次 Hermite，第一列为单调参数。"""
    if t<=p[0][0]:return p[0][1:]
    if t>=p[-1][0]:return p[-1][1:]
    i=next(k for k in range(len(p)-1)if p[k+1][0]>t)
    a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
    s=c[0]-b[0];w=(t-b[0])/s
    u=(w**3-2*w*w+w)*s/(c[0]-a[0])
    v=(w**3-w*w)*s/(d[0]-b[0])
    return tuple(mix(y,z,ease(w))+(z-x)*u+(f-y)*v for x,y,z,f in zip(a[1:],b[1:],c[1:],d[1:]))
def sz3(s):return (s,s,s) if isinstance(s,(float,int))else s
def tr3(x=0,y=0,z=0,rx=0,ry=0,rz=0,s=1):
    return Matrix.Translation((x,y,z))@Euler((rx,ry,rz),'XYZ').to_matrix().to_4x4()@Matrix.Diagonal((*sz3(s),1))
MATS={};TAG={};SETS={};ROOT={};OVERVIEW=[];MFG={};MX=Matrix.Identity(4)
class Form:
    """一个部件生成一次网格。不同镜头与场景共享网格数据。"""
    def __init__(self):
        self.v=[];self.fs=[];self.idx=[];self.sm=[];self.ms={};self.uv=[];self.glaze=[]
    def put(self,vtx,faces,m,sm=False,uv=None,reverse=False):
        if not faces:return
        if m not in self.ms:self.ms[m]=len(self.ms)
        a,b,c=MX[0],MX[1],MX[2]
        ax,ay,az,dx=a;bx,by,bz,dy=b;cx,cy,cz,dz=c
        k=len(self.v)
        self.v.extend((ax*x+ay*y+az*z+dx,bx*x+by*y+bz*z+dy,cx*x+cy*y+cz*z+dz) for x,y,z in vtx)
        if reverse != (MX.determinant()<0):faces=[tuple(reversed(f))for f in faces]
        self.fs.extend(tuple(i+k for i in f)for f in faces)
        self.idx.extend([self.ms[m]]*len(faces));self.sm.extend([sm]*len(faces))
        if uv is not None:self.uv.append((k,uv))
    def merge(self,b):
        k=len(self.v)
        self.v.extend(b.v)
        for m in b.ms:
            if m not in self.ms:self.ms[m]=len(self.ms)
        lookup=[self.ms[m]for m in b.ms]
        self.idx.extend(lookup[t] for t in b.idx);self.sm.extend(b.sm)
        self.fs.extend(tuple(i+k for i in f) for f in b.fs)
        self.uv.extend((k+i,uv)for i,uv in b.uv)
        self.glaze.extend((k+i,vals)for i,vals in b.glaze)
        return k,len(self.v)
    def done(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.fs)
        for m in self.ms:me.materials.append(MATS[m])
        if self.fs:
            me.polygons.foreach_set('material_index',np.asarray(self.idx,np.int32))
            me.polygons.foreach_set('use_smooth',np.asarray(self.sm,bool))
        if self.uv:
            uv=np.zeros((len(self.v),2),np.float32)
            for k,t in self.uv:uv[k:k+len(t)]=t
            loop=me.uv_layers.new(name='织纹坐标')
            ids=np.empty(len(me.loops),np.int32)
            me.loops.foreach_get('vertex_index',ids)
            loop.data.foreach_set('uv',uv[ids].reshape(-1))
        if self.glaze:
            data=me.attributes.new('色晕','FLOAT','POINT')
            a=np.zeros(len(self.v),np.float32)
            for idx,vals in self.glaze:a[idx:idx+len(vals)]=vals
            data.data.foreach_set('value',a)
        me.update()
        return me
G=None;WHOLE=None;SEGMENTS={};MASTER={}
@contextmanager
def local(x=0,y=0,z=0,rx=0,ry=0,rz=0,s=1,mat=None):
    global MX
    old=MX
    MX=MX@(mat if mat is not None else tr3(x,y,z,rx,ry,rz,s))
    try:yield
    finally:MX=old
@contextmanager
def section(tag,label,part=-1,stage=0):
    global G
    old=G;G=Form()
    try:
        yield
        if not G.fs:return
        if WHOLE is not None and part>=0:
            start,end=WHOLE.merge(G)
            SEGMENTS.setdefault(part,[]).append(dict(index=stage,label=label,lo=start,hi=end,
                faces=len(G.fs),materials=list(G.ms)))
            if part!=5:return
        me=G.done(tag+'  '+label)
        ob=bpy.data.objects.new(tag+'  '+label,me)
        if part>=0:
            ob['柱位']=part;ob['工序']=stage;ob['造型单元']=label
            SETS.setdefault(part,[]).append(ob)
        TAG[tag]=ob
    finally:G=old
def grid(v,m,rev=False,sm=True,uv=None,wrap=False,cap=False):
    """二维拓扑。行内为 u，列间为 v。默认法线为切向 u × v。"""
    w=len(v[0]);h=len(v)
    assert w>=2 and h>=2
    faces=[]
    for j in range(h-1):
        a=j*w
        faces.extend((a+i,a+i+1,a+i+1+w,a+i+w)for i in range(w-1))
        if wrap:faces.append((a+w-1,a,a+w,a+2*w-1))
    if cap:faces.extend([tuple(reversed(range(w))),tuple(range((h-1)*w,h*w))])
    G.put([p for row in v for p in row],faces,m,sm,([p for row in uv for p in row] if uv else None),rev)
def panel(x,y,z,w,d,h,m,bev=0):
    if bev>0:
        b=min(bev,w*.42,d*.42,h*.42)
        a=w*.5;c=d*.5;e=h*.5
        v=[]
        for delta,i in [(b,-e),(0,-e+b),(0,e-b),(b,e)]:
            xx=a-delta;yy=c-delta;l=max(.00001,b-delta*.86)
            v.append([(x+u,y+t,z+i)for u,t in [(-xx+l,-yy),(xx-l,-yy),(xx,-yy+l),(xx,yy-l),(xx-l,yy),(-xx+l,yy),(-xx,yy-l),(-xx,-yy+l)]])
        grid(v,m,sm=False,wrap=True,cap=True)
    else:grid([[(x+w*u*.5,y+d*v*.5,z+k*h*.5)for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]for k in SIG],m,sm=False,wrap=True,cap=True)
def turn(x,y,pr,m,n=24,phase=0,sm=True):
    rings=[]
    for row in pr:
        z,a,*t=row;b=t[0] if t else a;cx=x+(t[1] if len(t)>1 else 0);cy=y+(t[2] if len(t)>2 else 0)
        rings.append([(cx+a*u,cy+b*v,z)for u,v in circle(n,phase)])
    grid(rings,m,sm=sm,cap=True,wrap=True)
def ell(x,y,z,r,m,n=14):
    a,b,c=sz3(r);k=max(4,(n+1)//2)
    v=[(x,y,z-c)]
    for j in range(1,k):
        phi=pi*(j/k-.5)
        v.extend((x+a*u*cos(phi),y+b*t*cos(phi),z+c*sin(phi))for u,t in circle(n))
    h=len(v)
    v.append((x,y,z+c))
    fs=[]
    for i in range(n):
        i2=(i+1)%n
        fs.append((0,1+i2,1+i))
        fs.append((h,h-n+i,h-n+i2))
        for j in range(k-2):
            o=1+j*n
            fs.append((o+i,o+i2,o+i2+n,o+i+n))
    G.put(v,fs,m,True)
def axis(a,b,axis0=None):
    t=(Vector(b)-Vector(a)).normalized()
    q=Vector(axis0 or (1,0,0))
    if abs(q.dot(t))>.97:q=Vector((0,1,0)) if abs(t.y)<.95 else Vector((0,0,1))
    side=t.cross(q).normalized();right=side.cross(t).normalized()
    return right,side,t
def stem(a,b,r,m,n=10,r2=None,sm=True):
    d=(Vector(b)-Vector(a))
    if d.length<1e-8:return
    u,v,w=axis(a,b)
    rr=r if r2 is None else r2
    shape=[tuple(u*i+v*j)for i,j in circle(n)]
    grid([[(p[0]+x*r0,p[1]+y*r0,p[2]+z*r0)for x,y,z in shape]for p,r0 in [(a,r),(b,rr)]],m,sm=sm,wrap=True,cap=True)
def pipe(path,r,m,n=7,close=False,sm=True,ref=(1,0,0)):
    path=[Vector(a)for a in path]
    rr=[r]*len(path) if isinstance(r,(int,float))else r
    v=[];up=Vector(ref)
    for j,p in enumerate(path):
        a=path[j-1] if j or close else p
        b=path[j+1] if j+1<len(path)else path[0] if close else p
        t=(b-a).normalized()
        if t.length_squared<1e-8:continue
        side=t.cross(up)
        if side.length_squared<.00001:up,side,t=axis(a,b)
        side.normalize();up=side.cross(t).normalized()
        r0=rr[j]
        x0,y0=r0 if isinstance(r0,(list,tuple)) else (r0,r0)
        v.append([tuple(p+up*(x0*u)+side*(y0*w))for u,w in circle(n)])
    if len(v)<2:return
    if close:v.append(v[0])
    grid(v,m,sm=sm,wrap=True,cap=not close)
def rod(path,m,n=8,steps=4,**kwargs):
    v=curve(path,steps)
    pipe([p[:3]for p in v],[tuple(max(.00003,q) for q in p[3:]) if len(p)>4 else max(.00003,p[3]) for p in v],m,n,**kwargs)
def ring(x,y,z,r,b,m,n=32,t=7,plane='xz'):
    path=[(x+r*u,y,z+r*v) if plane=='xz' else (x+r*u,y+r*v,z)for u,v in circle(n)]
    pipe(path,b,m,t,close=True,ref=(0,1,0) if plane=='xz'else (0,0,1))
def plaque(points,y,d,m):
    # 立面 XZ 多边形沿局部 Y 轴拉出厚度
    pts=list(points);k=len(pts)
    area=sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(pts,pts[1:]+pts[:1]))
    if area<0:pts.reverse()
    if k<3:return
    tris=tessellate_polygon([[Vector((x,z,0))for x,z in pts]])
    fs=list(tris)+[tuple(t+k for t in reversed(tri))for tri in tris]
    for j in range(k):
        b=(j+1)%k;fs.append((j,j+k,b+k,b))
    G.put([(x,yy,z)for yy in [y-d*.5,y+d*.5] for x,z in pts],fs,m)
def leaf(path,m,n=9,rib=None,r=.0018):
    """带脊的披针叶，路径各项为 x, y, z, 半宽, 凸脊高度。"""
    pp=curve(path,4);v=[];vein=[]
    for j,(x,y,z,a,b)in enumerate(pp):
        p=pp[max(0,j-1)];q=pp[min(len(pp)-1,j+1)]
        ux,uz=normal((q[2]-p[2],p[0]-q[0]))
        a=max(.00004,a)
        v.append([(x+ux*a*(2*t-1),y-b*(1-abs(2*t-1))**1.8,z+uz*a*(2*t-1))for t in fr(n)])
        vein.append((x,y-b,z))
    grid(v,m)
    if rib:pipe(vein,r,rib,5)

# 01  表面。根据 UV 坐标现场生成三张蒙版，免去外部贴图路径。
def rgb(h):
    if not isinstance(h,str):return h
    return tuple(((x/255+.055)/1.055)**2.4 for x in bytes.fromhex(h))+(1.,)
def mul(c,f):return tuple(v*f for v in rgb(c)[:3])+(1,)
class Nodes:
    def __init__(self,m):
        self.t=m.node_tree;self.t.nodes.clear()
    def set(self,node,k,v):
        if isinstance(v,bpy.types.NodeSocket):self.t.links.new(v,node.inputs[k])
        else:node.inputs[k].default_value=v
    def add(self,typ,x,y,ins=None,**kw):
        n=self.t.nodes.new('ShaderNode'+typ);n.location=(x,y)
        for a,b in kw.items():setattr(n,a,b)
        for k,v in (ins or {}).items():self.set(n,k,v)
        return n
    def ramp(self,fac,x,y,pairs):
        n=self.add('ValToRGB',x,y,{0:fac});r=n.color_ramp
        r.elements.remove(r.elements[1])
        for i,(t,col)in enumerate(pairs):
            e=r.elements.new(t)if i else r.elements[0];e.position=t;e.color=rgb(col)
        return n.outputs[0]
    def op(self,op,u,v,x,y):return self.add('Math',x,y,{0:u,1:v},operation=op).outputs[0]
    def lerp(self,f,a,b,x,y,mode='MIX'):return self.add('MixRGB',x,y,{0:f,1:rgb(a),2:rgb(b)},blend_type=mode).outputs[0]
def pigment(name,label,css,k=.08,r=.54,tex=None,grain=.78,rough=.0008,damaged=True):
    col=rgb(css)
    m=MATS[name]=bpy.data.materials.new('彩塑  ·  '+label)
    m.diffuse_color=col;m.metallic=k;m.roughness=r
    if not m.use_nodes:m.use_nodes=True
    g=Nodes(m);N=g.add
    geom=N('TexCoord',-1400,200)
    p=geom.outputs['Object']
    def grain_at(scale,detail,y):
        return N('TexNoise',-1030,y,{'Vector':p,'Scale':scale,'Detail':detail,'Roughness':.63}).outputs[0]
    marks=grain_at(48,4,-70)
    wear=g.ramp(marks,-746,-42,[(.192,'0a0804'),(.33,'535552'),(.39,'bebeb7'),(.54,'fdfcf6'),(.79,mul('ffffff',1.15))])
    age=g.ramp(grain_at(8.4,3,350),-751,356,[(.26,mul(col,1-.39*grain)),(.46,mul(col,.94)),(.704,mul(col,1+.28*grain))])
    tint=g.lerp(min(1.,.78*grain),age,wear,-325,383,'MULTIPLY')
    noise=grain_at(350,2,-484)
    bumps=N('Bump',95,-184,{'Height':noise,'Strength':.38*grain,'Distance':rough}).outputs[0]
    if tex:
        pattern=N('TexImage',-1040,888,{0:geom.outputs['UV']},image=tex,interpolation='Linear',extension='REPEAT')
        tone=N('SeparateColor',-790,889,{0:pattern.outputs[0]})
        gold_mask=g.op('MULTIPLY',tone.outputs[0],wear,-302,833)
        thread=g.ramp(marks,-555,650,[(.22,'673819'),(.367,'9b6729'),(.5,'d9994f'),(.565,'e0b45f'),(.73,'f4dfa4')])
        gold_mask=g.op('MULTIPLY',gold_mask,.821,-98,896)
        back=g.lerp(tone.outputs[1],tint,mul(col,.39),-20,606)
        back=g.lerp(tone.outputs[2],back,mul('ac7d42',1.13),185,755)
        tint=g.lerp(gold_mask,back,thread,370,573)
        metallic=g.op('ADD',g.op('MULTIPLY',gold_mask,.65,151,330),k,364,315)
        r0=g.op('SUBTRACT',r,g.op('MULTIPLY',gold_mask,.22,127,138),344,128)
        bumps=N('Bump',368,-145,{'Normal':bumps,'Height':gold_mask,'Strength':.24,'Distance':.00057}).outputs[0]
    else:metallic=k;r0=r
    if name in ('skin','fair','flesh'):
        attr=N('Attribute',-316,766,attribute_name='色晕')
        tint=g.lerp(attr.outputs['Fac'],tint,mul('993827',.93),133,497)
    bs=N('BsdfPrincipled',670,332,{0:tint,'Metallic':metallic,'Roughness':r0,'Normal':bumps,'Specular IOR Level':.34})
    N('OutputMaterial',1000,300,{0:bs.outputs[0]})
    return m
def damask(i,n=640):
    """圆章、缠枝与对鸟的独立几何构图。三通道分别控制贴金、深底和琥珀描线。"""
    xy=(np.arange(n,dtype=np.float32)+.5)/n-.5
    U,V=np.meshgrid(xy,xy)
    A=np.zeros((n,n,4),np.float32);A[:,:,3]=1.
    color=[(1,0,0),(0,1,0),(0,0,1),(0,0,0)]
    def put(mask,c=0):A[mask,:3]=color[c]
    def circle(x,y,a,b,r=1,tx=0,ty=0):return (x-tx)**2/a**2+(y-ty)**2/b**2<r*r
    def jewel(x,y,s=1,n0=5):
        x=x/s;y=y/s
        r=np.hypot(x,y);a=np.arctan2(x,y)
        petal=.664+.315*np.cos(n0*a)
        put(r<petal+.082,1);put(r<petal+.025,0);put(r<petal*.78,1)
        put(r<petal*.66,0);put(r<.245,1);put(r<.167,2);put(r<.088,0)
    # 全幅按循环边界分割，横向拼接不露缝。
    r=np.hypot(U,V);angle=np.arctan2(U,V)
    if i==0:
        q=np.abs(U)+np.abs(V)
        put(np.abs(q-.5)<.040,1);put(abs(q-.5)<.028);put(abs(q-.5)<.014,2)
        put(np.hypot(np.abs(U)-.25,np.abs(V)-.25)<.037,1)
        jewel(abs(U)-.25,abs(V)-.25,.030,4)
        x=(abs(U)*2)%1.;y=(abs(V)*2)%1.
        for a in [0,1]:
            x=np.abs(U)-a*.5;y=np.abs(V)-a*.5
            ax=np.abs(x);ay=np.abs(y)
            q=np.hypot(ax-.147,ay-.143)
            put((q<.119)&(q>.100)&(ax+ay<.414),2)
            put((q<.112)&(q>.108)&(ax+ay<.414))
            for n0 in (0,1):
                u,v=(ax,ay)if n0 else (ay,ax)
                J=np.abs(v-.032-.034*np.cos(u*20.7))
                put((u>.07)&(u<.305)&(J<.018))
                put(((v+.54*(u-.275))/.021)**2+((u-.26)/.092)**2<1,0)
                put((u<.424)&(u>.099)&(v<.045*np.sin((u-.099)*9.67)),0)
                put((u<.403)&(u>.145)&(v<.013),1)
            jewel(x,y,.132,8)
            jewel(ax-.156,ay-.157,.046,5)
    elif i==1:
        for w,c in [(.466,1),(.457,0),(.448,1),(.422,0),(.401,1),(.395,3)]:put(r<w,c)
        put(np.hypot(r-.435,np.sin(angle*18)*.047)<.009)
        # 一对颈向相对的纹章鸟和中央花枝
        x=abs(U);y=V
        put((abs(x)<.009)&(abs(y)<.364),0)
        for d in (1,-1):
            leaf0=((x-.057)/.022)**2+((y*d-.292-.41*x)/.042)**2<1.
            put(leaf0);put((x<.012)&(y*d>.21)&(y*d<.303),0)
        for j in range(5):
            f=x*.65+y
            put((x>.041)&(x<.322)&(y>-.338)&(r<.381)&(abs(f+.075-j*.032)<.010))
        put(circle(x,y,.110,.135,tx=.176,ty=-.018))
        put((x>.074)&(x<.164)&(y>.019)&(y<.214)&(abs(x-.127+.020*np.sin(y*19))<.036))
        put(circle(x,y,.053,.046,tx=.123,ty=.199))
        put((x>.029)&(x<.108)&(abs(y-.186-x*.177)<.258*(x-.027)))
        put(circle(x,y,.014,.014,tx=.119,ty=.206),1)
        put(circle(x,y,.080,.100,tx=.201,ty=-.003),1)
        for j in range(6):
            put((x>.118)&(x<.330)&(r<.328)&(abs(y-.66*x+.199-j*.026)<.008))
        jewel(U,V+.193,.082,5);jewel(U,V-.23,.071,5)
        jewel(.5-x,.5-abs(y),.182,8)
    else:
        X,Y=(U+V)*2,(U-V)*2
        put(((np.floor(X)+np.floor(Y))%2)>0,1)
        put(np.minimum(abs((X+.5)%1-.5),abs((Y+.5)%1-.5))<.04)
        for dx,dy in ((0,0),(.5,.5),(.5,0),(0,.5)):
            x=abs(U)-dx;y=abs(V)-dy
            r0=np.hypot(x,y);q=np.arctan2(x,y)
            put((r0<.223)&(r0>.201),0)
            put((r0<.218)&(r0>.205),2)
            jewel(x,y,.157,6)
            put(np.hypot(r0-.185,.04*np.sin(8*q))<.011,0)
    im=bpy.data.images.new('自绘纹样  ·  '+['缠枝花','双鸟圆章','绗格六瓣花'][i],width=n,height=n,alpha=False)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(A.ravel());im.update();im.pack()
    return im
def materials():
    for k,name,css,metal,r,grain,rough in [
        ('flesh','肤色底层','bd8a63',.014,.53,.50,.00036),('skin','赭石面色','c3916e',.023,.54,.496,.00041),
        ('fair','象牙面色','d5ac80',.021,.55,.486,.00032),('flush','颊部红赭','c68562',.016,.54,.55,.00038),
        ('light','粉白提亮','f7d6a3',.02,.45,.46,.00031),('ear','耳廓内侧','aa634e',.014,.61,.51,.00034),
        ('lip','朱砂薄染','b15946',.028,.49,.51,.00026),('redlip','唇线阴影','752d29',.02,.57,.44,.00026),
        ('shadow','五官暗部','512b24',.031,.63,.48,.00037),('ebony','眉睫墨线','211716',.045,.52,.46,.00021),
        ('eye','眼白','e3d6b7',.009,.38,.42,.00018),('iris','灰蓝虹膜','455764',.10,.43,.45,.00014),
        ('irisB','琥珀虹膜','895735',.08,.42,.48,.00014),('pupil','瞳孔','140e0b',.05,.28,.3,.0001),
        ('gold','磨光贴金','ebba60',.79,.301,.90,.00048),('gilt','失光金箔','cc8839',.63,.47,.92,.00059),
        ('palegold','金箔亮边','f7d388',.75,.31,.66,.000265),('brass','金色底漆','a66530',.62,.52,.97,.00087),
        ('copper','赤铜','a35831',.58,.54,.87,.00061),('silver','金属刃','b8b59e',.72,.35,.66,.0005),
        ('blue','群青','20477c',.082,.60,.95,.00078),('jade','孔雀绿','1c7260',.083,.61,.85,.00086),
        ('ochre','黄赭','c48237',.11,.59,.92,.00072),('wine','深红','712637',.071,.55,.99,.00078),
        ('red','朱红','a53624',.13,.54,.98,.00072),('indigo','靛青','162943',.07,.63,.99,.00083),
        ('cream','白色石膏层','e4d6b8',.024,.61,.93,.00052),('malachite','深绿','184738',.06,.58,.98,.00061),
        ('aqua','青釉','327980',.15,.36,.87,.00039),('ruby','红色釉','9c2036',.17,.29,.69,.00032),
        ('amber','琥珀色','b97c3b',.24,.41,.91,.00059),('oak','老橡木','57341d',.06,.63,.96,.00091),
        ('brown','棕色卷发','553323',.061,.55,.84,.00056),('brown2','棕发高光','87532c',.11,.56,.81,.00052),
        ('black','黑色卷发','271e1c',.040,.57,.79,.00048),('black2','黑发高光','4a382b',.061,.50,.86,.00044),
        ('grey','灰发','665749',.081,.62,.84,.0005),('grey2','灰发高光','9c8362',.15,.58,.85,.00049),
        ('blond','金发','b67c36',.31,.48,.89,.00053),('blond2','金发亮面','e8b756',.46,.42,.89,.00050),
        ('dark','镂空内沿','292220',.066,.70,.94,.00091),('basalt','青灰粗面岩','747672',.03,.84,1.,.0029),
        ('white','素雕凝灰岩','b6a38c',.02,.82,1.,.0024),('shell','白石','ccc1a9',.01,.71,1.,.0018),
        ('floor','展具玄灰','162631',.23,.58,1.,.0017),('wall','背景石青','1c3037',.03,.79,.74,.0029),
        ('blackwood','乌木','302623',.08,.52,.87,.00094),('green','青光底座','367064',.18,.56,.86,.00074)
    ]:pigment(k,name,css,metal,r,grain=grain,rough=rough)
    tex=[damask(i) for i in range(3)]
    for i,(k,name,css) in enumerate([
      ('azure','群青','214380'),('garnet','暗红','963021'),('mal','孔雀石','136553'),('violet','绛紫','55304c'),
      ('beige','黄褐','ad743e'),('chalk','象牙','ddd0b2'),('wineb','栗红','652329'),('sky','钴蓝','244862'),
      ('burnt','枣红','8c3323'),('deep','松绿','134839'),('yellow','绀金','b97923'),('cloud','灰蓝','526887')
    ]):
        pigment(k,'衣纹 · '+name,css,.087,.597,tex[i//4],.91,.00072)
    log('材料',len(MATS),'嵌入纹样',len(tex))

# 02  圆柱序号。00 在南列西端，向东绕过祭坛，到北列西端 13。
# 墙侧为局部 +Y，观者站在 -Y。人物自身的右手对应局部 -X。
ROWS=[
 ('达陡','Judas Thaddäus','apostel-judas-thaddaeus','结节木杖','knots','肖姆管','shawm', 'brown',1,0,'deep','garnet','yellow', .060,-14,-6,6, .55),
 ('玛弟亚','Matthias','apostel-matthias','斧与书','axe','吉特恩琴','gittern','brown',2,1,'mal','garnet','violet', .050,12,-3,8, .41),
 ('西门','Simon','apostel-simon','锯与书','saw','弓弦菲德尔琴','fiddle2','grey',2,0,'yellow','azure','wineb',-.066,-20,8,8,.31),
 ('巴多罗买','Bartholomäus','apostel-bartholomaeus','刀与书','knife','西托尔琴','citole2','brown',2,1,'garnet','beige','red',.043,11,-1,5,.51),
 ('安德烈','Andreas','apostel-andreas','交叉形十字架','x','竖琴','harp','grey',2,0,'burnt','yellow','deep',.047,-10,3,8,.39),
 ('彼得','Petrus','apostel-petrus','钥匙与书','keys','铃鼓','drum','black',1,0,'sky','burnt','garnet',-.068,-22,11,9,.37),
 ('基督','Christus','christus','祝福手势与宝球','orb','','spire','brown',1,0,'azure','sky','beige',-.046,-16,2,6,.55),
 ('圣母玛利亚','Maria','maria','书与头巾','mary','','spire','blond',0,2,'azure','garnet','deep', .069,20,-7,6,.43),
 ('约翰','Johannes','apostel-johannes','金色小罐','cup','手铃','bells','blond',0,0,'wineb','yellow','beige',-.037,13,2,10,.24),
 ('大雅各','Jakobus Maior','apostel-jakobus-maior','贝壳与朝圣杖','pilgrim','风笛','bagpipe','brown',2,0,'azure','yellow','beige', .052,-6,-4,5,.54),
 ('保罗','Paulus','apostel-paulus','剑与书','sword','弓弦菲德尔琴','fiddle','grey',2,1,'wineb','beige','garnet',-.063,16,-2,8,.345),
 ('腓力','Philippus','apostel-philippus','十字杖与书','cross','西托尔琴','citole','brown',3,0,'beige','garnet','violet',-.073,20,3,5,.38),
 ('小雅各','Jakobus Minor','apostel-jakobus-minor','短棍与书','club','便携式管风琴','organ','grey',2,0,'garnet','cloud','beige', .046,-12,-5,15,.44),
 ('多马','Thomas','apostel-thomas','双手捧读展开的书','read','拨弦诗篇琴','psaltery','brown',3,0,'deep','garnet','beige',.006,0,1,15,.76)]
class Icon:
    def __init__(self,j,angel=False):
        self.j=j;self.angel=angel
        (self.name,self.de,self.slug,self.symbol,self.tool,self.music,self.inst,self.hair,self.beard,self.hood,
         self.robe,self.wrap,self.lining,self.lean,self.yaw,self.roll,self.nod,self.drape)=ROWS[j]
        self.seed=1.393*j
        self.skin='fair' if j in (7,8) else 'skin' if j in (3,6,9,11,12,13) else 'flesh'
        self.scale=1.0+.042*sin(j*2.314)
        if angel:
            self.lean=.066 if j%2 else -.060
            self.yaw=(17 if j%2 else -17) if self.inst not in ('shawm','bagpipe')else 0
            self.nod=9 if self.inst in ('bells','drum','harp','organ')else 5
            self.roll=(-5 if j%2 else 6)
            self.skin='fair';self.hood=0;self.beard=0;self.hair='blond'
            self.robe=['indigo','jade','red','malachite','blue','jade','blue','blue','red','blue','wine','red','wine','jade'][j]
            self.wrap=['red','red','blue','red','ochre','red','blue','blue','red','wine','indigo','indigo','blue','ochre'][j]
            self.lining=['gold','malachite','red','jade'][j%4]
            self.scale=1.24;self.drape=.65;self.tool='angel'
        self.face=(-self.lean*.96,-.072 if not angel else -.045,2.016 if not angel else 1.982)
        self.bodyTop=1.837 if not angel else 1.794
        self.back=1 if j in (0,1,3,4,7,9)else -1
        self.url='https://www.koelner-dom.de/kunstwerke/chorpfeilerfiguren/'+self.slug
    def cranial(self):
        return tr3(*self.face,rx=rad(self.nod),ry=rad(self.roll),rz=rad(self.yaw),s=(self.scale*(1.08 if self.angel else 1.07 if self.j==10 else 1.),self.scale,self.scale))
    def axis(self,z):
        v=sat(z/self.bodyTop)
        x=self.lean*(sin(v*pi*1.56-.591)*.94+.10)
        y=.034*cos(v*pi*1.98+.73)-.017
        return (x,y)
def faceProfile(a):
    # 纵坐标、横半宽、面部矢深、轴心位置
    f=.007 if a.angel else -.004 if a.j in (0,6,7) else 0
    return [(-.142,.005,.014,-.065),(-.139,.021,.032,-.059),(-.127,.040+f,.053,-.046),(-.11,.059+f,.072,-.029),
    (-.081,.074+f,.092,-.009),(-.054,.083+f,.101,.004),(-.025,.091+f,.106,.009),(.014,.092+f,.109,.011),
    (.044,.094+f,.111,.010),(.079,.087+f,.104,.012),(.108,.068+f,.088,.014),(.129,.040,.054,.012),(.138,.011,.021,.017)]
def roundFace(a):
    pf=faceProfile(a);angle0=.003*sin(a.seed);sk=a.skin;child=a.angel;female=a.j in (7,8)or child
    nose=.91 if female else 1+.146*cos(a.seed)
    eye=.038 if female else .039+.0027*cos(a.seed*.71)
    def detail(x,z):
        # 负值随曲面外推。眼眶与泪沟收进，鼻翼、颧骨与下颏向前。
        q=abs(x);v=0
        v+=.0074*gauss((q-eye)/.024)*gauss((z+.002)/.016)
        v+=.0031*gauss((q-eye)/.026)*gauss((z+.016)/.014)
        v-=.0085*gauss((q-.043)/.027)*gauss((z-.016+.12*q)/.012)
        v-=.0098*gauss((q-.056)/.024)*gauss((z+.032)/.022)
        v+=.004*gauss((q-.070)/.022)*gauss((z+.071)/.021)
        v-=.0169*nose*gauss(x/.015)*gauss((z+.014)/.044)
        v-=.0177*nose*gauss(x/.0116)*gauss((z+.039)/.026)
        v-=.0215*nose*gauss(x/.0137)*gauss((z+.052)/.011)
        v-=.0127*nose*gauss((q-.0154)/.0084)*gauss((z+.056)/.0106)
        v+=.0024*gauss((q-.025-(z+.054)*-.39)/.005)*gauss((z+.073)/.022)
        v-=.0092*gauss(x/.027)*gauss((z+.078)/.019)
        v-=.0038*gauss((q-.0043)/.0028)*gauss((z+.069)/.0084)
        v-=.0080*gauss(x/.026)*gauss((z+.120)/.013)
        v+=.004*gauss(x/.019)*gauss((z+.102)/.009)
        if a.j in (11,12)and not child:
            v+=.0017*gauss((q-.011)/.0028)*gauss((z-.023)/.011)
        return v
    def ypos(x,z):
        u,w,c=profile(pf,z)
        return c-w*sqrt(max(0,1-(x/u)**2))+detail(x,z)
    nu=128 if not opt.fast else 82
    angle=[pi*(.5*t+.5*t**3) for t in [2*x-1 for x in fr(nu)][:-1]]
    steps=102 if not opt.fast else 67
    surf=[]
    for t in fr(steps):
        z=mix(-.142,.138,t);rx,ry,cy=profile(pf,z)
        row=[]
        for u in angle:
            x=rx*sin(u);y=cy-ry*cos(u)
            if abs(u)<1.54:y+=detail(x,z)*ease((1.54-abs(u))/.39)
            row.append((x,y,z))
        surf.append(row)
    # 以顶点色晕保留颊、泪沟和鼻尖的薄赭彩。
    glaze=[]
    for row in surf:
        for x,y,z in row:
            q=abs(x)
            blush=.375*gauss((q-.055)/.032)*gauss((z+.041)/.024)
            blush+=.19*gauss((q-.044)/.027)*gauss((z+.011)/.009)
            blush+=.16*gauss(q/.026)*gauss((z+.052)/.018)
            blush+=.082*gauss((q-.032)/.035)*gauss((z+.094)/.019)
            glaze.append(sat(blush*ease((-y-.005)/.065)))
    G.glaze.append((len(G.v),glaze))
    grid(surf,sk,wrap=True,cap=True)
    # 耳廓分为软骨、耳甲和上缘。
    for s in SIG:
        with local(s*(.091+.006*child),.000,-.027,rx=rad(-13),rz=s*.26):
            ell(0,0,0,(.013,.018,.033),sk,16)
            ell(s*.008,-.007,.003,(.005,.012,.021),'ear',12)
            rod([(s*.006,-.014,-.011,.001),(s*.014,-.014,.011,.0031),(s*.014,-.006,.024,.0037),
                 (s*.010,.007,.025,.0035),(s*.011,.012,.009,.0026),(s*.011,.007,-.012,.002)],sk,7)
    # 鼻翼下的阴影与唇周轮廓
    for s in SIG:
        path=[]
        for t in fr(8):
            x=s*(.0065+t*.0115);z=-.0617+.00185*sin(t*pi)+.0017*t
            path.append((x,ypos(x,z)-.00037,z))
        pipe(path,[.00016+.00100*sin(pi*t)for t in fr(8)],'shadow',6)
    width=.031+.003*sin(a.seed-.4) if not female else .028
    def mouth(v):
        return -.0838+(.005 if child else .0036 if female else .0025)*v**2+.00096*cos(pi*1.46*v)
    for s in SIG:
        vv=[]
        for f in fr(7):
            row=[]
            for t in fr(40):
                v=2*t-1;x=v*width
                k=(1-v*v)**1.6
                dz=(.0056+.0021*gauss((abs(v)-.28)/.21))if s>0 else .0085
                z=mouth(v)+s*(.0001+dz*f*k)
                y=ypos(x,z)-.00032-k*(.00235*(1-f)+.0045*sin(f*pi)**.85)
                row.append((x,y,z))
            vv.append(row)
        grid(vv,'lip'if s<0 else 'redlip',rev=s<0)
    path=[]
    for t in fr(25):
        v=t*2-1;x=v*width;z=mouth(v)
        path.append((x,ypos(x,z)-.00056-.00288*(1-v*v)**1.6,z))
    pipe(path,[.0002+sin(pi*t)*.00085 for t in fr(25)],'shadow',6)
    # 杏仁形眼裂贴着椭圆面，瞳仁和眼线同样在三维曲面上生成。
    for s in SIG:
        hw=.0195+.0013*sin(a.seed+.7) if not child else .0232
        def eyeparams(t):
            a0=(-.0019+.003*t+.0033*t*t+.0012*s+angle0*.4)
            extent=max(.0001,1.-t*t)**.80
            return a0+extent*.0067,a0-extent*.0055
        def eyePoint(t,v):
            u,d=eyeparams(t);x=s*(eye+t*hw);z=mix(d,u,v)
            bulge=(1-t*t)*(.0035+.0037*sin(pi*v))
            return x,ypos(x,z)-.00063-bulge,z
        grid([[eyePoint(2*t-1,v)for t in fr(30)]for v in fr(10)],'eye',rev=s<0)
        cx=.0017*math.sin(a.seed*5)*s-.00024
        for R,offset,mat in [(.00772,.00028,'ebony'),(.0069,.00051,'iris' if a.j in (1,2,3,7,8)or child else 'irisB'),(.0039,.00072,'pupil')]:
            # 虹膜沿眼白等高面分布，限制在上下眼皮之间。
            vtx=[]
            for f in fr(13):
                row=[]
                for t in fr(24):
                    u=t*2-1
                    x=R*u+cx;t0=x/hw
                    zu,zd=eyeparams(t0);mid=(zu+zd)*.5-.00085
                    hh=R*sqrt(max(.00006,1-u*u))
                    zlo=max(zd,mid-hh);zhi=min(zu,mid+hh)
                    v=(mix(zlo,zhi,f)-zd)/(zu-zd)
                    xx,y,z=eyePoint(t0,v)
                    row.append((xx,y-offset,z))
                vtx.append(row)
            grid(vtx,mat,rev=s<0)
        xx,y,z=eyePoint(-.10*s,.685)
        ell(xx,y-.00094,z,(.00094,.00036,.00081),'light',8)
        for l in SIG:
            if l<0:ext=.0037
            else:ext=.0055
            p=[];q=[];ridge=[]
            for t in fr(23):
                u=t*2-1;x,y,z=eyePoint(u,l>0)
                p.append((x,y-.00044,z))
                vv=ext*sin(t*pi)**.61
                q.append((x,ypos(x,z+l*vv)-.00115,z+l*vv))
                ridge.append((x,ypos(x,z+l*vv*1.6)-.00062,z+l*vv*1.6))
            grid([p,[(a0,(b0+e0)*.5-.00136,(c0+f0)*.5)for (a0,b0,c0),(d0,e0,f0) in zip(p,q)],q],sk,rev=l*s<0)
            pipe(p,[.00027+(.00125 if l>0 else .00061)*sin(pi*t)**.6 for t in fr(23)],'ebony'if l>0 else 'shadow',6)
            if l>0:pipe(ridge,[.00011+.0006*sin(pi*t)**.72 for t in fr(23)],'ear',6)
        # 眉弓。年轻人物以细线、年长者以较宽眉刷区分。
        path=[]
        for t in fr(18):
            x=s*(.0115+.057*t);z=.0155+.004*t+(.0084 if female else .0072)*sin(t*pi)-.00068*s
            path.append((x,ypos(x,z)-.00092,z))
        pipe(path,[.00023+(.00225 if female else .00330)*sin(t*pi)**.62*(1-.54*t)for t in fr(18)],'brown' if female else 'black',8)
def lock(sp,m,step=4,n=9,ridges=2):
    """一束卷发。中心线与随行棱线共用平行移动标架。"""
    v=curve(sp,step)
    p=[a[:3]for a in v];r=[max(.00013,a[3]) for a in v]
    pipe(p,r,m,n,ref=(0,1,0))
    if opt.fast:ridges=min(1,ridges)
    for k in range(ridges):
        side=-.40+.72*k if ridges>1 else .12
        stroke=[]
        for j,((x,y,z),w)in enumerate(zip(p,r)):
            a=p[max(0,j-1)];b=p[min(j+1,len(p)-1)]
            u,v=normal((b[2]-a[2],a[0]-b[0]))
            stroke.append((x+side*w*u,y-w*sqrt(1-side*side)*.967,z+side*w*v))
        pipe(stroke,[max(.00011,.097*x)for x in r],m+'2',5)
def hair(a):
    j=a.j;s0=a.seed;m=a.hair
    bald=j in (5,10) and not a.angel
    curl=j in (0,4,5,8,11,12,13)or a.angel
    pf=[]
    # 被鬓发覆盖的发坯
    for t in fr(30):
        row=[]
        for i in range(68):
            u=(i/34-1)*pi
            q=(1-cos(u))*.5
            head=.099 if bald else .066
            phi=mix(asin(min(.96,head/.141))-q*(2.03 if bald else 1.56)+.069*sin(5*u+.14*j),1.556,t)
            g=.0024*cos(21*u+phi*4)*(.56+q)-.010*gauss((phi-.413)/.27)*gauss(u/.725)
            row.append(((.103+g)*sin(u)*cos(phi),.016-(.119+g)*cos(u)*cos(phi)+.011*(1-q)**3*exp(-t*13),.009+.139*sin(phi)))
        pf.append(row)
    grid(pf,m,wrap=True,cap=False)
    sides=.094 if not a.angel else .101
    for s in SIG:
        # 侧后部纵向波浪
        for k in range(10 if not a.hood else 6):
            off=.624+k*.259
            pts=[]
            for t in fr(8):
                f=off+.077*cos(11*t+k*.63+s0)
                l=sin(.047+2.05*t)
                w=sides*(.109+1.188*l)
                z=.146-(.224 if curl else .292)*t**1.35+sin(4*t+k)*.005
                y=.012-cos(f)*w*1.02+.041*t
                x=s*(sin(f)*w*.938+.006*sin(15*t+k))
                if k==0:
                    y+=.039*t+.012;x+=s*.0041
                pts.append((x,y,z,.0023+(.0141+.0021*cos(k))*sin(pi*t)**.50))
            lock(pts,m,3,9,1 if k>1 else 2)
        layers=3 if bald or a.hood else 4
        for k in range(layers):
            # 前额外侧的对分发束
            row=[]
            for i in range(16):
                t=i/15
                phi=.655+k*.214+.09*cos(2*pi*t+.76*k+1.4*s)
                qa=.034+t*(1.236+.074*k)
                rx=.012*sin(10*t+k+s0)
                x=s*(.112*sin(qa)+rx)-.009*s*(1-t)**3
                z=.149*sin(phi)-.080*t**2+.015*sin(4*t+k*.17)-.015*(1-t)**3
                y=.009-.124*cos(phi)*cos(qa)-.005*cos(k+.9*s+4*t)+.033*(1-t)**4
                if bald:
                    z+=.004+.018*t+.009*(j==10);y+=.011
                w=(.0026+.0136*max(0,sin(t*pi))**.50)
                if bald:w*=.71
                row.append((x,y,z,w))
            if not bald:lock(row,m,3,10)
        if bald:
            for k in range(3):
                lock([(s*(.022+.027*k),-.038,.106,.002),(s*.065,-.054,.099,.009),
                  (s*.093,-.046,.068,.016),(s*.097,-.048,.047,.010),(s*.089,-.058,.041,.001)],m,5,10)
        if j==5 and not a.angel:
            if s==1:
                for k in range(6):
                    h=k*.0075
                    lock([(.082,-.049,.079,.004),(.057,-.065,.106,.012),(.026,-.074+h,.119+h*.5,.0125),(-.014,-.083+h,.104+h*.82,.011),(-.057,-.070+h,.087+h*.82,.009),(-.079,-.056+h,.085,.003)],m,4,9,1)
        # 绕鬓角的小螺旋刻线
        for k in range(13 if curl else 8):
            f=k%4;b=k//4
            cx=s*(sides+.005*(f%3)-.005*b+.008*sin(s0+k+2*s))
            cy=-.049+.035*f+.004*cos(3*k+1.7*s)
            cz=.079-.044*b-.010*f+.006*sin(s0-k*.54+s)
            R=(.019 if curl else .018)+.003*sin(k+a.j+s)
            path=[]
            for t in fr(16):
                v=(1-t)*R
                th=s*(1.44+8.77*t)+k*.67
                w=(.009+.0061*sin(t*pi))*(1-.91*t**2.65)
                path.append((cx+v*cos(th)-s*.028*(1-t)**4,cy-.020*t+.0035*sin(th)+.023*(1-t)**4,cz+1.17*v*sin(th),w))
            lock(path,m,2,8,1)
        if curl and not bald:
            for k in range(4):
                u=(.011+k*.021)
                cx=s*u;cy=-.094+.0048*k*k;cz=.094+.009*sin(j+k+1.62*s)
                row=[]
                for t in fr(10):
                    th=8.67*t+.41*j+k*.88+.12*s;v=.017*(1-.89*t)
                    row.append((cx+s*v*cos(th),cy-.013*t+.032*(1-t)**4,cz+v*1.33*sin(th)+.017*(1-t)**3,.010*(1-t**3)+.001))
                lock(row,m,2,8,1)
    if not a.beard:return
    # 胡须沿下颌缘相接，云纹状两翼围住口部。
    length=.048+.033*(a.beard-1)
    def bd(x,k):
        return -.142-length*(1-(x/.092)**2)+.0065*cos(135*x+s0)+.003*sin(157*x+k)
    core=[]
    for t in fr(13):
        row=[]
        for i in range(25):
            u=i/12-1;v=abs(u)
            x=.085*u*(1-.20*t)
            z=mix(-.097+.043*u*u,bd(x,1)+.011,t)
            y=-.113+.078*v**2-.01*sin(pi*t)
            row.append((x,y,z))
        core.append(row)
    grid(core,m,rev=True)
    for k in range(17):
        u=(k-8)/8
        x1=.076*u
        x0=.089*u
        z0=-.096+.072*u*u
        z1=bd(x1,k)
        row=[]
        for t in fr(9):
            w=.0035+.0084*sin(pi*t)**.49
            x=mix(x0,x1,t)+.0074*sin(t*11.1+k*.74)*t**.47
            y=-.113+.071*u*u-.020*sin(2.9*t+.08)+.003*cos(t*11+.38*k)+.0075*(1-t)**6
            z=mix(z0,z1,t)+.0023*cos(t*7+k)
            row.append((x,y,z,w*(.95+.15*cos(k))))
        lock(row,m,3,9)
    for ii in range(-3,4):
        xx=ii*.0067
        lock([(xx,-.103,-.093,.001),(xx*.96,-.112,-.105,.004),(xx*1.19,-.120,-.121,.005),(xx*1.21+.0015,-.125,-.145,.0015)],m,5,8,1)
    for s in SIG:
        for k in range(3):
            lock([(s*(.085+.003*k),-.018-.008*k,-.002,.0055),(s*(.080+.001*k),-.040-.012*k,-.047,.012),
                  (s*.068,-.064-.009*k,-.089,.014),(s*(.053+.008*k),-.089-.005*k,-.118,.016),
                  (s*.061,-.096-.002*k,-.139-.014*k,.003)],m,4,9)
        for k in range(2):
            lock([(s*.001,-.109,-.068-k*.004,.003),(s*.017,-.114,-.070-k*.003,.0065),
             (s*.034,-.110,-.079-k*.003,.0063),(s*.048,-.101,-.090+.004*k,.0035),
             (s*.053,-.100,-.086+.005*k,.0012)],m,4,9)
def make_head(a):
    f=a.face
    turn(0,0,[(1.689,.13,.106,a.axis(1.69)[0],-.016),(1.80,.094,.093,f[0]*.69,-.022),
        (1.85,.073,.075,f[0]*.82,-.025),(1.945,.079,.084,f[0],f[1]+.032),
        (2.002,.070,.071,f[0],f[1]+.037)],a.skin,32)
    with local(mat=a.cranial()):
        roundFace(a);hair(a)

# 03  衣料。以躯干曲线、自由衣边和一系列折峰定义石雕褶皱。
def patchTextured(v,m,repeatU,repeatV,rev=False,shift=0):
    h=len(v)-1;w=len(v[0])-1;uv=[]
    for j in range(h+1):
        uv.append([(i/w*repeatU+shift,j/h*repeatV)for i in range(w+1)])
    grid(v,m,rev=rev,uv=uv)
def fabric(xfun,n,m,mats,uv,rev=False,hem=None,wrap=False):
    v=[[xfun(x,y)for x in fr(n)]for y in fr(m)]
    patchTextured(v,mats,uv[0],uv[1],rev,uv[2]if len(uv)>2 else 0)
    if hem:
        for row,radius,color in hem:
            pipe(v[row],radius,color,7)
    return v
def hemEdge(point,u0,u1,t,width,color='gold',n=104,thick=.0026):
    # 平整的镶边带，两侧各压一道凸棱。
    v=[]
    for h in (t,t+width*.18,t+width*.83,t+width):
        path=[]
        for u in fr(n):
            x,y,z=point(mix(u0,u1,u),h)
            path.append((x,y-thick,z))
        v.append(path)
    grid(v,color)
    pipe(v[0],thick*1.4,'palegold',6)
    pipe(v[-1],thick,'brass',6)
def foot(a):
    # 鞋底沿中轴微向外展。脚尖在衣褶下仅露出一小段。
    for s in SIG:
        dx=s*.124+a.axis(.07)[0];dy=-.070+.024*s*a.back
        with local(dx,dy,.016,rz=s*rad(11),s=(.893,1.,.92)):
            shoe='amber' if a.j in (7,8)or a.angel else 'oak'
            turn(0,0,[(0,.060,.133,0,-.028),(.018,.069,.141,0,-.034),(.039,.066,.142,0,-.031),(.065,.062,.116,0,-.014),(.104,.054,.078,.004,.022),(.17,.045,.058,.002,.030)],shoe,22)
            for h in (.016,.062):
                pipe([(.069*x,-.031+.143*y,h-.0214*abs(y)*(h>.03))for x,y in circle(24)],.0042,'gilt',6,True,ref=(0,0,1))
            for n in range(4):
                y=-.113+.017*n
                pipe([(.051*x,y,.061+.013*(1-x*x)+.004*n)for x in [2*u-1 for u in fr(9)]],.0021,'palegold',5)
R_SHAPE=[(0,.284,.199),(.075,.294,.211),(.26,.267,.202),(.435,.248,.187),(.597,.216,.171),
(.839,.187,.153),(1.02,.168,.141),(1.181,.175,.147),(1.258,.161,.136),(1.35,.166,.133),
(1.54,.185,.137),(1.685,.201,.153),(1.748,.215,.142),(1.782,.207,.134),(1.815,.164,.109),(1.832,.114,.086),(1.842,.075,.072)]
def radius(a,z):
    rx,ry=profile(R_SHAPE,z)
    if a.angel:return rx*1.11,ry*1.095
    if a.j==7:return rx*1.115,ry*1.05
    if a.j in (8,12):return rx*.952,ry*.945
    return rx,ry
def edgeFoot(a,u):
    return (.039+.0195*sin(6*u+a.seed)+.0151*cos(11*u+.32*a.j)+
      .058*gauss((u*.98-.56*a.back)/.45)+.0151*cos(2*u-.73))
def weight(f):return (math.tanh(f*2.6)*.32+.68*f)
def pull(a,u,z):
    seed=a.seed;v=z/1.837
    # 褶带沿着膝和脚尖偏斜，低处的折峰更深。
    wave=1.29*sin(3*u+v*3.88+seed*.206)+.68*cos(4*u-v*1.13+seed)
    ph=u*12+wave+v*5.67*a.back-14*exp(-v*12)*.087
    main=.025*weight(sin(ph))+.0098*cos(2*ph+.7)+.00295*cos(3*ph+1.11)
    fine=.011*cos(17*u-3*v+a.seed)+.0042*sin(24*u-6*v+a.seed)
    skirt=(main+fine)*(.41+.67*ease((1.36-z)/.91))
    waist=(.0062*sin(46*z-3*u)+.005*cos(24*z+4*u+seed))*(.39+.61*gauss((z-1.23)/.16))
    return (skirt+waist)*ease((1.839-z)/.172)
def tunic(a):
    seed=a.seed
    def surf(u,v):
        t=(2*u-1)*pi
        t+=.035*sin(t*5+.43*a.j+v*3)-.029*sin(.43*a.j+v*3)
        hem=max(.012,edgeFoot(a,t))
        z=mix(hem,1.84-(.035 if a.angel else 0),v)
        ax,ay=a.axis(z)
        rx,ry=radius(a,z)
        f=pull(a,t,z)
        k=1-.24*ease((abs(t)-1.62)/1.03)
        kneel=gauss((t-.35*a.back)/.54)*gauss((z-.664)/.272)
        x=ax+(rx+f)*sin(t)+.017*cos(7*z+seed+2*t)*ease((.98-z)/.4)
        y=ay-(ry+f)*cos(t)*k-.042*kneel-.034*gauss((t-.43*a.back)/.64)*gauss((z-.28)/.35)
        return x,y,z
    n=128 if not opt.fast else 76
    v=fabric(surf,n,94 if not opt.fast else 55,a.robe,(8,10.5,.12*a.j),hem=[(0,.0043,'gold')])
    for idx,mat,r in [(1,'brass',.0021),(2,'gold',.0036),(-5,'gilt',.0031)]:
        pipe(v[idx],r,mat,6)
    center=a.axis(1.81)
    paths=[]
    for q in fr(5):
        row=[]
        for x in fr(64):
            t=x*tau
            z=a.bodyTop-.056-(.110-.019*q)*max(cos(t),0)**1.9+.043*q
            x0,y0=a.axis(z)
            rx,ry=radius(a,z)
            f=pull(a,t,z)+.006
            row.append((x0+(rx+f)*sin(t),y0-(ry+f)*cos(t),z))
        paths.append(row)
    grid(paths,'gilt')
    for j in (0,1,4,5):pipe(paths[j],.003 if j in (1,4)else .0055,'gold',7)
    for P in paths[3][::3]:ell(*P,.0065,'palegold',8)
    # 系带扣与束腰
    if not a.angel and a.j in (6,7,8,9,13):
        p=[]
        for dz in (-.021,0,.022):
            row=[]
            for u in fr(56):
                t=mix(-pi,pi,u);z=1.29+dz+.022*sin(2*t)
                cx,cy=a.axis(z)
                row.append((cx+(.184+pull(a,t,z))*sin(t),cy-(.158+pull(a,t,z))*cos(t),z))
            p.append(row)
        grid(p,'brass')
        pipe(p[0],.004,'gold',6);pipe(p[-1],.004,'palegold',6)
        for j,Q in enumerate(p[1][::2]):ell(*Q,(.008,.008,.012),'ruby' if j%3==0 else 'gold',9)
def cloak(a):
    # 正面披风是一张有自身上下边界的连续曲面。
    # 在肩、腰与斜挽的肘之间插值。上端因重力呈夺褶，下端形成自由悬垂的褶峰。
    j=a.j;seed=a.seed;sg=a.back
    light=a.angel
    drops=[.436,.293,.532,.377,.303,.547,.399,.586,.316,.291,.471,.512,.536,.538]
    top=drops[j]if not light else .251
    def front(u,v):
        l=(2*u-1);r=abs(l);w=sg*l
        zhigh=1.789-top*(1-r**2)**1.09-.046*w*(1-r**3)+.035*sin(l*pi+.4*seed)*(1-l*l)
        zlow=.130+a.drape*1.14+.182*w+.118*r**1.44+.046*sin(l*6.4+seed)+.013*sin(15*l+seed)
        if light:
            zhigh=1.733-.281*(1-r**2)-.099*w
            zlow=.686+.35*w+.037*sin(l*5+seed)
        elif j in (1,3,6,9):
            zlow-=.261*(1-r**2)
        elif j in (8,13):
            zlow-=.558*(1-r**1.3)
        elif j==7:zlow=.736+.265*w+.137*r**1.7+.04*sin(l*6.4+seed)
        if not light:
            if j in (0,2,5,6,7,9,11):
                zlow-=.22*ease((1-w)*.5)
                zhigh+=.100*sin(pi*u)**2
            if j in (1,3,8,12):
                zhigh+=.13*sin(pi*u)**3
        z=mix(max(.105,zlow),zhigh,v)
        z+=.014*sin(6.6*l+v*7+seed)*sin(v*pi)
        h=tau*(2.51*v+.47*r**2-.19*sg*l+.053*sin(r*5+seed))
        z+=.04*sin(h)*sin(v*pi)
        if v>.62:
            z-=(.093*r**4+.032*w)*ease((v-.62)/.38)
        if v>.84:
            z=mix(z,1.768-.059*r+.009*cos(10*l),ease((v-.84)/.16)*r**6)
        theta=l*(1.63+.066*cos(2*pi*v))
        ax,ay=a.axis(z)
        rx,ry=radius(a,z)
        # 由斜向折脊逐渐过渡到衣角的纵向折脊
        g=cos(h)+.30*cos(h*2+.86)
        jag=(.021*sin(13*l+.91*seed+2.45*v)+.013*cos(24*l+.48*seed-3.27*v)+.0041*sin(38*l-2.32*v))
        f=(.0195 if light else .0241)*g*(.49+.66*sin(pi*u)**1.28)
        f+=jag*(.357+.80*ease((.72-v)/.6)+.146*r)
        f+=.0041*sin(27*v+8*sg*l+seed)+.005*cos(47*v+4*l+seed*.69)
        tail=.040*(.14+.86*(1-v)**1.45)
        low=gauss((z-.66)/.41)*gauss((l-.24*sg)/.41)
        x=ax+(rx+.039+f+tail-.024*ease((v-.7)/.3))*sin(theta)+.013*sin(h-2*l)*sin(v*pi)-.049*sg*(1-v)**1.36
        y=ay-(ry+.067+tail+f)*cos(theta)-.037*low-.025*(1-r**2)
        return x,y,z
    n=108 if not opt.fast else 68
    v=fabric(front,n,84 if not opt.fast else 56,a.wrap,(5 if j%3 else 4,5.9,.13*j),hem=[(0,.0051,'gilt'),(-1,.0051,'gold')])
    hemEdge(front,0,1,.001,.026,n=100,thick=.0031)
    hemEdge(front,0,1,.974,.024,'gilt',n=100,thick=.0031)
    for row,color,rr in [(3,'palegold',.00245),(-5,'gold',.00255)]:pipe(v[row],rr,color,6)
    if not light:
        for k in range(2,len(v[-2])-1,4):
            p=v[-2][k];ell(p[0],p[1]-.004,p[2],.0046,'palegold'if k%3 else 'ruby',8)
    # 背面及两侧收口，仍需能从回廊侧看见披风。
    def rear(u,v):
        l=2*u-1;t=pi+l*1.846;f=abs(l)
        h=.091+.108*f+.174*a.drape+.042*cos(8*t+seed)+.021*sin(12*t+.31*j)
        z=mix(h,1.748+.023*cos(t+seed*.11),v)
        rx,ry=radius(a,z)
        x,y=a.axis(z);flute=pull(a,t,z)*1.117
        return x+(rx+.056+flute)*sin(t),y-(ry+.029+flute)*cos(t)*.94,z
    v2=fabric(rear,77,52 if not opt.fast else 28,a.wrap,(6.,8.2,.53),hem=[(0,.0056,'gilt')])
    # 肩部一宽一窄。褶脊汇入手肘的悬挂点。
    for s in SIG:
        def cascade(u,v):
            w=2*u-1
            z0=.259+.36*a.drape+.156*s*sg+.127*u+.045*sin(8.4*u+.73*seed)
            if s*sg<0:z0+=.056
            z=mix(z0,a.bodyTop-.012-.047*u,v)
            x,y=a.axis(z);rx,ry=radius(a,z)
            ph=10.77*u+1.203*seed+4*v
            fold=(.024*cos(ph)+.014*sin(18.5*u+v*5+.83*j)+.018*sin(6.76*v-3*u))
            x+=s*((rx+fold+.095-.059*v)*(.84-.36*v**4)-.024*(1-v)*w)
            y+=w*(.158+.055*(1-v))-.03+.013*sin(8*v+seed+8*u)+.63*fold
            return x,y,z
        v3=fabric(cascade,32,56 if not opt.fast else 29,a.wrap,(2.31,6.74,.54),rev=s<0,hem=[(0,.0047,'gold')])
        for c0,mat,th in [(0,'gold',.0045),(1,'gilt',.003),(-1,'brass',.004)]:
            pipe([row[c0]for row in v3],th,mat,7)
        # 袖笼上方的不规则金边。补足上臂、肩与长袍的接缝。
        def yoke(u,v):
            t=u*pi
            q=v*pi*.69
            dx=a.axis(1.76)[0]
            x=dx+s*(.099+.174*sin(t)*cos(q-.35)*.85+.026*v)
            y=-.189*cos(t)*(.73+.27*v)+.025
            z=a.bodyTop-.056+.025*sin(t)-.154*(1-cos(q))-.089*(cos(t)**2)
            z+=.011*sin(17*u+2.5*v)*sin(t)
            return x,y,z
        tabs=fabric(yoke,44,26,a.wrap,(2.88,2.022),rev=s>0,hem=[(0,.0056,'gold'),(-1,.0046,'brass')])
        # 上下表面在肩部相接的一条织带
        def strap(u,v):
            p1=front(.5+s*(.313+.177*u),1)
            p2=rear(.5-s*(.299+.165*u),1)
            x,y,z=lerp(p1,p2,v)
            z+=.024*sin(pi*v)-.047*u*u
            return x,y,z
        rows=fabric(strap,27,26,a.wrap,(1.62,1.95),rev=s<0)
        pipe([row[0] for row in rows],.0043,'gold',6)
    # 领间别针
    if not a.angel:
        for l in (-1,1):
            x,y,z=front(.5+l*.407,.966)
            ell(x,y-.016,z,(.014,.011,.018),'gilt',10)
            ell(x,y-.026,z,.0087,'ruby',10)
def veil(a):
    if not a.hood:return
    white=a.hood==2
    mat='cream' if white else a.wrap
    face=a.face
    with local(mat=a.cranial()):
        def fabric0(u,v):
            th=(2*u-1)*pi*.74
            tuck=.0027*sin(23*u+8*v)+.005*cos(17*u+1.1*v)
            return ((.154-.02*v+tuck)*sin(th)+.017*v, -.134+.349*v+.017*cos(11*u)*v+.011*cos(3*th),
                    .001+(.186-.018*v+tuck)*cos(th)-.061*v**3)
        rows=fabric(fabric0,70,28,mat,(3.6,1.8),hem=[(0,.0038,'gold'),(-1,.0033,'gilt')])
        pipe(rows[1],.003,'gilt',6)
        # 两侧头巾、宽大的肩部与翻转的前襟。
        for s in SIG:
            def fall(u,v):
                x0,y0,z0=fabric0(1 if s>0 else 0,u)
                x=s*(.265+.008*sin(13*u))+.032*cos(6*u+1.45*a.seed)
                y=(u-.5)*.37
                z=-.321-.042*cos(4.5*u)
                p,q,r=lerp((x0,y0,z0),(x,y,z),v)
                return p+.014*sin(12*u+4*v)*sin(pi*v),q-.014*sin(pi*v),r
            rows1=fabric(fall,23,18,mat,(1.8,1.7),rev=s>0)
            pipe([row[0]for row in rows1],.0047,'gold',6)
        def bib(u,v):
            t=u*2-1
            z=mix(-.361,-.203,v)+(.196-.106*v)*t*t+.017*t+.012*sin(13*v-2*t)
            x=t*(.211-.082*v)+.014*cos(8*v+t*3)
            y=-.121-.109*(1-v)+.081*t*t+.011*cos(16*v-5*u)
            return x,y,z
        scarf=fabric(bib,41,24,mat,(2.44,1.12),hem=[(0,.005,'gold'),(-1,.0042,'gold')])
        pipe(scarf[1],.0028,'gilt',6)

# 04  持物姿势。目标点为掌心，从掌心反推手腕与肘的位置。
def grasp(a,s):
    j=a.j
    if a.angel:return musicPose(a,s)
    attrs=[ # 画面左、画面右
      ((-.247,-.301,1.309,'staff'),(.247,-.295,1.286,'book')),
      ((-.244,-.325,1.134,'staff'),(.245,-.282,1.389,'book')),
      ((-.218,-.309,1.366,'book'),(.257,-.295,1.180,'staff')),
      ((-.250,-.300,1.283,'staff'),(.240,-.287,1.381,'book')),
      ((-.142,-.359,1.103,'staff'),(.153,-.360,1.603,'staff')),
      ((-.245,-.283,1.377,'book'),(.250,-.305,1.344,'staff')),
      ((-.252,-.295,1.518,'bless'),(.248,-.306,1.318,'orb')),
      ((-.252,-.275,1.293,'book'),(.100,-.267,1.517,'robe')),
      ((-.215,-.281,1.296,'cup'),(.076,-.251,1.429,'robe')),
      ((-.245,-.304,1.294,'staff'),(.241,-.307,1.381,'book')),
      ((-.229,-.291,1.313,'book'),(.261,-.311,1.338,'staff')),
      ((-.226,-.301,1.340,'book'),(.234,-.317,1.288,'staff')),
      ((-.245,-.305,1.101,'staff'),(.265,-.315,1.305,'book')),
      ((-.180,-.359,1.361,'read'),(.180,-.359,1.361,'read'))]
    return attrs[j][int(s>0)]
def armRings(a,s,path):
    # 用切线与并行移动的法架沿肘弯转动衣袖的椭圆截面
    v=curve(path,9 if not opt.fast else 5)
    points=[Vector(p[:3])for p in v];u=Vector((s,0,0))
    skin=[]
    n=48 if not opt.fast else 30
    for j,p in enumerate(points):
        t=j/(len(v)-1)
        d=(points[min(j+1,len(v)-1)]-points[max(0,j-1)]).normalized()
        w=d.cross(u)
        if w.length_squared<.0001:u,w,d=axis(points[max(j-1,0)],points[min(j+1,len(v)-1)])
        w.normalize();u=w.cross(d).normalized();r=v[j][3]
        row=[]
        for t0 in fr(n):
            angle=t0*tau;fold=.108*sin(angle*7+.13*j+a.seed)+.071*cos(5*angle+.11*j)
            tuck=(.077*cos(t*47+sin(3*angle+a.seed*3)-2*angle)+.061*sin(26*t+2*sin(angle)))*sin(pi*t)**.65
            radius=r*(1+fold*(1-.71*t)+tuck)
            q=p+u*(sin(angle)*radius)-w*(cos(angle)*radius)
            row.append(tuple(q))
        skin.append(row)
    patchTextured(skin,a.robe,3.26 if not a.angel else 3.,4.22)
    for i in (-1,-3,-4):
        pipe(skin[i],.0059 if i==-1 else .003,'gold'if i!=-3 else 'brass',6)
    for k in range(0,n,4):
        ell(*skin[-2][k],.0037,'palegold',7)
    # 袖口向里回折
    q=points[-1]
    grid([skin[-1],[tuple(q*.33+Vector(p)*.67+d*.001)for p in skin[-1]],[tuple(q*.51+Vector(p)*.49-d*.017)for p in skin[-1]]],'gilt')
def finger(path,sk,nail=False):
    rod(path,sk,10,3)
    if nail:
        x,y,z,w=path[-2]
        ell(x,y-w*.78,z,(w*.727,.00188,w*.49),'fair',9)
def palm(a,s,p,kind):
    x,y,z=p;sk=a.skin
    # 左右手以各自的小指外缘为正向。
    with local(x,y,z,s=(s,1,1)):
        if kind=='bless':
            with local(0,0,0,ry=-.22,rz=-.37):
                ell(0,0,.009,(.042,.025,.067),sk,21)
                for i in range(2):
                    dx=i*.025-.003
                    finger([(dx,.001,.032,.013),(dx+.002,-.0004,.088,.0116),(dx+.004+i*.006,-.007,.130,.0108),(dx+.005+i*.015,-.017,.160-i*.011,.0086),(dx+.005+i*.014,-.019,.167-i*.011,.002)],sk)
                for i in range(2):
                    dx=.030+i*.014
                    finger([(dx-.005,.003,.017,.014),(dx+.002,-.006,.050,.0109),(dx-.003,-.025,.061-i*.011,.0096),(dx-.015,-.032,.041-i*.007,.0088),(dx-.019,-.031,.032-i*.009,.002)],sk)
                finger([(-.017,0,-.016,.022),(-.036,-.013,.008,.016),(-.032,-.029,.035,.013),(-.002,-.038,.056,.010),(.005,-.040,.057,.0035)],sk)
        elif kind in ('book','cup','orb','read'):
            ell(.015,.016,-.026,(.054,.049,.034),sk,18)
            for i in range(4):
                v=i/3;xx=.064-i*.021
                hh=.026-(i%3-1)**2*.005
                finger([(xx,.029,-.038,.013),(xx+.008,-.008,-.043,.0125),(xx-.005,-.048,-.036,.0117),
                   (xx-.014,-.069,-.012+v*.009,.0101),(xx-.033,-.073,hh-.006,.0088),(xx-.034,-.070,hh,.0021)],sk,True)
            finger([(.035,.042,-.035,.020),(.002,.042,-.009,.016),(-.015,.038,.016,.013),(-.031,.016,.046,.012),(-.039,.013,.051,.004)],sk)
        elif kind in ('robe','pluck'):
            with local(0,0,0,ry= -.035 if kind=='robe'else -.24,rz=.064*s):
                ell(0,0,0,(.061,.025,.044),sk,18)
                for i in range(4):
                    hh=(1.5-i)*.020
                    xx=.085-.009*abs(i-1)
                    finger([(-.022,0,hh,.013),(-.048,-.011,hh+.003,.012),(-.070,-.017,hh+.012,.011),(-xx-.021,-.004,hh+.023,.0089),(-xx-.026,.001,hh+.020,.0034)],sk,True)
                finger([(.021,.008,.019,.021),(-.011,-.003,.043,.016),(-.044,.009,.061,.0125),(-.060,.019,.064,.0065)],sk)
        else:
            ell(.044,.005,-.005,(.034,.045,.051),sk,20)
            for i in range(4):
                h=.0284-i*.021
                finger([(.050,.009,h-.007,.014),(.047,-.027,h-.003,.0127),(.021,-.041,h+.003,.0126),
                  (-.010,-.042,h+.009,.0105),(-.030,-.025,h+.008,.0095),(-.031,-.011,h+.004,.006)],sk,True)
            finger([(.046,.032,-.006,.022),(.023,.043,.029,.016),(-.006,.036,.050,.013),(-.023,.014,.049,.011),(-.026,.010,.041,.0045)],sk)
def arm(a,s):
    x,y,z,kind=grasp(a,s);sg=a.j
    dx=a.axis(1.69)[0]
    q=(x,y,z)
    if kind=='bless':wrist=(x+.001*s,y+.016,z-.052)
    elif kind in ('book','cup','orb','read'):wrist=(x+.041*s,y+.046,z-.052)
    elif kind in ('robe','pluck'):wrist=(x+.064*s,y+.018,z-.012)
    else:wrist=(x+.061*s,y+.038,z-.024)
    elbow=(s*(.325 if a.angel else .297)+dx*.67,-.075,min(z-.081,1.227+.046*sin(a.seed)))
    if kind in ('bless','robe','pluck'):elbow=(s*.302+dx*.76,-.066,1.232)
    if kind=='read':elbow=(s*.283,-.035,1.251)
    anchor=(s*.185+dx,-.002,a.bodyTop-.131)
    def mid(u):return lerp(anchor,elbow,u)
    def end(u):return lerp(elbow,wrist,u)
    cuff=end(.871 if kind!='bless' else .816)
    p=[(s*.124+dx,.007,a.bodyTop-.087,.046),(*anchor,.113),(*mid(.40),.088),(*mid(.85),.105),
       (*elbow,.093),(*end(.32),.082),(*end(.7),.072),(*cuff,.064)]
    armRings(a,s,p)
    skin=a.skin
    rod([(*end(.776),.054),(*wrist,.036),(*lerp(wrist,q,.5),.037),(*q,.025)],skin,16,4)
    palm(a,s,q,kind)
def goldstar(x,y,z,r,n=6):
    pts=[]
    for j in range(n*2):
        a=j*pi/n;w=r if j%2==0 else .451*r
        pts.append((x+w*sin(a),z+w*cos(a)))
    plaque(pts,y,.003,'gold')
    ell(x,y-.003,z,.17*r,'ruby',7)
def volume(x,y,z,width,height,thick,cover='red',marker=True):
    # 书脊、封面、书口分层；文字只使用象征性线段。
    w,h,t=width,height,thick
    panel(x,y,z,w,t,h,'cream',.0038)
    for s in SIG:
        panel(x,y+s*.50*t,z,w+.012,.012,h+.013,cover,.0034)
        if marker:
            for sx in SIG:
                for sy in SIG:
                    p=x+sx*(w*.5-.019);q=z+sy*(h*.5-.019)
                    panel(p,y+s*(.5*t+.006),q,.037,.004,.035,'gilt',.0018)
                    ell(p,y+s*(.5*t+.0094),q,(.006,.004,.006),'palegold',8)
        for k in range(13):
            panel(x+s*(w*.5-.002),y+t*((k+.5)/13-.5),z,.005,.00087,h*.958,'gilt' if k%3==2 else 'amber')
    panel(x-w*.499,y,z,.017,t+.015,h+.008,cover,.005)
    for k in range(5):
        panel(x-w*.494,y,z+h*(k-2)*.205,.023,t+.018,.008,'brass',.0015)
    if marker:
        x0=x;y0=y-t*.5-.008
        for a in (.115,.124):
            pipe([(x0+(w/2-a*.36)*u,y0,z+(h*.5-a*.44)*v)for u,v in circle(28)],.0025,'gold',6,True,ref=(0,1,0))
        goldstar(x,y0,z,w*.228,8)
def handBook(a,s,p):
    x,y,z=p
    cover=['wine','ochre','blackwood','red','green','wine','garnet','cream','gilt','red','wine','indigo','red','blue'][a.j]
    with local(x-.016*s,y+.003,z+.096,rx=rad(-15),ry=s*rad(13 if a.j!=5 else 21),rz=s*rad(19 if a.j not in (5,7)else 36)):
        volume(0,0,0,.157,.238,.078,cover)
def bookOpen(a):
    # 多马手中的展卷打开到两个相对的书页。
    with local(0,-.336,1.409,rx=rad(-31)):
        for s in SIG:
            with local(0,0,0,rz=s*rad(13)):
                panel(.092*s,.012,0,.185,.038,.243,'cream',.004)
                panel(.094*s,-.014,.001,.198,.018,.261,'wine',.003)
                for q in SIG:
                    panel(s*.092,-.024,q*.106,.142,.004,.005,'gold')
                for i in range(13):
                    panel(.092*s,.0315,.089-i*.014,.11+.019*sin(2*i+s),.0018,.0029,'oak')
                panel(s*.043,.032,.086,.022,.002,.028,'red')
        for z in (-.099,.085):
            panel(0,-.031,z,.035,.015,.012,'gold',.002)
        panel(0,-.012,0,.021,.066,.263,'brass',.007)
def staff(a,s,p):
    x,y,z=p;kind=a.tool
    if kind in ('knots','pilgrim','cross','club','saw'):
        h={'knots':1.953,'pilgrim':1.872,'cross':1.935,'club':1.347,'saw':1.256}[kind]
        r=.021 if kind!='club'else .031
        vv='brown' if kind in ('knots','pilgrim','club')else 'blackwood'
        turn(x,y,[(.135,r*.70),(.21,r),(.23,r*.82),(.92,r*.91),(1.108,r), (h,r*.87)],vv,14)
        for ht in (.212,h-.099,h-.009):
            turn(x,y,[(ht,r),(ht+.004,r*1.4),(ht+.021,r*1.4),(ht+.027,r)],'gold',16)
        if kind=='knots':
            rod([(x,y,h-.104,.022),(x-.013,y,h-.033,.020),(x+.037,y,h+.037,.021),
                 (x+.032,y,h+.091,.017),(x+.013,y,h+.109,.009)],'brown',12)
            rod([(x-.002,y,h-.028,.021),(x-.026,y,h+.006,.018),(x-.062,y,h+.057,.021)],'brown',10)
            for i in range(10):
                u=2.62*i;hh=.344+i*.15
                if abs(hh-z)<.1:continue
                stem((x,y,hh),(x+.037*cos(u),y+.037*sin(u),hh+.064),.0115,'brown',8,.009)
        elif kind=='pilgrim':
            for ht in (.374,h-.221,h+.035):ell(x,y,ht,.041,'brass',16)
            ell(x,y,h+.058,.021,'gold',16)
        elif kind=='cross':
            with local(x,y,h-.056):
                panel(0,0,.012,.034,.027,.311,'cream',.004)
                panel(0,0,.054,.223,.027,.034,'cream',.004)
                for p0,q0 in [(-.111,.054),(.111,.054),(0,.153)]:
                    ell(p0,0,q0,.028,'gold',14)
                goldstar(0,-.015,.054,.041)
        elif kind=='club':
            turn(x,y,[(.265,.034),(.301,.052),(.382,.054),(.902,.032),(1.021,.024)],'brown',12,sm=False)
            ell(x,y,h,.036,'oak',12)
        elif kind=='saw':
            # 直身长锯，锯齿有实际厚度。
            pts=[(x-.042,.419),(x+.027,.410),(x+.031,1.073),(x-.054,1.079)]
            for i in reversed(range(42)):
                pts.extend([(x-.055,.422+i*.0152+.0152),(x-.072,.422+i*.0152+.005)])
            plaque(pts,y-.024,.013,'silver')
            panel(x+.014,y,1.073,.116,.061,.079,'oak',.017)
            panel(x+.015,y,.393,.127,.061,.079,'oak',.017)
    elif kind=='axe':
        # 斧刃朝外，前后设磨口。
        with local(x,y,z,ry=-.557,rz=rad(7)):
            stem((0,0,-.313),(0,0,.289),.024,'oak',12,.021)
            arc=[(-.217+.028*(i/16*2-1)**2,.244+(i/16-.5)*.250)for i in range(17)]
            outline=[(.047,.259),(.047,.159),(-.038,.154),(-.111,.170)]+arc+[(-.087,.309),(-.022,.263)]
            plaque(outline,0,.028,'silver')
            plaque(arc+[(x+.019,z)for x,z in reversed(arc)],-.015,.003,'cream')
            panel(0,0,.204,.095,.060,.115,'dark',.014)
            ell(0,-.03,.214,.017,'gilt',12)
    elif kind in ('sword','knife'):
        with local(x,y,z,ry=.061 if kind=='sword'else -.21,rz=.14):
            stem((0,0,-.118),(0,0,.13),.024,'oak',14)
            for i in range(11):
                ring(0,0,-.091+i*.018,.024,.0026,'brass',18,6,'xy')
            ell(0,0,-.132,(.032,.032,.044),'gold',14)
            s1=kind=='sword';h=.602 if s1 else .391
            panel(0,0,.116,.191 if s1 else .099,.047,.032,'gilt',.009)
            for s0 in SIG:ell(s0*(.102 if s1 else .055),0,.116,.018,'gold',12)
            pts=[(-.037,.121),(-.020,h-.057),(0,h),(.021,h-.068),(.036,.121)]if s1 else [(-.034,.119),(-.043,h-.058),(-.026,h),(.028,h-.041),(.033,.12)]
            plaque(pts,0,.018,'silver')
            plaque([(-.026,.122),(0,h-.012),(.001,.122)],-.010,.003,'shell')
    elif kind=='keys':
        for i in SIG:
            with local(x+.003*i,y-.006*i,z-.025,ry=i*.141,rz=-.17*i):
                ring(0,0,.077,.043,.009,'gold',23,8)
                for s0 in SIG:ring(s0*.014,0,.078,.014,.0048,'brass',13,6)
                stem((0,0,.047),(0,0,-.255),.010,'gold',10)
                for t in (-.253,-.192,-.052,.027):
                    turn(0,0,[(t-.005,.011),(t,.017),(t+.006,.015),(t+.011,.011)],'palegold',10)
                panel(i*.029,0,-.221,.049,.014,.041,'gold',.0021)
                for dz in (-.013,.013):panel(i*.058,0,-.221+dz,.023,.016,.015,'gilt')
def attributes(a):
    if a.angel:return instrument(a)
    for s in SIG:
        x,y,z,kind=grasp(a,s)
        if kind=='book':handBook(a,s,(x,y,z))
        elif kind=='staff':staff(a,s,(x,y,z))
        elif kind=='orb':
            with local(x-.006,y,z+.067):
                ell(0,0,0,(.075,.075,.076),'aqua',24)
                ring(0,0,0,.075,.005,'gold',32,8,'xy')
                with local(rx=pi/2):ring(0,0,0,.075,.005,'gold',32,8,'xy')
                with local(ry=pi/2):ring(0,0,0,.075,.005,'gold',32,8)
                ell(0,0,.077,.013,'gold',12)
                panel(0,0,.122,.012,.012,.073,'gold',.002)
                panel(0,0,.133,.052,.013,.013,'gold',.002)
        elif kind=='cup':
            turn(x,y,[(z-.017,.045),(z-.002,.068),(z+.012,.066),(z+.028,.049),(z+.054,.054),(z+.066,.069),
              (z+.122,.066),(z+.131,.077),(z+.149,.069),(z+.159,.051),(z+.180,.018)],'gold',28)
            for h,r in ((.014,.063),(.069,.069),(.124,.075),(.145,.074)):
                ring(x,y,z+h,r,.004,'palegold',24,6,'xy')
            ell(x,y,z+.187,.017,'gilt',12)
            for n,(u,v)in enumerate(circle(9)):
                ell(x+.067*u,y+.067*v,z+.097,(.009,.009,.016),'ruby' if n%2 else 'jade',10)
    if a.tool=='read':bookOpen(a)
    if a.tool=='x':
        for d in SIG:
            with local(.006,-.342-.02*d,1.353,ry=.539*d):
                panel(0,0,0,.063,.041,1.139,'cream',.007)
                for l in SIG:
                    panel(l*.025,-.020,0,.007,.004,1.139,'gold',.001)
                    panel(0,0,l*.548,.067,.053,.039,'gilt',.004)
    if a.tool=='pilgrim':
        with local(a.axis(1.57)[0],-.294,1.554,rx=.254):
            v=[]
            for k in range(12):
                th=(k/11-.5)*1.854
                rod([(0,0,-.071,.0031),(.068*sin(th),-.021,-.064+.070*cos(th),.007),
                      (.111*sin(th),-.012,-.076+.127*cos(th),.0101),(.118*sin(th),0,-.073+.135*cos(th),.0037)],'palegold',7)
            ell(0,.002,-.016,(.083,.019,.059),'shell',17)
            goldstar(0,-.017,-.067,.018)

# 05  承雕托座与铭带。字形按独立折线骨架排绕柱面，铭文取现代识别用名。
LATIN=['THADDÆVS','MATTHIAS','SIMON','BARTHOLOMÆVS','ANDREAS','PETRVS','CHRISTVS','MARIA',
       'IOHANNES','IACOBVS MAIOR','PAVLVS','PHILIPPVS','IACOBVS MINOR','THOMAS']
GLYPHS={
 'A':['06 20 46','15 35','06 16','36 46'],
 'Æ':['06 20 26 46','20 40','14 24','23 33'],
 'B':['06 00 30 41 42 33 03','33 44 45 36 06'],
 'C':['41 30 10 01 05 16 36 45'],
 'D':['00 20 41 45 26 06 00'],
 'E':['40 00 06 46','03 33','31 40','46 45'],
 'H':['00 06','40 46','03 43','00 10','30 40','06 16','36 46'],
 'I':['20 26','00 40','06 46'],
 'J':['00 40','30 35 26 16 05'],
 'L':['00 06 46 45','00 10'],
 'M':['06 00 23 40 46','06 16','36 46'],
 'N':['06 00 46 40'],
 'O':['01 10 30 41 45 36 16 05 01'],
 'P':['06 00 30 41 42 33 03','06 16'],
 'R':['06 00 30 41 42 33 03','23 46','06 16'],
 'S':['41 30 10 01 02 13 33 44 45 36 16 05'],
 'T':['01 00 40 41','20 26','16 36'],
 'V':['00 26 40','00 10','30 40'],
 'X':['00 46','40 06'],
 ' ':[]}
def inscription(x,y,z,R,name,color='palegold'):
    text=name.replace('Æ','AE')
    spacing=min(.042,.416/len(text))
    for j,c in enumerate(text):
        base=(j-len(text)*.5+.5)*spacing/R
        for stroke in GLYPHS[c]:
            pts=[]
            for q in stroke.split():
                dx,dz=int(q[0]),int(q[1])
                t=base+(dx-2)*spacing/(7*R)
                pts.append((x+R*sin(t),y-R*cos(t),z+(3-dz)*.009))
            for p,q in zip(pts,pts[1:]):stem(p,q,.00203,color,6)
            for p in (pts[0],pts[-1]):ell(*p,.00283,color,6)
def garland(a,idx,dx):
    n0=(a.j+idx)%5
    # 中脉、小叶和紧卷叶尖
    v=curve([(0,-.016,.010),(-.009,-.022,.056),(.009,-.072,.114),(.051,-.098,.169),(.058,-.079,.203)],4)
    pipe(v,[.0145-.0091*t for t in fr(len(v)-1)],'gilt',7)
    for s in SIG:
        for j in range(3):
            x=s*(.009+.0075*j);h=.041+.036*j;w=.027-.001*j
            v=-.023-.028*j
            start=[(-.008,-.020,.041),(-.004,-.040,.077),(.009,-.072,.114)][j]
            stem(start,(x,v,h),.0062,'gilt',7,.0045)
            with local(x,v,h,rx=-.149,ry=s*(.921-.108*j+.079*cos(n0)),rz=s*.13,s=.88+.115*sin(idx+3*j)):
                leaf([(0,.001,0,.004,.002),(.005,-.005,.034,w*.66,.009),(.006,-.017,.059,w,.017),
                   (.013,-.037,.088,w*.70,.009),(.006,-.052,.110,.002,.002)],'gold' if j!=1 else 'gilt',6,'palegold',.0018)
                for t in (-1,1):
                    rod([(.006,-.031,.052,.0018),(.013+t*.011,-.032,.055,.0012),
                         (.013+t*.017,-.033,.069,.0002)],'palegold',5,2)
    rod([(.040,-.078,.132,.008),(.061,-.11,.173,.013),(.050,-.125,.207,.013),
         (.031,-.126,.224,.009),(.012,-.106,.214,.006),(.022,-.098,.200,.004)],'gold',7)
def dove(s,mat):
    ell(0,0,0,(.045,.031,.034),mat,15)
    ell(s*.036,-.015,.024,(.025,.026,.024),mat,14)
    ell(s*.043,-.036,.026,.004,'ebony',7)
    stem((s*.051,-.022,.023),(s*.076,-.025,.014),.0095,'brass',8,.0008)
    with local(rx=-.056,ry=s*1.898):
        leaf([(0,-.02,-.031,.001,.002),(0,-.027,.009,.020,.011),(.009,-.029,.068,.004,.002)],'palegold',6,'gilt')
    for i in range(3):
        stem((-s*.018,.0,.002),(-s*(.069+.012*i),.012*i,-.020+.008*i),.0113,'gold',8,.0037)
    for i in SIG:
        stem((.013*i,0,-.019),(.018*i,-.011,-.058),.0037,'brass',6)
def console(a):
    j=a.j;off=pi/8
    # 背块直接伸入柱束。
    panel(0,.274,5.342,.433,.47,.222,'basalt',.038)
    turn(0,0,[(4.968,.151),(4.985,.181),(5.095,.181),(5.111,.193),(5.131,.182),
        (5.183,.219),(5.218,.267),(5.259,.281),(5.299,.332),(5.366,.362),(5.404,.393)],'red',32,sm=False)
    for z,r,k in ((4.972,.159,'brass'),(4.986,.182,'gold'),(5.085,.184,'palegold'),(5.113,.194,'gold')):
        turn(0,0,[(z-.003,r),(z,r+.0048),(z+.006,r+.004),(z+.011,r)],k,32)
    inscription(0,0,5.04,.183,LATIN[j])
    for i,(u,v) in enumerate(circle(11)):
        with local(.227*u,.227*v,5.134,rx=0,rz=i*tau/11,s=(1.,1.10,.963+.052*sin(i+j))):
            # 基座下方与叶簇之间保留凹槽，叶尖凸出阴影。
            stem((0,.066,.018),(0,-.022,.013),.015,'brass',8,.014)
            with local(rx=.451):garland(a,i,.1)
    for i,(x,y)in enumerate(circle(11,.13)):
        with local(.230*x,.23*y,5.131,rx=0,rz=.13+i*tau/11):
            rod([(-.014,.073,-.015,.007),(0,0,-.013,.0068),(.022,-.037,.049,.009),(.071,-.055,.069,.0061),
                 (.109,-.057,.108,.0031)],'gilt',6)
            for k in range(4):
                pos=(.061+.013*k,-.086-.011*k,.071+.031*k)
                stem((.070+.013*k,-.054-.002*k,.074+.021*k),pos,.004,'gold',6,.003)
                if k:stem((.061+.013*(k-1),-.086-.011*(k-1),.071+.031*(k-1)),pos,.0036,'brass',5)
                ell(*pos,.011 if j!=13 else .014,'palegold',8)
    if j==13:
        for s in SIG:
            with local(s*.090,-.363,5.284,rx=-.16,rz=-.29*s):
                stem((0,.101,-.021),(0,.004,.002),.017,'gilt',8)
                dove(-s,'gold')
        rod([(0,-.288,5.325,.014),(0,-.377,5.304,.008),(0,-.378,5.253,.005)],'gilt')
        for i in range(4):
            for j0 in range(4-i):
                ell(.023*(j0-1.5+.5*i),-.379,5.275-.021*i,.013,'ruby',9)
    # 叠涩刃线的八角台盘，红底层外加金色带。
    bands=[
      (5.337,.370,.398,.032,'gold'),(5.365,.398,.411,.026,'red'),
      (5.386,.411,.432,.028,'brass'),(5.409,.432,.449,.034,'gold'),
      (5.438,.448,.407,.031,'wine'),(5.459,.407,.415,.035,'red'),
      (5.487,.415,.432,.022,'gilt'),(5.503,.432,.472,.028,'gold'),
      (5.529,.471,.473,.076,'ochre'),(5.602,.477,.468,.015,'palegold'),
      (5.615,.466,.438,.031,'green'),(5.644,.439,.412,.015,'malachite')]
    for z,r,t,h,m in bands:
        turn(0,0,[(z,r),(z+.003,r+.0025),(z+h-.003,t+.0025),(z+h,t)],m,8,off,False)
    for i in range(8):
        with local(rz=i*pi/4):
            for x in (-.109,0,.109):
                goldstar(x,-.441,5.566,.0297,8 if (j+i)%2==1 else 6)
                for k in range(4):
                    u=pi*.25+k*pi*.5
                    ell(x+.0231*cos(u),-.437,.0231*sin(u)+5.567,.0043,'palegold',7)
                ell(x,-.383,5.468,(.029,.007,.013),'gold',8)
            ell(.161,-.437,5.566,.014,'jade',9)
    # 石座与脚底间的落差由起伏的绿色岩面接实。
    turn(0,0,[(5.647,.414),(5.658,.401),(5.676,.369)],'green',16,0,False)
    for k,(x,y)in enumerate(circle(17,.03)):
        ell(x*.343,y*.343,5.656,(.058,.068,.032+.018*cos(k*5.1+j)),'malachite',9)

# 06  悬空华盖、微型楼阁与塔刹。尖拱由两个半径相同的圆弧相切于起拱线。
def archLine(w,z,rise,tops=12,legs=0):
    hw=w*.5
    r=(rise**2+hw**2)/(2*hw);dx=hw-r
    a=atan2(rise,-dx)
    right=[(dx+r*cos(t*a),z+r*sin(t*a))for t in fr(tops)]
    if legs:right=[(hw,z-legs)]+right
    return [(-x,h)for x,h in right]+list(reversed(right[:-1]))
def goldRail(line,y,r,color='gold',n=6):
    pipe([(x,y,z)for x,z in line],r,color,n,ref=(0,1,0))
def archFace(line,y,depth,top,color):
    v=[];face=[]
    for i,(x,z)in enumerate(line):
        v.extend([(x,y,z),(x,y,top),(x,y+depth,z),(x,y+depth,top)])
        if not i:continue
        k=(i-1)*4
        face.extend([(k,k+4,k+5,k+1),(k+2,k+3,k+7,k+6),
                     (k+1,k+5,k+7,k+3),(k,k+2,k+6,k+4)])
    face.extend([(0,1,3,2),(len(v)-4,len(v)-2,len(v)-1,len(v)-3)])
    G.put(v,face,color)
def fleuron(x,y,z,h,m='gold'):
    with local(x,y,z,s=h):
        turn(0,0,[(-.05,.079),(.24,.137),(.36,.084),(.50,.087),(.63,.161),(.76,.087),(.84,.121),(1.,.013)],m,7,sm=False)
        for angle in (0.,pi*.5,pi,pi*1.5):
            with local(rz=angle):
                rod([(0,0,.13,.068),(0,-.174,.32,.092),(0,-.232,.46,.074),
                  (0,-.151,.50,.043),(0,-.12,.48,.022)],m,5,2,sm=False)
def smallPinnacle(x,y,z,h,m='gold'):
    with local(x,y,z,s=h):
        turn(0,0,[(0,.114),(.087,.143),(.132,.117),(.312,.104),(.348,.133),(.365,.117),
                  (.85,.024),(.86,.031)],m,6,pi*.16667,False)
        for k in (-1,1):
            for i in range(4):
                f=1.-.155*i
                x0=k*.090*f;z0=.417+i*.106
                stem((x0,0,z0),(k*.143*f,0,z0+.055),.043*f,'palegold',5,.016,False)
        turn(0,0,[(.806,.032),(.853,.072),(.901,.033),(.934,.049),(1,.006)],'palegold',6,0,False)
def petalKnot(x,y,z,r,n=4,fill='jade'):
    with local(x,y,z,s=r):
        stem((0,-.03,0),(0,.146,0),.914,fill,20)
        ring(0,-.002,0,.944,.064,'gold',22,5)
        ring(0,-.084,0,.601,.047,'brass',16,5)
        phi=np.arange(n*9)*tau/(n*9)
        v=[((.577+.224*cos(n*u))*sin(u),-.121,(.577+.224*cos(n*u))*cos(u))for u in phi]
        pipe(v,.052,'palegold',5,True,ref=(0,-1,0))
        ell(0,-.1,0,.166,'amber',8)
def pendant(z,r=.432):
    turn(0,-r,[(z-.086,.006),(z-.051,.022),(z-.021,.031),(z+.012,.020),(z+.047,.034),
        (z+.088,.026),(z+.131,.044),(z+.191,.037),(z+.338,.043),(z+.393,.033),(z+.436,.024)],'gold',8,pi/8,False)
    for a,h in enumerate((-.038,.018,.084,.16,.243,.328)):
        b=.033 if a<3 else .047
        turn(0,-r,[(z+h-.005,b*.73),(z+h,b),(z+h+.008,b*.95),(z+h+.016,b*.78)],'red'if a%2 else 'gilt',8,0,False)
    for i in (-1,1):ell(.023*i,-r-.014,z+.031,(.0116,.016,.018),'gold',8)
def fieldArch(a,k,front=True):
    # 每一面以自己的局部立面坐标绘制，拱腹、内券、外券和三叶饰分开。
    j=a.j;accent='red' if (j+k)%2 else 'jade'
    w=.322;line=archLine(w,.075,.239,12)
    archFace(line,.002,.072,.527,'gilt')
    for dd,ds,r,col in [(.001,.000,.012,'brass'),(.024,.008,.0073,'gold'),(.040,.022,.0061,'palegold'),(.056,.035,.0072,'red')]:
        q=archLine(w+dd,.076,.239+ds,12)
        goldRail(q,-.011-dd*.31,r,col)
    for s in SIG:
        arc=curve([(.155*s,.072),(.131*s,.143),(.081*s,.167),(.075*s,.213),(.030*s,.258),(0,.263)],3)
        goldRail(arc,-.007,.0084,'gold')
        ell(.082*s,-.009,.176,.012,'palegold',8)
    # 山花留出内侧彩色底层，金边凸起。
    apex=.567 if j not in (6,7)else .623
    pts=[(-.168,.193),(0,apex),(.168,.193),(.129,.240),(.072,.319),(0,.361),(-.072,.319),(-.129,.240)]
    plaque(pts,-.024,.016,accent)
    for s in SIG:
        edge=[(0,apex),(.183*s,.196)]
        goldRail(edge,-.035,.0102,'gold')
        goldRail([(0,apex-.051),(.146*s,.241)],-.034,.0040,'palegold')
        for i in range(4):
            t=.195+i*.20
            x=.183*s*t;z=mix(apex,.196,t)
            rod([(x,-.034,z,.007),(x+.025*s,-.041,z+.016,.010),
               (x+.018*s,-.044,z+.030,.005)],'gold',6,2)
    fleuron(0,-.042,apex-.007,.099)
    petalKnot(0,-.032,.406+.017*(j in (6,7)),.044,3,'indigo')
    # 小滴水嘴与角架
    if j<3 or j>10:
        with local(.16,-.017,.274,rz=.127):
            rod([(0,.033,.028,.014),(.008,-.028,.009,.016),(.013,-.071,.015,.0134)],'brass',6,3)
            ell(.013,-.068,.019,.018,'gold',8)
            for s in SIG:
                stem((.013+s*.008,-.063,.022),(.013+s*.014,-.053,.044),.006,'gold',5,.001)
def roofBand(a):
    j=a.j
    with local(0,-.006,7.995):
        panel(0,.267,.424,.382,.397,.216,'shell',.024)
        turn(0,0,[(.335,.056),(.412,.189),(.504,.374),(.542,.441),(.568,.417)],'brass',8,pi/8,False)
        # 悬拱下可见八条肋，从滴珠奔向中央拱心。
        for k in range(8):
            th=tau*k/8
            with local(rz=th):
                with local(0,-.398,0):fieldArch(a,k)
            with local(rz=th+pi/8):
                pendant(0)
                rod([(0,-.432,.106,.021),(0,-.394,.229,.021),(0,-.264,.318,.016),
                 (0,-.125,.349,.013),(0,0,.361,.015)],'gold',7,3)
                turn(0,-.443,[(.306,.028),(.331,.035),(.654,.028)],'red',6,0,False)
                smallPinnacle(0,-.443,.548,.284)
        petalKnot(0,-.026,.334,.031,4,'red')
        ell(0,0,.322,(.061,.061,.027),'gold',12)
        for k in range(3):
            z=.513+.023*k;r=.446-.008*k
            turn(0,0,[(z,r-.009),(z+.005,r),(z+.019,r-.002),(z+.024,r-.014)],['gilt','red','gold'][k],8,pi/8,False)
def littleWindow(width,height,accent,opening=True):
    h=min(height*.44,width*.886)
    z=height-h
    line=archLine(width,z,h,9)
    if opening:archFace(line,.00,.025,height+.009,'gilt')
    else:
        pt=[(-width*.5,0)]+line+[(width*.5,0)]
        plaque(pt,.009,.014,accent)
    for k,r,m in ((.0,.0063,'gold'),(.013,.0038,'palegold')):
        q=archLine(width+k,z,h+k*.41,8,z)
        goldRail(q,-.011-k,r,m)
    if width>.117:
        for c in SIG:
            q=archLine(width*.451,z-h*.118,h*.537,6,z-h*.118)
            goldRail([(x+width*.241*c,t)for x,t in q],-.01,.0038,'brass')
        petalKnot(0,-.014,z+h*.601,h*.148,3,'jade')
    for s in SIG:stem((s*(width*.5+.021),.0,0),(s*(width*.5+.021),.0,height),.0099,'gold',8)
def upperChurch(a):
    j=a.j
    with local(0,-.006,8.56):
        # 中央灯龛。对西蒙像，用两层环绕式开窗鼓座表示特里尔圣母堂式楼阁。
        isTrier=j==2
        layers=2 if isTrier else 1
        accent=['red','indigo','dark','wine','azure','jade','ochre','red','red','wine','indigo','jade','red','blue'][j]
        if accent=='azure':accent='blue'
        step=.442 if isTrier else .858
        for l in range(layers):
            radius0=.292-.035*l
            with local(z=step*l):
                if not isTrier:
                    turn(0,0,[(-.011,radius0+.009),(.032,radius0),(.532,radius0),(.749,.241),(.856,.186)],accent,8,pi/8,False)
                else:
                    turn(0,0,[(-.011,.122),(.026,.105),(step-.041,.101),(step,.122)],'dark',8,pi/8,False)
                turn(0,0,[(0.,radius0+.058),(.011,radius0+.066),(.026,radius0+.055),(.042,radius0+.063)],'gold',8,pi/8,False)
                for k in range(8):
                    th=tau*k/8
                    high=(k+j)%2==0
                    with local(rz=th):
                        rr=((.28 if high else .254)-l*.031)
                        w=.130 if isTrier else .141
                        h=.342 if isTrier else (.643 if high else .561)
                        with local(0,-rr,.048):
                            littleWindow(w,h,'dark' if isTrier else accent,isTrier)
                            if not isTrier:
                                y0=h+.069
                                plaque([(-.102,h-.053),(0,y0),(.102,h-.053)],-.008,.018,'red' if high else 'malachite')
                                goldRail([(-.111,h-.061),(0,y0+.011),(.111,h-.061)],-.023,.007,'gold')
                                goldstar(0,-.026,h-.011,.034)
                                smallPinnacle(0,-.012,y0-.007,.156)
                        if not isTrier:
                            # 方形或十字形偏殿。
                            if high:
                                with local(0,-.331,.029):
                                    if j%3==0:
                                        panel(0,.037,.157,.137,.076,.316,accent)
                                        littleWindow(.066,.284,'wine',False)
                                    else:
                                        turn(0,0,[(0,.065),(.069,.077),(.253,.059),(.312,.065)],'red',8,pi/8,False)
                                        for q in range(5):
                                            with local(rz=-1.57+q*pi/4):stem((0,-.065,.016),(0,-.065,.303),.0055,'palegold',5)
                                    smallPinnacle(0,0,.273,.265)
                    with local(rz=th+pi/8):
                        t=.338-.030*l
                        height=step*.725
                        turn(0,-t,[(.024,.035),(.051,.041),(.062,.028),(height-.032,.027),(height,.038)],'gold',8,pi/8,False)
                        for h0 in [.061,height-.074,height-.018]:
                            turn(0,-t,[(h0,.039),(h0+.009,.041),(h0+.017,.035)],'wine',8,pi/8,False)
                        smallPinnacle(0,-t,height-.013,.151 if isTrier else .254,'gilt')
                turn(0,0,[(step-.068,radius0-.049),(step-.031,radius0+.007),(step,radius0+.025)],'gold',8,pi/8,False)
                turn(0,0,[(step-.042,radius0),(step-.023,radius0+.017),(step-.013,radius0+.009)],'red',8,pi/8,False)
        # 顶部落脚处略收进。
        turn(0,0,[(.846,.234),(.886,.285),(.903,.274),(.933,.201),(.951,.225),(.968,.207)],'gilt',8,pi/8,False)
        turn(0,0,[(.951,.227),(.967,.214),(.983,.20)],'green',8,pi/8,False)
def canopySpire(a):
    with local(0,-.006,9.5):
        turn(0,0,[(0,.223),(.041,.242),(.069,.229),(.113,.181),(.902,.051),(.960,.038)],'indigo' if a.j==6 else 'blue',8,pi/8,False)
        for i in range(8):
            with local(rz=tau*i/8+pi/8):
                stem((0,-.207,.083),(0,-.042,.942),.017,'gold',8,.009)
                for k in range(12):
                    t=k/12
                    x=mix(-.207,-.042,t);z=.093+k*.066
                    r=.019-.007*t
                    rod([(0,x,z,r*.65),(0,x-.020,z+.017,r),(0,x-.025,z+.039,r*.741),
                         (0,x-.010,z+.044,r*.47)],'gold',6,2)
        turn(0,0,[(.897,.046),(.921,.067),(.965,.067),(.980,.049)],'gilt',8,pi/8,False)
        fleuron(0,0,.948,.278)

# 07  十二位乐师。只塑造乐器的形体，弦、音孔与管列用于辨认器类。
def mouthPoint(a):
    return tuple(a.cranial()@Vector((0,-.119,-.083)))
def windPoints(a):
    p=mouthPoint(a)
    return p,((.263,-.606,1.093) if a.inst=='shawm'else(.014,-.425,1.426))
def stringPlane(a):
    # 音箱中心、倾斜角和前表面
    poses={
      'fiddle':(-.074,1.533,-.395,-.309),'fiddle2':(.016,1.613,.627,-.330),
      'citole2':(-.131,1.487,-.255,-.336),'citole':(-.116,1.431,-.461,-.315),
      'gittern':(-.110,1.452,-.38,-.329)}
    x,z,ang,y=poses[a.inst]
    return tr3(x,y,z,ry=ang)
def musicPose(a,s):
    code=a.inst
    if code=='shawm':
        p,q=windPoints(a)
        return (*lerp(p,q,.346 if s<0 else .622),'staff')
    if code in ('gittern','citole','citole2','fiddle','fiddle2'):
        box=stringPlane(a)
        if s>0:return (*tuple(box@Vector((.350,-.018,.002))),'staff')
        if code=='fiddle':return (-.244,-.409,1.162,'staff')
        if code=='fiddle2':return (-.291,-.418,1.343,'staff')
        return (*tuple(box@Vector((-.026,-.078,-.008))),'pluck')
    poses={
      'harp':((-.091,-.348,1.484,'pluck'),(.135,-.334,1.460,'staff')),
      'drum':((-.049,-.434,1.426,'pluck'),(.257,-.287,1.582,'staff')),
      'bells':((-.191,-.329,1.565,'staff'),(.191,-.329,1.425,'staff')),
      'bagpipe':((-.107,-.363,1.421,'staff'),(.062,-.466,1.277,'staff')),
      'organ':((-.105,-.424,1.421,'pluck'),(.238,-.298,1.491,'staff')),
      'psaltery':((-.203,-.409,1.479,'pluck'),(.209,-.403,1.521,'pluck'))}
    return poses[code][int(s>0)]
def windTube(start,end,wide=1.0,bell=True):
    d=Vector(end)-Vector(start);l=d.length
    ob=Matrix.Translation(start)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
    with local(mat=ob):
        q=wide
        turn(0,0,[(0,.011*q),(.024,.018*q),(.084*l,.011*q),(.165*l,.024*q),(.554*l,.019*q),
             (.772*l,.024*q),(.829*l,.031*q),(.864*l,.036*q),(.931*l,.039*q),(l,.064*q)],'gold'if bell else 'oak',16)
        for t,r in [(.117,.02),(.143,.025),(.174,.028),(.767,.029),(.821,.033),(.966,.057)]:
            h=t*l;r*=q
            turn(0,0,[(h-.006,r),(h,r+.004),(h+.006,r)],'palegold',14)
        if bell:
            stem((0,0,l),(0,0,l+.0009),.056*q,'dark',18)
            ring(0,0,l,.063*q,.0047,'palegold',21,7,'xy')
        for t in fr(6):
            z=(.215+t*.513)*l
            ell(0,-.020*q,z,(.005*q,.0021,.0062*q),'dark',8)
def lute(a):
    code=a.inst
    bow=code.startswith('fiddle')
    with local(mat=stringPlane(a)):
        if bow:
            half=[(-.197,.000),(-.191,.053),(-.144,.104),(-.070,.115),(-.004,.087),
                  (.051,.077),(.101,.09),(.156,.075),(.186,.022)]
        elif code=='gittern':
            half=[(-.188,.000),(-.174,.067),(-.111,.126),(-.016,.144),(.065,.117),(.122,.076),(.174,.043)]
        elif code=='citole':
            half=[(-.184,0),(-.171,.084),(-.123,.121),(-.032,.098),(.045,.129),(.086,.124),(.184,.035)]
        else:
            half=[(-.180,0),(-.155,.121),(-.103,.129),(-.058,.087),(.008,.071),(.105,.119),(.166,.031)]
        outline=curve(half,4)
        path=outline+[(x,-y)for x,y in reversed(outline[1:])]
        if code=='gittern':ell(-.021,.024,0,(.172,.097,.137),'brass',21)
        plaque(path,.021,.065,'brass')
        plaque(path,-.018,.015,'gold')
        goldRail(path+[path[0]],-.026,.0055,'palegold')
        goldRail(path+[path[0]],.045,.006,'oak')
        panel(.299,-.002,0,.345,.047,.062,'ochre',.008)
        panel(.276,-.032,.0,.381,.014,.048,'gilt',.003)
        panel(.492,.006,.0,.109,.050,.076,'gold',.008)
        panel(.489,-.022,0,.066,.008,.021,'oak',.003)
        if bow:
            for s in SIG:
                v=curve([(-.035,.064*s),(-.019,.051*s),(.028,.055*s),(.038,.046*s),(.032,.038*s)],4)
                goldRail(v,-.029,.006,'blackwood')
        else:
            petalKnot(.025,-.032,0,.056,6,'blackwood')
            for t in (-1,1):goldstar(-.088,-.028,.072*t,.024,6)
        # 琴桥、弦枕及弦轴
        panel(-.105,-.036,0,.024,.026,.120,'oak',.004)
        panel(.022,-.045,0,.010,.027,.086,'cream',.002)
        panel(.453,-.039,0,.008,.018,.076,'cream',.002)
        for t in fr(4 if bow else 5):
            u=(t-.5)
            pipe([(-.143,-.034,.085*u),(-.107,-.052,.095*u),(.023,-.061,.075*u),(.452,-.048,.049*u),(.502,-.036,.053*u)],.00194,'palegold',5)
        for j in range(6):
            z=1 if j%2 else -1
            x=.461+.013*j
            stem((x,.005,.015*z),(x,.007,.061*z),.0065,'oak',7)
            ell(x,.006,.061*z,(.014,.011,.011),'gilt',9)
        if not bow:
            for i in range(6):panel(.193+i*.034,-.040,0,.003,.004,.056,'gold')
    if bow:
        contact=stringPlane(a)@Vector((-.019,-.075,0))
        q=Vector(musicPose(a,-1)[:3]);v=contact-q
        start=q-.204*v;stop=q+1.57*v
        z=(.065,0,-.021)
        p1=start+Vector(z);p2=stop+Vector(z)
        stem(p1,p2,.003,'cream',6)
        rod([(*p1,.006),(*start,.0065),(*q,.007),(*contact,.0055),(*stop,.0065),(*p2,.003)],'gold',8)
def pipeOrgan():
    with local(0,-.317,1.373,ry=.083,rz=-.12):
        panel(0,.038,.053,.467,.150,.204,'oak',.008)
        panel(0,.041,.132,.504,.192,.062,'gilt',.009)
        for i in range(15):
            x=.207-i*.0298
            z=.16;h=.097+.017*i
            turn(x,0,[(z-.012,.0115),(z+.033,.0134),(z+h-.004,.0134),(z+h,.0127)],'gold',10)
            ell(x,-.013,z+.049,(.006,.0014,.003),'dark',7)
            stem((x,0,z+h),(x,0,z+h+.0009),.0104,'blackwood',9)
        for s in SIG:
            panel(.236*s,.021,.228,.025,.167,.562 if s<0 else .359,'brass',.006)
            fleuron(.236*s,.020,.502 if s<0 else .395,.069)
        for j in range(12):
            panel(.207-j*.037,-.064,.059,.031,.102,.061,'cream'if j%2==0 else 'gold',.004)
        panel(0,-.050,.191,.48,.022,.029,'palegold',.005)
        panel(0,-.074,-.011,.496,.046,.061,'gold',.005)
        for k in range(5):goldstar(k*.087-.174,-.098,-.009,.023)
        for k in range(5):
            panel(0,.041+.021*k,.105,.41,.008,.178,'wine',.003)
def psalter():
    with local(0,-.326,1.469,rx=-.106,ry=.047):
        pts=[(-.289,.111),(-.122,-.143),(.124,-.143),(.289,.111)]
        plaque(pts,0,.115,'gilt')
        plaque(pts,-.059,.012,'ochre')
        goldRail(pts+[pts[0]],-.068,.009,'gold')
        for s in SIG:
            petalKnot(s*.085,-.067,0,.055,6,'oak')
            goldRail([(.109*s,-.129),(.263*s,.095)],-.071,.007,'palegold')
        for i in range(15):
            h=-.109+i*.014
            w=.126+.641*(h+.110)
            stem((-w,-.082,h),(w,-.082,h),.0019,'palegold',5)
            for s in SIG:ell(s*w,-.082,h,(.005,.008,.004),'brass',6)
def frameHarp():
    with local(.055,-.328,1.458,ry=.038):
        pts=[(-.221,-.206),(-.180,-.262),(.113,-.245),(.237,.255),(.213,.291),(-.060,.215),(-.188,.214)]
        rod([(-.216,0,-.221,.041),(-.196,0,.055,.033),(-.171,0,.189,.024),(-.148,0,.211,.022)],'gilt',11)
        rod([(-.195,.000,.196,.028),(-.023,0,.212,.022),(.082,0,.261,.026),(.227,0,.273,.024)],'gold',11)
        rod([(-.209,0,-.202,.034),(-.058,0,-.140,.050),(.127,0,.092,.034),(.236,0,.276,.028)],'gold',12)
        for i in range(15):
            x=-.160+i*.023
            z=-.163+.875*(x+.160)+.482*(x+.071)**2
            h=.220+.031*sin(8.12*x+.17)+.028*x
            stem((x,-.012,z),(x,-.012,h),.0024,'palegold',5)
            ell(x,-.025,h,(.007,.008,.007),'brass',7)
        fleuron(.224,0,.271,.088)
        for s in (-1,1):petalKnot(s*.009-.17,-.021,.190,.025,5,'green')
        for i in range(3):ell(-.193,-.032,-.123+.113*i,.009,'ruby',8)
def tambour():
    with local(.079,-.328,1.516,rx=.18,ry=-.256,rz=.464):
        stem((0,.053,0),(0,-.039,0),.221,'gilt',36)
        stem((0,-.039,0),(0,-.046,0),.206,'cream',36)
        ring(0,-.044,0,.214,.011,'gold',36,7)
        ring(0,-.047,0,.168,.003,'ochre',36,6)
        ring(0,.052,0,.214,.008,'brass',36,7)
        for k in range(10):
            with local(ry=k*pi/5):
                panel(0,.001,.220,.057,.035,.009,'dark',.0022)
                for i in SIG:
                    stem((0,.012*i,.224),(0,.015*i,.224),.022,'palegold',13)
                ell(0,-.051,.191,.006,'brass',8)
def smallBells(a):
    for s in SIG:
        x,y,z,kind=musicPose(a,s)
        with local(x,y,z,ry=-s*.575,rx=.38):
            stem((0,0,-.102),(0,0,.123),.015,'gilt',10)
            ell(0,0,-.101,.021,'gold',12)
            turn(0,0,[(.081,.021),(.089,.041),(.112,.049),(.152,.056),(.185,.069),(.213,.089),(.224,.088)],'gold',22)
            stem((0,0,.221),(0,0,.2245),.075,'brass',22)
            for k,r in ((.099,.046),(.178,.067),(.211,.085)):
                ring(0,0,k,r,.005,'palegold',20,6,'xy')
            ell(0,0,.233,.014,'gilt',9)
def bagpipe(a):
    start,end=windPoints(a);p=musicPose(a,-1)[:3];q=musicPose(a,1)[:3]
    windTube(start,(-.165,-.34,1.519),.716,False)
    ell(-.191,-.268,1.345,(.171,.108,.204),'ochre',21)
    rod([(-.242,-.275,1.357,.114),(-.168,-.296,1.459,.097),(-.136,-.333,1.521,.055),(-.101,-.352,1.532,.039)],'gilt',12,4)
    windTube((-.261,-.195,1.417),(-.405,-.167,1.979),.83)
    windTube(lerp(p,q,-.336),lerp(p,q,1.783),.963)
    petalKnot(-.216,-.368,1.299,.061,6,'gilt')
def instrument(a):
    k=a.inst
    if k=='shawm':windTube(*windPoints(a))
    elif k in ('gittern','citole','citole2','fiddle','fiddle2'):lute(a)
    elif k=='organ':pipeOrgan()
    elif k=='psaltery':psalter()
    elif k=='harp':frameHarp()
    elif k=='drum':tambour()
    elif k=='bells':smallBells(a)
    elif k=='bagpipe':bagpipe(a)
    else:raise ValueError(k)
def musicHead(a):
    make_head(a)
    with local(mat=a.cranial()):
        for h,r in ((.075,.120),(.089,.119)):
            pipe([(.12*u,.012+.129*t,h+.006*cos(u*3.2))for u,t in circle(35)],.006,'gold',7,True,ref=Z)
        for i in range(7):
            th=(i-3)*.427
            with local(.119*sin(th),.016-.128*cos(th),.086,rz=th):
                goldstar(0,-.001,0,.016,6)

# 陈列灯和镜头。以真实三维视点渲染，光线不烘在衣纹上。
def scene_setup(sc,output=False):
    sc.unit_settings.system='METRIC'
    sc.render.engine='CYCLES'
    cy=sc.cycles;R=sc.render
    cy.samples=opt.samples if not output else 96
    cy.max_bounces=4 if not output else 8
    cy.diffuse_bounces=2 if not output else 4
    cy.glossy_bounces=2 if not output else 5
    cy.sample_clamp_indirect=7.6
    cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
    cy.device='CPU'
    if opt.metal:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        for family in ['METAL','OPTIX','CUDA','HIP','ONEAPI']:
            try:
                prefs.compute_device_type=family;prefs.refresh_devices()
                for d in prefs.devices:d.use=(d.type==family)
                if any(d.use for d in prefs.devices):cy.device='GPU';break
            except Exception:pass
    if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu=opt.metal
    if hasattr(cy,'denoising_quality'):cy.denoising_quality='HIGH'
    cy.use_adaptive_sampling=True
    cy.adaptive_threshold=.027;cy.adaptive_min_samples=min(cy.samples,9)
    R.image_settings.file_format='PNG';R.image_settings.color_mode='RGB'
    R.resolution_percentage=100;R.resolution_x=1920;R.resolution_y=2400
    R.fps=24
    if not sc.world:sc.world=bpy.data.worlds.new('静室  ·  环境光')
    sc.world.color=(.25,.276,.33)
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-.33
def focus(ob,pos,aim):
    ob.location=pos
    ob.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return ob
def area(coll,nm,pos,aim,pow0,r,color,sy=0):
    data=bpy.data.lights.new(nm,'AREA');data.energy=pow0;data.color=color
    data.shape='RECTANGLE'if sy else 'DISK'
    data.size=r
    if sy:data.size_y=sy
    ob=bpy.data.objects.new(nm,data);coll.objects.link(ob)
    return focus(ob,pos,aim)
def lamps(coll,dx=0):
    conv=lambda p: (dx+p[0],p[1],p[2])
    for i,(p,q,e,r,c,sy)in enumerate([
    ((-1.85,-2.25,9.07),(0,-.07,7.50),316,1.61,(1,.828,.673),2.56),
    ((2.61,-2.66,7.82),(0,-.07,7.17),143,1.46,(.741,.836,1),2.51),
    ((.985,.62,8.477),(0,-.023,7.471),182,.735,(1,.804,.504),3.23),
    ((-.37,-1.916,5.142),(0,.016,6.433),87,1.36,(1,.887,.712),0),
    ((-.75,-1.732,10.87),(0,0,9.52),156,1.41,(1,.898,.759),1.63)
    ]):
        area(coll,'展示灯 · '+str(i+1),conv(p),conv(q),e,r,c,sy)
def viewInfo(j,style,yaw=0):
    a=Icon(j);x,y,z=a.face
    # 每组数据为目标、水平拍摄角、俯角、竖向画幅、焦距、宽高比
    pos,horiz,slope,frame,mm,aspect={
      'face':((x,y-.063,z+5.616),0,1,.499,111,.857),
      'bust':((x*.61,-.134,7.334),7.8,-4.5,1.033,112,.845),
      'body':((0,-.125,6.74),-7.6 if j in (10,11) else 8.3,-2,2.475,110,.583),
      'cloth':((0,-.124,6.493),0,-2,1.533,105,.66),
      'foot':((0,-.104,5.495),-7,-9,1.21,95,.94),
      'crown':((0,-.066,8.769),9.7,-7,2.137,99,.642),
      'angel':((0,-.127,10.04),7,-2,1.44,102,.628),
      'view':((0,-.061,7.89),6.81,-1,6.362,131,.368),
      'plinth':((0,-.082,5.349),16,-8,.976,93,1.05),
      'instrument':((0,-.145,10.203),6,-3,.752,105,.855),
      'hands':((0,-.249,7.00),-3.1,-1,.696,114,1.21),
      'head':((x,-.144,7.618),-27,4,.590,106,1.0)
    }[style]
    rr=mm*frame/36
    h=rad(horiz+yaw);v=rad(slope)
    view=(pos[0]+rr*sin(h)*cos(v),pos[1]-rr*cos(h)*cos(v),pos[2]+rr*sin(v))
    return pos,view,mm,aspect
def camera(coll,name,info):
    p,q,lens,asp=info
    K=bpy.data.cameras.new(name);K.type='PERSP';K.lens=lens
    K.sensor_fit='VERTICAL';K.sensor_height=36;K.clip_start=.015;K.clip_end=1500
    K.passepartout_alpha=1.
    ob=bpy.data.objects.new(name,K);coll.objects.link(ob)
    return focus(ob,q,p)
def preview(j):
    folder=Path(opt.preview).resolve();folder.mkdir(parents=True,exist_ok=True)
    scene_setup(S)
    coll=S.collection
    lamps(coll)
    for ob in SETS[j]:coll.objects.link(ob)
    with section('BG','单色展背'):panel(0,1.62,7.81,15,.16,14,'wall')
    coll.objects.link(TAG['BG'])
    S.render.use_persistent_data=True
    for v in opt.views.split(','):
        info=viewInfo(j,v,opt.yaw);asp=info[-1]
        S.camera=camera(coll,v,info)
        R=S.render;R.resolution_y=opt.size;R.resolution_x=2*round(opt.size*asp/2)
        R.filepath=str(folder/('%02d_%s.png'%(j,v)))
        bpy.ops.render.render(write_still=True)
        log(j,v,'完成')


# 09  展示与复用。基础版仍保留独立文件和剖切工作模型。
def whole_figure(a):
    j=a.j
    title='F%02d  ·  %s  %s'%(j,a.name,a.de)
    me=WHOLE.done(title)
    full=bpy.data.objects.new(title,me)
    nvs=len(me.vertices);nf=len(me.polygons)
    seg=sorted(SEGMENTS[j],key=lambda v:v['index'])
    assert sum(g['hi']-g['lo']for g in seg)==nvs and sum(g['faces']for g in seg)==nf
    for g in seg:
        name='%02d  %s'%(g['index'],g['label'].split('  ·  ')[-1])
        v=full.vertex_groups.new(name=name)
        v.add(list(range(g['lo'],g['hi'])),1.,'REPLACE')
    MASTER[j]=full
    oldname=origin=None;users=0;oldfaces=0
    def label(ob):
        ob['柱位编号']=j;ob['主像']=a.name;ob['德文名']=a.de
        ob['识别线索']=a.symbol;ob['华盖之上']=a.music or '塔刹'
        ob['图录']=a.url
    label(full)
    if CURRENT:
        src=CURRENT[1].objects['柱像 · %02d'%j]
        old=src.data;oldname=old.name;oldfaces=len(old.polygons)
        today=CURRENT[0].objects['现  柱像 · %02d'%j]
        origin=list(today.location)
        for ob in [o for o in bpy.data.objects if o.data==old and o.name.endswith(src.name)]:
            assert not ob.vertex_groups
            over=ob.material_slots[0].material if ob.material_slots[0].link=='OBJECT'else None
            ob.data=me
            if over is not None:
                for slot in ob.material_slots:slot.link='OBJECT';slot.material=over
                assert all(slot.material==over and slot.link=='OBJECT' for slot in ob.material_slots)
            assert len(ob.vertex_groups)==len(seg)
            label(ob);users+=1
        assert users==(10 if j>=7 else 9),(old.name,old.users,users)
        # 南侧小堂内的另一尊圣母借用了旧网格，仅更新高唱诗班中的 14 尊。
        if not old.users:bpy.data.meshes.remove(old)
    coords=np.asarray(WHOLE.v)
    assert np.isfinite(coords).all()
    box=[coords.min(axis=0).round(6).tolist(),coords.max(axis=0).round(6).tolist()]
    OVERVIEW.append(dict(index=j,zh=a.name,de=a.de,symbol=a.symbol,music=a.music or '塔刹',
        url=a.url,object=full.name,mesh=me.name,faces=nf,vertices=nvs,materials=len(me.materials),parts=seg,
        origin=origin,previous=oldname,previous_faces=oldfaces,updated=users,bounds=box))
    log(j,a.name,'面',nf,'组',len(seg),'替换',users)
def group(sc,name):
    c=bpy.data.collections.new(name)
    sc.collection.children.link(c);return c
def link(coll,o,x=0):
    coll.objects.link(o);o.location.x=x;return o
def mark(sc,frame,label,cam):
    m=sc.timeline_markers.new(label,frame=frame)
    m.camera=cam
    return m
def init(sc,w,h,last,hint):
    scene_setup(sc,True)
    R=sc.render;R.resolution_x=w;R.resolution_y=h;R.image_settings.compression=24
    R.filepath='//renders/'+sc.name[:2]+'_';R.fps=24
    sc.frame_start=1;sc.frame_end=last;sc['阅读提示']=hint
    sc['尺度']='模型采用米制。局部 -Y 朝向观者，+Z 向上。'
    sc['说明']='独立程序造型，纹样、手势、面貌与局部尺寸为解释性复原。'
def select_frame(sc,frame):
    sc.camera=max((m for m in sc.timeline_markers if m.frame<=frame),key=lambda k:k.frame).camera
    sc.frame_set(frame)
def moveInfo(info,dx):
    p,q,lens,asp=info
    return ((p[0]+dx,*p[1:]),(q[0]+dx,*q[1:]),lens,asp)
def locateInfo(info,t,maxrange):
    p,q,mm,asp=info
    p=Vector(p);q=Vector(q);k=min(1,maxrange/(q-p).length)
    return tuple(t@p),tuple(t@(p+(q-p)*k)),mm*k,asp
def studymount():
    # 不触动雕塑几何。石柱只作陈列支撑，原位镜头使用大堂本身。
    turn(0,1.02,[(.5,.461),(14.98,.461)],'floor',32)
    for j in range(-3,4):
        x=sin(j*.501)*.459;y=1.025-cos(j*.501)*.459
        turn(x,y,[(.5,.142),(14.97,.142)],'floor',16)
    for j in (-1,1):
        for dx,w in ((1.035,.0067),(1.092,.0026)):
            panel(j*dx,1.611,7.816,w,.009,11.738,'gilt')
        for z in (5.16,6.416,8.22,10.180):
            panel(j*1.052,1.597,z,.066,.027,.012,'brass')
    panel(0,1.732,7.70,7.51,.233,14.69,'wall',.009)
def gallery():
    sc=S;init(sc,1596,2400,1344,'每尊 96 帧。依次看全组、衣褶、面容与华盖上方。相邻机位间隔 24 帧。')
    figures=group(sc,'14  ·  展线  00—13');mounts=group(sc,'14  ·  柱座与背板')
    cams=group(sc,'14  ·  固定机位');lit=group(sc,'14  ·  展柜灯')
    with section('F-R','立柱与暗色壁板'):studymount()
    m0=TAG['F-R']
    for j in range(14):
        a=Icon(j);u=OVERVIEW[j];x=7.5*(j-6.5)
        link(figures,MASTER[j],x)
        b=link(mounts,m0 if j==0 else m0.copy(),x)
        b.name='F%02d  ·  陈列柱'%j
        lamps(lit,x)
        u['gallery']=[]
        for k,(style,view)in enumerate([('view','全组'),('body','衣纹'),('bust','面容与持物'),
               ('angel','乐师 · '+a.music) if a.music else ('crown','尖拱华盖')]):
            f=1+96*j+k*24
            lab='F%02d%s  %s  ·  %s'%(j,'abcd'[k],a.name,view)
            cam=camera(cams,lab,moveInfo(viewInfo(j,style),x))
            mark(sc,f,lab,cam)
            u['gallery'].append(dict(frame=f,label=lab,camera=cam.name,style=style))
    select_frame(sc,505)
    log('陈列完成',sc.name)
def step_cam(sc,cams,f,nm,info):
    c=camera(cams,f'W{f:03d}  {nm}',info);mark(sc,f,nm,c)
    return c
def override_materials(ob,mode):
    for s in ob.material_slots:
        orig=s.material
        gilt=orig in [MATS[x] for x in ('gold','gilt','palegold','brass')]
        s.link='OBJECT'
        s.material=orig if mode=='gilt' and gilt else MATS['shell']
def workshop():
    sc=bpy.data.scenes.new('15   拆塑  ·  Werkstatt')
    init(sc,2400,2000,504,'彼得柱像的十组构件。第 1 帧分开，321 帧归位。361 帧起看素石、描金、设色。')
    parts=group(sc,'15  ·  彼得  ·  10 组部件');rig=group(sc,'15  ·  样板与环境')
    cams=group(sc,'15  ·  摄影机');lit=group(sc,'15  ·  灯光')
    # 每个偏移量以米为单位。静态拆解示意刻意分开袖口、书和冠饰。
    offset=[(0,0,-.52),(-1.332,-.05,.02),(1.381,-.02,.04),(-2.742,0,.468),(-2.731,0,-.103),
            (2.671,-.045,-.05),(0,.03,.294),(1.867,0,.417),(-1.664,.00,.363),(-2.725,-.02,.398)]
    hints=['承重石座','袍身与鞋履','斗篷包边','五官与卷发','双袖与指掌','钥匙与书','下层尖拱','上层楼阁','天使乐师','铃鼓']
    ordered=sorted(SETS[5],key=lambda o:o['工序'])
    assert [o['工序']for o in ordered]==list(range(10))
    fullinfo=((0,-.04,7.825),(0,-23.61,8.014),112,1.2)
    cam=step_cam(sc,cams,1,'00    分解全组',fullinfo)
    for i,o in enumerate(ordered):
        link(parts,o)
        delta=offset[i];f=1+32*i
        for t,k in [(1,1.),(f+4,1.),(f+27,0.)]:
            o.location=tuple(k*x for x in delta);o.keyframe_insert(data_path='location',frame=t)
        mark(sc,f+32,'%02d    %s'%(i+1,hints[i]),cam)
    lamps(lit)
    for s in SIG:
        area(lit,'侧光 '+str(s),(3.63*s,-3.25,8.),(2.579*s,0,7.825),243,2.15,(.866,.887,1),5.4)
    with section('W-S','工序展背'):panel(9,2.82,7.71,35,.355,15.09,'wall')
    link(rig,TAG['W-S'])
    for x,n in [(10,'素石'),(20,'局部贴金')]:
        o=link(rig,MASTER[5].copy(),x);o.name='W × 05  ·  '+n
        override_materials(o,'plain'if x==10 else 'gilt')
        lamps(lit,x)
    for x,f,n in [(10,361,'素石'),(20,409,'局部贴金'),(0,457,'彩绘与锦纹')]:
        info=viewInfo(5,'body')
        c=step_cam(sc,cams,f,n,moveInfo(info,x))
        # 横画幅中看见手中的书、钥匙与金属衣缘。
    select_frame(sc,1);MFG['workshop']=[dict(frame=m.frame,label=m.name)for m in sorted(sc.timeline_markers,key=lambda a:a.frame)]
    log('工序完成',sc.name);return sc
def insitu():
    original=CURRENT[0]
    sc=bpy.data.scenes.new('16   原位  ·  Im Hochchor')
    init(sc,1760,2480,1008,'柱像在当代唱诗班的原位。每尊 72 帧，三种视野。光照沿用场景 00。')
    sc.world=original.world
    sc.view_settings.view_transform=original.view_settings.view_transform
    sc.view_settings.look=original.view_settings.look
    sc.view_settings.exposure=original.view_settings.exposure+.28
    for coll in original.collection.children:sc.collection.children.link(coll)
    for ob in original.collection.objects:sc.collection.objects.link(ob)
    cams=group(sc,'16  ·  堂内机位')
    for j in range(14):
        a=Icon(j);u=OVERVIEW[j];u['in_place']=[]
        o=original.objects['现  柱像 · %02d'%j];t=o.matrix_basis.copy()
        for k,(style,view) in enumerate([('view','全组'),('body','衣纹'),('angel','乐师') if a.music else ('crown','华盖')]):
            f=1+72*j+k*24
            title='I%02d%s  %s  ·  %s'%(j,'abc'[k],a.name,view)
            cam=camera(cams,title,locateInfo(viewInfo(j,style),t,8.34))
            mark(sc,f,title,cam)
            u['in_place'].append(dict(frame=f,label=title,camera=cam.name,style=style))
    select_frame(sc,385)
    log('原位完成',sc.name);return sc


# 10  机位表、来源与保存。全部纹样内嵌。无需插件或文件加载脚本。
def guide_text(name,s):
    b=bpy.data.texts.get(name)
    if b:b.clear()
    else:b=bpy.data.texts.new(name)
    b.write(s.strip()+'\n');b.cursor_set(0,character=0);b.use_module=False
    return b
def texts():
    intro="""高唱诗班  ·  十四尊柱像与十二位乐师天使
KÖLNER DOM     |     CHORPFEILERFIGUREN

14    近观。14 尊分列陈列柱上。第 505 帧看彼得，第 457 帧看竖琴乐师。
      每尊有全组、主像、神态与华盖上方四个机位。时间轴相邻标记相隔 24 帧。
      在物体数据中按顶点组选择衣褶、五官或乐器。与本体共享的数据会一起更改。
15    拆塑。第 1 帧分开展示十组部件。移动至 321 帧逐步拼合。
      361、409、457 帧在同一取景比较素石、局部描金和锦纹。素石用统一浅色方便看褶线。
"""
    if CURRENT:intro+="""16    原位。按南列向东、绕过东端、由北列向西的顺序。每尊 3 个角度，第一尊从第 1 帧开始。
      选择第 385 帧看堂内的彼得，与场景 14 第 505 帧对照。使用当代场景的同一批物体。
      00、01、02、03、05、07、08、09、10、11 中原本未切开的柱像也已经更新。
      剖切图中的切片、南侧小堂的另一尊圣母与快速版导览保留原网格。基础版面数表单独保留。
"""
    intro+="""
按数字键盘 0 进入相机。在时间轴的当前帧框直接输入帧号。
按 F12 查看石纹、织锦和嵌金。实体视口显示简化的材质色，不显示节点纹样。
双鸟、花叶与六瓣花是程序绘制的图案。它们保存在工程里，材质使用名为“织纹坐标”的 UV 层。
色晕属性取值在 0 至 1 之间，用于颊、鼻与下眼睑的局部赭彩。

复原范围
教堂图录把雕像放在约 1280 年。另有研究提出更晚的年代，甚至晚于 1322 年唱诗班祝圣。
工程在 1322 年的阶段展示整组，表示模型的时间节点。它无法为某一件石雕证明确切安装日。
主像、石托和楼阁在真实建筑中由不同石料、不同工序完成。场景 15 解释本工程的数字装配顺序。
立姿、五官、持物、辨识铭带、乐器细部、彩绘和金箔为独立造型，未用扫描数据或实物纹理。
冠环与羽饰并非所有时代都相同。乐师手持的几种弦乐器有不同定名，表中采用模型的分类名。
各组原点随主体工程，以米为单位。14 和 15 的展架、陈列位置与灯具是观察装置。
"""
    index='\n辨识索引        模型编号从 00 起\n'
    for u in OVERVIEW:
        index+='\n%02d    %s   %s    |    %s    |    %s\n'%(u['index'],u['zh'],u['de'],u['symbol'],u['music'])
        for key,num in [('gallery','14'),('in_place','16')]:
            if key in u:index+='        场景 '+num+'    '+'   /   '.join(str(g['frame'])+' 帧'for g in u[key])+'\n'
        index+='        '+u['url']+'\n'
    refs="""
资料线索
Kölner Dom     教堂图录与 14 件作品。如图录名称与模型名称不同，请按德文名核对。
https://www.koelner-dom.de/kunstwerke/chorpfeilerfiguren
Kölner Dombauhütte     石作和石材
https://www.koelner-dombauhuette.de/bauerhalt/gewerke/stein
Christian Freigang     Kölner Domblatt 86，2021，注 10 回顾定年分歧
https://archiv.ub.uni-heidelberg.de/artdok/9224/1/Freigang_Architektur_und_Erzaehlung_in_den_Chorschrankenmalereien_des_Koelner_Domes_2021.pdf#page=9
Tibia     2012 年第 4 期，乐师天使和乐器
https://www.moeck.com/fileadmin/Assets/Tibia/2012-4.pdf#page=27
Kölner Domverlag     乐师天使专册
https://koelner-domverlag.de/shop/produkt/die-musizierenden-engel-im-koelner-dom/
资料汇编与进一步阅读     Chorpfeilerfiguren des Kölner Doms
https://de.wikipedia.org/wiki/Chorpfeilerfiguren_des_K%C3%B6lner_Doms
"""
    g=guide_text('12  柱像与乐师天使.txt',intro+index+refs)
    guide_text('13  Chorfiguren.py',Path(__file__).read_text(encoding='utf-8'))
    if CURRENT:
        base=bpy.data.texts['00  从这里开始.txt'].as_string()
        guide_text('00  从这里开始.txt',"""精雕版    KOELNER DOM    /    MASTER
新增 14、15、16 三个场景。切换至 14 后在时间轴输入 505 看彼得，457 看竖琴天使。
12 号文本有 14 件作品的编号、机位、原文与定年说明。13 号文本为补充重建程序。
原有 00 至 13 场景的操作沿用下方说明。重建精雕版时先运行 04，再以基础版为输入运行 13。

"""+base)
    return g
def viewport(guide):
    primary=CURRENT.get(0,S)
    win=bpy.context.window;win.scene=primary
    c=primary.camera
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='TEXT_EDITOR':
                s=area.spaces.active
                s.text=bpy.data.texts.get('00  从这里开始.txt',guide)
                s.show_line_numbers=False;s.show_word_wrap=True
            if area.type!='VIEW_3D':continue
            s=area.spaces.active
            s.clip_start=.018;s.clip_end=5200.
            if not screen.name.startswith(('Layout','Modeling')):continue
            sh=s.shading
            sh.type='SOLID';sh.light='STUDIO';sh.studio_light='outdoor.sl'
            sh.color_type='MATERIAL';sh.use_world_space_lighting=False
            sh.show_cavity=True;sh.cavity_type='SCREEN'
            sh.curvature_ridge_factor=1.117;sh.curvature_valley_factor=1.366
            sh.background_type='VIEWPORT';sh.background_color=(.457,.512,.576)
            sh.show_shadows=True;sh.shadow_intensity=.347
            sh.show_specular_highlight=True;sh.show_object_outline=False
            s.overlay.show_overlays=False;s.show_region_ui=False
            s.use_local_camera=False;s.camera=c
            r=s.region_3d
            r.view_location=(66.38,0,63.28) if CURRENT else (MASTER[5].location.x,0,6.75)
            r.view_rotation=c.rotation_euler.to_quaternion()
            r.view_distance=238.4 if CURRENT else 6.85
            r.view_perspective='CAMERA' if screen.name.startswith('Layout') else 'PERSP'
            r.view_camera_zoom=-9.12;r.view_camera_offset=(0,0)
    bpy.context.view_layer.objects.active=None
def finish():
    guide=texts();viewport(guide)
    for sc in bpy.data.scenes:sc.view_layers[0].update()
    MFG.update(figures=OVERVIEW,version=bpy.app.version_string,embedded=sorted(im.name for im in bpy.data.images if im.packed_file),
         faces=sum(v['faces']for v in OVERVIEW),vertices=sum(v['vertices']for v in OVERVIEW),scenes=[])
    for sc in sorted(bpy.data.scenes,key=lambda s:s.name):
        obs=[o for o in sc.objects if o.type=='MESH'];meshes=set(o.data for o in obs)
        MFG['scenes'].append(dict(name=sc.name,objects=len(sc.objects),mesh_objects=len(obs),
          unique_meshes=len(meshes),unique_polys=sum(len(m.polygons)for m in meshes),
          all_polys=sum(len(o.data.polygons) for o in obs),lights=sum(o.type=='LIGHT' for o in sc.objects),
          camera=sc.camera.name,cameras=sorted([o.name for o in sc.objects if o.type=='CAMERA']),
          markers=len(sc.timeline_markers),first=sc.frame_start,last=sc.frame_end))
    assert len(MFG['embedded'])==(8 if CURRENT else 3)
    if opt.stats:dest.write_text(json.dumps(MFG,ensure_ascii=False,indent=1),encoding='utf-8')
    log('柱像合计',MFG['faces'],'面')
    if out.exists() and not opt.force:raise FileExistsError(str(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    log('完成',out.name)

materials()
for j in pieces:
    a=Icon(j)
    if not opt.preview:WHOLE=Form()
    with section(f'{j:02}.03',a.name+'  ·  面容与发绺',j,3),local(0,0,5.657):
        make_head(a)
    with section(f'{j:02}.01',a.name+'  ·  长袍与鞋履',j,1),local(0,0,5.657):
        foot(a);tunic(a)
    with section(f'{j:02}.02',a.name+'  ·  披风和镶边',j,2),local(0,0,5.657):
        cloak(a);veil(a)
    with section(f'{j:02}.04',a.name+'  ·  袖与指掌',j,4),local(0,0,5.657):
        for s in SIG:arm(a,s)
    with section(f'{j:02}.05',a.name+'  ·  '+a.symbol,j,5),local(0,0,5.657):
        attributes(a)
    if not opt.body:
        with section(f'{j:02}.00',a.name+'  ·  承托石与叶簇',j,0):
            console(a)
        with section(f'{j:02}.06',a.name+'  ·  尖拱华盖',j,6):
            roofBand(a)
        with section(f'{j:02}.07',a.name+'  ·  华盖上楼阁',j,7):
            upperChurch(a)
        if a.inst=='spire':
            with section(f'{j:02}.08',a.name+'  ·  贴金塔刹',j,8):
                canopySpire(a)
        else:
            old=a;a=Icon(j,True)
            with local(0,-.021,9.532,rz=rad(9.6 if j%2==0 else -9.6),s=.486):
                with section(f'{j:02}.08',a.name+'  ·  乐师与冠环',j,8):
                    musicHead(a);foot(a);tunic(a);cloak(a)
                    for s in SIG:arm(a,s)
                with section(f'{j:02}.09',a.name+'  ·  '+a.music,j,9):
                    instrument(a)
            a=old
    if not opt.preview:
        whole_figure(a)
        WHOLE=None
    else:log(j,sum(len(o.data.polygons)for o in SETS[j]))
    if opt.preview:preview(j);break

if not opt.preview:
    gallery()
    STUDIO=workshop()
    if CURRENT:IN_SITU=insitu()
    log('就绪')
    finish()

