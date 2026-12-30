"""Stone-yard props and ground. Units for the carpenter's sections are mm."""
from workshop import *
from costume import pipe,button,outline,drape,spline
from rigging import bake,rest
import cutting as cut
from actors import dress,FACE
from mathutils.geometry import tessellate_polygon
from mathutils import Euler
from math import pi,sin,cos
def rowkey(o,vis,f):
    o.scale=[1. if vis else .000001]*3
    o.keyframe_insert(data_path='scale',frame=f,group='Chip')
def stock(col,parent,name,loc,dims,mat,bevel=1.4,rot=None):
    a=V([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
         (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)])*V(dims)/2
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    ob=meshpart(col,name,a,f,mat,parent,smooth=False)
    ob.location=V(loc)*.001
    if rot is not None:ob.rotation_euler=rot
    if bevel:
        b=ob.modifiers.new('磨角 / mm','BEVEL');b.width=bevel*.001;b.segments=3
        b.harden_normals=True
    return ob
def lathe(col,parent,name,start,end,radius,mat,n=32,chamfer=1.24):
    a,b=V(start),V(end);normal=unit(b-a)
    p=V([a,a+normal*chamfer,b-normal*chamfer,b])
    r0,r1=[radius,radius]if np.isscalar(radius)else radius
    r=[max(.1,r0-chamfer),r0,r1,max(.1,r1-chamfer)]
    up=(0.,0.,1.) if abs(normal[2])<.79 else (0,1.,0.)
    v,f=tube(p,r,n,up)
    f=f.tolist()+[list(reversed(range(n))),list(range(n*3,n*4))]
    obj=meshpart(col,name,v,f,mat,parent)
    obj.data.polygons[-1].use_smooth=False;obj.data.polygons[-2].use_smooth=False
    return obj
@lru_cache(None)
def material(tone,kind='stone'):
    g=Graph({'stone':'石灰岩','wood':'栎木','iron':'锻铁','floor':'石屑地'}[kind]+' · '+tone,tone)
    co=g.node('TexCoord',-1600,0).outputs['Object']
    if kind=='wood':
        a=g.node('VectorMath',-1389,75);a.operation='MULTIPLY'
        g.plug(a,0,co);g.plug(a,1,(1.,18.,17.))
        co=a.outputs[0]
    hard=kind=='iron'
    grain=g.noise(co,5.41,-1134,481,6,.65,.47)
    spot=g.noise(co,47,-1134,98,4,.62,.43)
    pore=g.noise(co,533 if kind!='wood' else 146,-1134,-305,3,.67,.32)
    scale=.70 if kind=='stone' else .97
    c=g.mix(scale,tone,g.ramp(grain,[(.23,(.52,.46,.39)),(.71,(1.49,1.43,1.34))],-832,481),-462,427,'MULTIPLY')
    c=g.mix(.65,c,g.ramp(spot,[(.28,(.51,.47,.43)),(.70,(1.43,1.46,1.49))],-836,204),-254,298,'MULTIPLY')
    c=g.mix(.48,c,g.ramp(pore,[(.27,(.47,.46,.38)),(.64,(1.45,1.4,1.32))],-836,-43),-13,207,'MULTIPLY')
    m=g.bump(spot,.43,.0016 if kind!='wood' else .0004,-273,-188)
    m=g.bump(pore,.56,.00065 if kind=='stone' else .00027,92,-292,m)
    g.base(c,.356 if hard else .68,.37,bump=m,metal=.76 if hard else .0)
    return g.mat
