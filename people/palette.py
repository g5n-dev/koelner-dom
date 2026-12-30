"""Pigment, pores, iris, fibre and cloth shaders, in true scene metres."""
import bpy,math
from functools import lru_cache
def rgb(x):
    if isinstance(x,str):
        return tuple(((int(x[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))
    return x
def val(a):
    if isinstance(a,str):a=rgb(a)
    if isinstance(a,(list,tuple)) and len(a)==3:return (*a,1.)
    return a
class Graph:
    def __init__(self,label,preview):
        self.mat=bpy.data.materials.new('P · '+label)
        self.mat.diffuse_color=val(preview)
        self.tree=self.mat.node_tree;self.tree.nodes.clear()
        self.out=self.node('OutputMaterial',970,90)
    def node(self,t,x,y,tag=None):
        a=self.tree.nodes.new('ShaderNode'+t)
        if tag:a.label=tag
        a.location=(x,y)
        return a
    def plug(self,b,target,signal):
        q=b.inputs[b.inputs.keys().index(target) if isinstance(target,str) else target]
        if isinstance(signal,bpy.types.NodeSocket):self.tree.links.new(signal,q)
        else:q.default_value=signal if q.type=='VECTOR' else val(signal)
    def base(self,colour,rough=.46,spec=.36,sss=0.,coat=0.,bump=None,sheen=0.,metal=0):
        a=self.node('BsdfPrincipled',610,100)
        for p,u in [('Base Color',colour),('Roughness',rough),('Specular IOR Level',spec),
                    ('Subsurface Weight',1. if sss else 0.),('Coat Weight',coat),
                    ('Sheen Weight',sheen),('Metallic',metal)]:
            self.plug(a,p,u)
        if sss:
            a.subsurface_method='RANDOM_WALK_SKIN'
            self.plug(a,'Subsurface Radius',(1,.36,.2))
            self.plug(a,'Subsurface Scale',sss)
            self.plug(a,'Subsurface IOR',1.42)
            self.plug(a,'Subsurface Anisotropy',.09)
            a.subsurface_method='RANDOM_WALK_SKIN'
        if coat:self.plug(a,'Coat Roughness',.10)
        if bump is not None:self.plug(a,'Normal',bump)
        self.plug(self.out,'Surface',a.outputs[0]);return a
    def attr(self,key,x=-1020,y=290,idx=0):
        a=self.node('Attribute',x,y,key)
        a.attribute_name=key
        return a.outputs[idx]
    def noise(self,co,scale,x,y,steps=2,rough=.52,warp=0.):
        a=self.node('TexNoise',x,y)
        for p,w in [('Vector',co),('Scale',scale),('Detail',steps),('Roughness',rough),('Distortion',warp)]:self.plug(a,p,w)
        return a.outputs[0]
    def mix(self,fac,c1,c2,x,y,mode='MIX'):
        a=self.node('MixRGB',x,y);a.blend_type=mode
        for i,c in enumerate((fac,c1,c2)):self.plug(a,i,c)
        return a.outputs[0]
    def ramp(self,t,points,x,y):
        a=self.node('ValToRGB',x,y)
        a.color_ramp.interpolation='EASE'
        for i,(p,c) in enumerate(points):
            e=a.color_ramp.elements[i] if i<2 else a.color_ramp.elements.new(p)
            e.position=p;e.color=val(c)
        self.plug(a,0,t)
        return a.outputs[0]
    def bump(self,t,strength,dist,x,y,base=None):
        a=self.node('Bump',x,y)
        self.plug(a,'Height',t);self.plug(a,'Strength',strength);self.plug(a,'Distance',dist)
        if base is not None:self.plug(a,'Normal',base)
        return a.outputs[0]

@lru_cache(None)
def skin(hand=False):
    g=Graph('掌 · Wind & lime' if hand else '肤 · Three layers','ad7157')
    p=g.node('TexCoord',-1680,0).outputs['Object']
    stain=g.noise(p,202,-1280,570,5,.57,.52)
    freckles=g.noise(p,570,-1280,190,2.8,.6,.38)
    pore=g.noise(p,2550,-1280,-660,2.4,.49,.42)
    grain=g.noise(p,850,-1280,-248,3.8,.56,.72)
    c=g.attr('Carnation',-659,653)
    c=g.mix(.266,c,g.ramp(stain,[(.25,(.68,.46,.37)),(.71,(1.23,1.42,1.37))],-976,588),-380,496,'MULTIPLY')
    c=g.mix(g.ramp(freckles,[(.28,(.59,.59,.59)),(.37,(0.,0.,0.))],-947,285),c,'653724',-128,394)
    c=g.mix(.27,c,g.ramp(grain,[(.18,(.64,.5,.46)),(.78,(1.25,1.33,1.31))],-948,-65),112,319,'MULTIPLY')
    # The indentation and roughness amplitudes have different wavelengths.
    oil=g.attr('Sebum',-654,-221,2)
    rough=g.mix(oil,(.525,.525,.525),(.259,.259,.259),-391,-165)
    rough=g.mix(.22,rough,pore,-119,-87)
    relief=g.bump(grain,.38,.00062 if hand else .00048,-252,-354)
    relief=g.bump(pore,.56,.00031 if hand else .00033,18,-388,relief)
    a=g.base(c,rough,.48,.00084 if hand else .00078,bump=relief)
    g.plug(a,'IOR',1.415)
    return g.mat

@lru_cache(None)
def eye():
    g=Graph('虹膜 · Stroma','4c3928')
    p=g.node('TexCoord',-850,-175).outputs['Object']
    v=g.noise(p,4700,-490,-88,3.2)
    c=g.attr('Iris',-450,212)
    g.base(c,.41,.27,.00007,0.,g.bump(v,.24,.000042,42,-73))
    return g.mat
@lru_cache(None)
def wet():
    g=Graph('角膜 · Cornea','abbabb')
    a=g.node('BsdfGlass',160,0)
    g.plug(a,0,(.999,.999,.999));g.plug(a,'Roughness',.044);g.plug(a,'IOR',1.38)
    path=g.node('LightPath',-525,-212)
    transparent=g.node('BsdfTransparent',178,-211)
    mix=g.node('MixShader',560,90)
    for k,s in enumerate((path.outputs['Is Shadow Ray'],a.outputs[0],transparent.outputs[0])):g.plug(mix,k,s)
    g.plug(g.out,'Surface',mix.outputs[0]);return g.mat
@lru_cache(None)
def hair(col,shine=.47):
    g=Graph('发丝 · '+col,col)
    a=g.node('BsdfHairPrincipled',403,177)
    a.parametrization='COLOR'
    hi=g.node('HairInfo',-912,254)
    c=g.mix(hi.outputs['Random'],tuple(.47*u for u in rgb(col)),tuple(1.63*u for u in rgb(col)),-312,196)
    c=g.mix(hi.outputs['Intercept'],c,tuple(1.22*u for u in rgb(col)),18,227)
    g.plug(a,'Color',c);g.plug(a,'Roughness',shine)
    if a.inputs.get('Radial Roughness'):g.plug(a,'Radial Roughness',.48)
    g.plug(g.out,'Surface',a.outputs[0]);return g.mat
@lru_cache(None)
def plain(col,rough=.57,metal=0.,coat=0.):
    g=Graph('色 · '+col,col)
    g.base(col,rough,.38,coat=coat,metal=metal)
    return g.mat


@lru_cache(None)
def weave(hexcode,kind='wool'):
    """Woven, milled or tanned finish. In the object frame so it follows the cut."""
    g=Graph({'wool':'呢','linen':'麻','leather':'革','suede':'绒','seam':'线','brass':'金属'}[kind]+' · '+hexcode,hexcode)
    p=g.node('TexCoord',-1600,10).outputs['Object']
    fibre=kind in ('wool','linen','seam')
    patina=g.noise(p,33,-1300,368,5,.66,.45)
    spots=g.noise(p,201,-1300,20,4,.65,.25)
    grain=g.noise(p,1240,-1300,-390,2,.51,.45)
    vc=g.ramp(patina,[(.22,(.45,.38,.31)),(.73,(1.35,1.29,1.20))],-950,462)
    c=g.mix(.432,hexcode,vc,-619,395,'MULTIPLY')
    c=g.mix(.36,c,g.ramp(spots,[(.24,(.57,.52,.47)),(.70,(1.44,1.37,1.31))],-950,187),-391,311,'MULTIPLY')
    bump=g.bump(spots,.23,.00064,-815,-264)
    if fibre:
        # Warp and weft ridges share a small distortion but use unequal spacing.
        a,b=g.node('TexWave',-789,-561),g.node('TexWave',-580,-1043)
        for node,freq,axis in ((a,587.,'DIAGONAL'),(b,494.,'Z')):
            node.bands_direction=axis
            g.plug(node,'Vector',p);g.plug(node,'Scale',freq)
            g.plug(node,'Distortion',2.7);g.plug(node,'Detail Scale',87.)
        yarn=g.mix(.48,a.outputs[0],b.outputs[0],-321,-572)
        grain=g.mix(.54 if kind=='wool' else .74,grain,yarn,-114,-391)
        c=g.mix(.34,c,g.ramp(grain,[(.1,(.56,.58,.63)),(.9,(1.42,1.44,1.43))],29,229),342,313,'MULTIPLY')
    rough={'linen':.64,'wool':.69,'suede':.55,'seam':.61,'leather':.414,'brass':.34}[kind]
    relief=g.bump(grain,.55 if fibre else .36,.00061 if fibre else .00024,267,-319,bump)
    sh=g.base(c,rough,.36,metal=.84 if kind=='brass' else 0.,bump=relief,
              sheen=.103 if fibre else .18 if kind=='suede' else .026)
    if fibre:g.plug(sh,'Sheen Roughness',.57)
    return g.mat