def chair(col):
    # A single-leg seat balanced by the two feet, as in Mendel I, fol. 70v.
    a=material('976548','wood');b=material('6b4326','wood')
    lathe(col,None,'独脚凳 · 面',(-8,0,465),(-8,0,506),178,a,81,4.2)
    lathe(col,None,'独脚凳 · 卯',(-8,0,404),(-8,0,465),(61,92),b,38)
    lathe(col,None,'独脚凳 · 腿',(-108,0,0),(-8,0,432),(29,44),a,29)
    lathe(col,None,'独脚凳 · 铁箍',(-104.1,0,14),(-98,0,39),33,material('58483d','iron'),29)
    for j in range(4):
        angle=pi*.5*j
        lathe(col,None,'凳面销',(95*cos(angle)-8,95*sin(angle),495),(95*cos(angle)-8,95*sin(angle),506.2),7,b,18,.35)
def pickaxe(col):
    parent=part(col,'P010  采石镐 · 两端刃口',None)
    parent.empty_display_size=.045
    lathe(col,parent,'白蜡木 · 镐柄',(-184,0,0),(344,0,0),19,material('a47744','wood'),64,1.81)
    lathe(col,parent,'柄尾',(-198,0,0),(-164,0,0),(24,19.54),material('8e5733','wood'),47,1.59)
    iron=material('545455','iron')
    # Chisel end, socket and a 207 mm curved point. The endpoint is also
    # the analytic contact point used by cutting.pose and the chip trajectories.
    controls=[[-207,263,1.2,1.3],[-198,271,3.1,2.9],[-168,287,7.4,7.1],[-120,306,9,8.6],
              [-71,315,12.4,11.4],[-40,318,15.7,14.7],[-26,317,21.8,23.9],[-15,317,26.1,28.3],
              [0,317,27.,29.4],[20,317,24.9,26.4],[34,316,14.,16.9],[50,314,11.7,15.1],
              [107,296,7.7,18.4],[164,274,5.3,23.7],[184,263,3.9,29],[192,259,.94,31.4]]
    table=spline(controls,5)
    z,x,r,half=table.T
    a=np.arange(40)*TAU/40
    xx=np.cos(a);yy=np.sin(a)
    xx=np.sign(xx)*np.abs(xx)**.64;yy=np.sign(yy)*np.abs(yy)**.64
    path=np.stack([x[:,None]+r[:,None]*xx,half[:,None]*yy,z[:,None]+0*xx],axis=-1)
    f=loft(len(path),40).tolist()+[list(range(39,-1,-1)),list(range(path.size//3-40,path.size//3))]
    o=meshpart(col,'镐铁 · 尖端与扁刃',path.reshape(-1,3),f,iron,parent)
    o.data.materials.append(material('99948a','iron'))
    o.data.polygons.foreach_set('material_index',np.r_[np.repeat((z[:-1]<-188)|(z[:-1]>181),40),1,1].astype('i'))
    lathe(col,parent,'楔颈套箍',(288,0,0),(297,0,0),24,iron,47,.77)
    stock(col,parent,'楔 · 柄头',(344,0,0),(4,3,27),material('754329','wood'),.44)
    bake(parent,[cut.pose(f)['pick']for f in range(1,1010)],'Stroke')
    return parent
def mason(col,level=2):
    ctrl={}
    poses=[cut.pose(f) for f in range(1,1010)]
    for j,k in enumerate(rest()):
        ctl=part(col,'P1%02d  工位 · '%j+k,None)
        ctl.empty_display_size=.025
        ctl['通道']=k
        bake(ctl,[p[k]for p in poses],'Mason')
        ctrl[k]=ctl
    return dress(3,col,ctrl,level,{'palm1':19.,'palm-1':19.})


def pedestal(col):
    rock=material('b7a68f');timber=material('78553b','wood')
    # Load is carried on two low stacks of baulks. The exposed end makes
    # the fillets, hollows and uncut arris readable from an oblique view.
    for j in [-1,1]:
        stock(col,None,'垫木 · 下',(839,j*162,43),(379,137,86),timber,3)
        stock(col,None,'垫木 · 上',(839,j*162,131),(372,132,90),timber,3.8)
    face=[(648,176),(647,313),(654,316),(654,337),(672,337),(688,341),
          (700,349),(707,363),(711,378),(711,398),(713,403),(721,403),(721,420),
          (717,423),(701,431),(694,443),(690,459),(693,474),(698,488),(710,499),(719,502),
          (732,506),(739,511),(746,519),(747,535),(751,548)]
    face+=[(x,548.)for x in np.linspace(753,783,19)]
    face+=[(792,548),(797,544),(797,530),(801,526),(804,506),(813,490),(830,476),(848,471),
           (867,469),(867,452),(899,452),(903,447),(903,423),(913,405),(934,392),(964,386),(985,386),
           (985,365),(1034,365),(1034,176)]
    y=np.r_[np.linspace(-247,-97,9),np.linspace(-94,109,113),np.linspace(115,247,10)]
    m=len(face);n=len(y)
    X,Z=V(face).T
    rng=np.random.default_rng(1822)
    rows=np.stack((np.broadcast_to(X,(n,m)),np.broadcast_to(y[:,None],(n,m)),np.broadcast_to(Z,(n,m))),axis=-1).copy()
    # The work strip is initially level. Existing marks stay below its top.
    weather=(1.-s(499,545,Z))*s(201,269,Z)
    rows[:,:,2]+=weather[None,:]*rng.normal(.0,.28,(n,m))
    rows[:,:,0]+=weather[None,:]*rng.normal(.0,.36,(n,m))
    F=loft(n,m).tolist()
    poly=[Vector((x,0.,z)) for x,z in face]
    idx=tessellate_polygon([poly])
    if idx and not isinstance(idx[0][0],int):
        table={tuple(k):j for j,k in enumerate(poly)}
        idx=[[table[tuple(q)]for q in tri]for tri in idx]
    # Side normals point outwards. At high Z the increasing section index
    # points east and the strip advances toward positive Y.
    for tri in idx:
        tri=list(tri)
        u,v,w=(poly[q]for q in tri)
        if (v-u).cross(w-u).y>0:tri.reverse()
        F.append(tri);F.append([j+m*(n-1) for j in reversed(tri)])
    coords=rows.reshape(-1,3)
    stone=meshpart(col,'P020  凹线脚 · 逐镐修整',coords,F,rock,None,smooth=False)
    stone.data.materials.append(material('d6c4a4'))
    stone.data.polygons.foreach_set('material_index',V([int(min(coords[j,2]for j in p)>547.5)for p in F],dtype='i'))
    stone.shape_key_add(name='Basis')
    x,y,z=coords.T
    for j,f in enumerate(cut.CUTS):
        centre=cut.stroke(f)[3]*1000
        key=stone.shape_key_add(name='痕 · %02d'% (j+1))
        length=rng.uniform(5.6,8.3)
        fac=(np.abs((y-centre[1])*.27)**1.48+np.abs((x-centre[0])/length)**1.4)
        which=np.flatnonzero((fac<1.25)&(z>547.3))
        d=2.53*np.maximum(0.,1.25-fac[which])*rng.uniform(.83,1.15,len(which))
        for k,dist in zip(which,d):
            key.data[k].co.z-=float(dist*.001)
        for t,value in [(f,0.),(f+1,1.)]:
            key.value=value;key.keyframe_insert(data_path='value',frame=t,group='Pick marks')
    bevel=stone.modifiers.new('倒钝边缘','BEVEL');bevel.limit_method='ANGLE';bevel.angle_limit=.52
    bevel.width=.00116;bevel.segments=2
    # Large rough blocks wait behind the dressing area.
    for j in range(4):
        stock(col,None,'待修整石坯',(-810+j*629,1028+.5*j,187),(581,368,374),
              material(['a49782','b0a087'][j%2]),7,(0.,0.,.023-.019*j))
    for j in [0,1]:
        stock(col,None,'毛坯 · 直角面',(1320,-237+480*j,185),(401,407,370),material('b0a58e'),5.2)
    return stone

