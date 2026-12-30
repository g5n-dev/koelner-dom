"""Rooted hair grooms. Each sitter keeps independent, editable curves in Blender."""
from workshop import *
from visage import AGE,FACE,BROW,LOCK,SHIFT
from mathutils.bvhtree import BVHTree
def bvh(ob,v):
    return BVHTree.FromPolygons(v.tolist(),[p.vertices[:] for p in ob.data.polygons])
def give_depth(tree,y,z,h):
    return np.array([tree.ray_cast((170,b,c),(-1,0,0))[0][0] for b,c in zip(y.ravel(),z.ravel())]).reshape(y.shape)+h
def eyebrows(i,tree,side,rng):
    n=[1232,948,1248,959][i]
    t=np.linspace(0.,1.,8)[None,:]
    u=rng.uniform(.01,1.,(n,1))
    val=rng.normal(0,.54,(n,1)).clip(-1.34,1.34)
    r=rng.uniform(.032,.076,(n,1))
    width=[40,37,43,41][i]
    y0=10.5+width*u
    z0=[130.3,132.,130.5,133.2][i]+.48*side+6.2*np.sin(2.94*u-.21)+u*.74+val*[4.95,3.55,5.2,5.43][i]*(1.-.66*u*u)
    z0+=np.sin(u*20+1.84*side)*.42
    y0+=rng.normal(0,.87,(n,1))
    L=rng.uniform(5.8,10.6,(n,1))*(1.-.20*u)
    y=side*(y0+L*t*(.35+.68*s(0,.39,u)+.17*t)+rng.normal(.0,.67,(n,1))*t)
    z=z0+L*t*(.84-.96*u-.35*t-.28*val+rng.normal(0,.17,(n,1)))
    h=-.44+(.96+rng.normal(0,.25,(n,1)))*np.sin(t*2.54)+t*.55
    x=give_depth(tree,y,z,h)
    mask=(z0[:,0]>125.6-.65*side)
    if i==0 and side==-1:mask&=abs(y0[:,0]-45+(z0[:,0]-139)*.30)>.69
    return np.stack((x,y,z),axis=2)[mask],(r*(1.-.955*t**1.7))[mask]
def edge(u,top):
    anchors=[19.,22.,24.,26.,28.,31.,34.,37.,39.,41.,43.,45.,47.]
    z=[115.,115.9,117.5,118.5,119.,120.,120.24,120.,119.91,119.26,118.45,117.3,116.9] if top else [114.1,112.9,111.7,111.1,111.,110.69,110.71,111.,111.4,112.12,113.12,114.74,116.46]
    return np.interp(u,anchors,z)
def eyelash(i,col,ob,side,tree,rng):
    curves=[];radii=[];closed=[]
    for upper in [True,False]:
        n=174 if upper else 88
        t=np.linspace(0,1,7)[None,:]
        f=np.linspace(0.,1.,n)[:,None]
        base=23.+21.8*f+rng.uniform(-.42,.42,(n,1))
        root=edge(base,upper)
        z0=root+(1 if upper else -1)*rng.uniform(.43,1.12,(n,1))
        x0=give_depth(tree,side*base,z0,-.48)
        length=(4.5 if upper else 2.3)*(.5+.57*np.sin(2.68*f))*rng.uniform(.68,1.41,(n,1))
        y=side*(base+length*t*((f-.4)*1.18+rng.uniform(-.18,.31,(n,1))))
        z=z0+length*t*(rng.normal(0,.12,(n,1))+(-.12+.61*t if upper else -.26-.53*t))
        x=x0+length*t*(1.2-.26*t)
        curve=np.stack((x,y,z),axis=-1)
        curves.append(curve)
        radii.append(rng.uniform(.029,.059,(n,1))*(1.-.97*t**1.75))
        dz=(edge(base,True)-edge(base,False))*(-.752 if upper else .251)
        z2=z+dz-(3.38*t if upper else .24*t)
        x2=x+np.sqrt(np.maximum(1.,12.14**2-(z0+dz-116.73)**2-(base-32.3)**2))-np.sqrt(np.maximum(1.,12.14**2-(z0-116.73)**2-(base-32.3)**2))
        x2=x+np.clip(x2-x,-.5,.96)
        closed.append(np.stack((x2,y,z2),axis=-1))
    R=np.vstack(radii)
    v,f=tube(np.vstack(curves),R,5,up=(0,1,0))
    v1,_=tube(np.vstack(closed),R,5,up=(0,1,0))
    lashes=meshpart(col,FACE[i]+(' · 左睫' if side>0 else ' · 右睫'),v,f,plain(BROW[i],.47),ob)
    return lashes,v1
def brow(i,col,ob,p,v):
    rng=np.random.default_rng(i*437+1340)
    tree=bvh(ob,v)
    lashes=[]
    for side in (-1,1):
        P,r=eyebrows(i,tree,side,rng)
        name=FACE[i]+(' · 左眉' if side>0 else ' · 右眉')
        strands(col,name,P,r,hair(BROW[i]),ob)
        lashes.append(eyelash(i,col,ob,side,tree,rng))
    return lashes


def sample_roots(rng,ob,v,amount,field):
    m=ob.data
    # Density is in physical area, independent of subdivision level.
    m.calc_loop_triangles()
    buf=np.empty(3*len(m.loop_triangles),dtype='i')
    m.loop_triangles.foreach_get('vertices',buf)
    faces=buf.reshape(-1,3)
    a,b,c=v[faces[:,0]],v[faces[:,1]],v[faces[:,2]]
    centre=(a+b+c)/3
    normal=np.cross(b-a,c-a)
    weight=np.clip(field(centre,unit(normal)),0.,1.)*norm(normal)
    keep=np.where(weight>0.)[0]
    prob=weight[keep]/np.sum(weight[keep])
    tri=faces[rng.choice(keep,size=amount,p=prob)]
    u=rng.random(amount)**.5;w=rng.random(amount)
    g=np.c_[1.-u,u*(1-w),u*w][:,:,None]
    return (g*v[tri]).sum(1),unit((g*normals(ob)[tri]).sum(1))
def sprout(rng,col,parent,tag,roots,normals,direction,lens,rads,wave,stray,swatch,greying):
    direction=unit(direction)
    t=np.linspace(0,1,11)[None,:,None]
    L=lens[:,None,None];n=len(roots)
    side=unit(np.cross(direction,normals))
    freq=rng.uniform(5.6,11.6,(n,1,1))
    phase=rng.uniform(0,TAU,(n,1,1))
    phase2=rng.uniform(0,TAU,(n,1,1))
    wind=(np.sin(freq*t+phase)-np.sin(phase))*wave
    curl=(np.sin(freq*t+phase2)-np.sin(phase2))*wave
    split=unit(rng.normal(0,1,(n,3)))[:,None,:]
    out=rng.uniform(.068,.32,(n,1,1))
    bias=rng.uniform(.008,.1,(n,1,1))
    bias+=stray*rng.binomial(1,.073,(n,1,1))
    v=roots[:,None,:]+L*t*direction[:,None,:]+normals[:,None,:]*(-np.minimum(.29,.21*L)+L*(out*np.sin(2.5*t)+(.17*t+curl)))
    v+=L*(wind*side[:,None,:]+bias*t**1.56*split)
    radii=rads[:,None]*(1.-.91*t[0,:,0]**1.4)
    allgrey=rng.random(n)<greying
    palette={False:swatch,True:'8c7c69'}
    for g in [False,True]:
        mask=allgrey==g
        if not np.any(mask):continue
        strands(col,tag+(' · 霜' if g else ''),v[mask],radii[mask],hair(palette[g],.495 if g else .461),parent)
def whiskers(i,col,ob,p,v):
    rng=np.random.default_rng(1325+i*57)
    def roots(p,n):
        x,y,z=p.T;u=abs(y)
        bound=36+43*s(13,68,u)+36*s(59,72,u)-.06*(x-20.)
        area=s(bound+5,bound-9,z)*s(-21,15,x+14*s(49,72,u))
        area*=s(-18,9,z)*s(-9,18,x+4)*s(-.9,-.1,n[:,0])
        area*=1.-s(104,115,x)*s(27,34,z)*s(36,22,u)
        area*=1.-s(32,47,z)*s(39,25,u)
        area*=1.-s(48,73,u)*s(15,-3,x)*s(108,122,z)
        return area
    n=[21730,18332,30256,28143][i]
    g,N=sample_roots(rng,ob,v,n,roots)
    x,y,z=g.T;u=abs(y)
    w=s(0,36,x)*s(60,0,u)*s(78,11,z)
    L=[9.+6.8*w, .68+1.03*w, 12.+26*w,10.+18*w][i]*rng.uniform(.55,1.23,n)
    R=rng.uniform(.034,.076,n)
    if i==1:R*=.86
    direction=np.c_[.24*N[:,0]-.29*s(36,70,u)-.17,np.sign(y)*(-.25+.21*s(27,68,u)),-.92*np.ones(n)]
    if i==1:direction=.56*direction+.55*N
    zz=np.sin(.58*y+.14*x+.1*z)+np.sin(.29*y+.16*z)
    direction[:,1]+=.089*zz
    direction[:,0]+=.052*np.sin(.4*y+z*.25)
    direction+=rng.normal(0,.115,(n,3))
    sprout(rng,col,ob,FACE[i]+' · 颊与下颌',g,N,direction,L,R,.047 if i==2 else .035,.19,BROW[i],[.042,.000,.37,.741][i])
    # The moustache starts between the nose and the vermilion line.
    def upper(p,n):
        x,y,z=p.T;u=abs(y)
        bot=54.-.011*u*u
        top=66-8*s(10,28,u)
        return s(89,104,x)*s(31,24,u)*s(top+1,top-2,z)*s(bot-1.6,bot+1,z)*s(0,1,n[:,0])*s(-.4,3.2,u)
    n=[3539,2826,4352,3690][i]
    g,N=sample_roots(rng,ob,v,n,upper)
    x,y,z=g.T;u=abs(y)
    L=[8.4,1.28,13.4,9.81][i]*rng.uniform(.74,1.17,n)*(.85+.71*s(1,23,u))
    R=rng.uniform(.033,.074,n)
    direction=np.c_[.08-.72*s(8,26,u),np.sign(y)*(.58+.36*s(0,13,u)),-.81-.34*s(6,25,u)]
    direction+=rng.normal(0,.139,(n,3))
    if i==1:direction=.63*direction+.52*N
    sprout(rng,col,ob,FACE[i]+' · 髭',g,N,direction,L,R,.021,.13,BROW[i],[.054,0.,.37,.669][i])


def mane(i,col,ob,p,v):
    rng=np.random.default_rng(1322+i*18)
    # Cut around the pinna, temple and a separate hairline for each actor.
    def field(p,n):
        x,y,z=p.T;u=abs(y)
        back=23+88*s(-69,10,x)+50*s(28,73,x)
        temple=back+[13,3,21,36][i]*s(18,96,x)+22*s(49,17,x)*s(0,29,x)
        ear=s(25,15,np.sqrt(((x+1)*.96)**2+((z-96)*.59)**2))*s(51,72,u)
        bound=temple+3.3*np.sin(.18*y)+1.6*np.sin(.33*x)
        return s(bound-3,bound+2,z)*s(204,184,z)*s(91,59,x)*(1.-ear)*s(82,75,u)*s(-.55,.1,n[:,2])*s(12,38,z)
    n=[22726,49289,34564,32769][i]
    roots,N=sample_roots(rng,ob,v,n,field)
    x,y,z=roots.T;u=abs(y)
    # Partial clumping in a 9 mm lattice on the scalp. A loose second coat
    # of flyaways leaves a continuous silhouette at portrait resolution.
    a=np.arctan2(y/81,(x+21)/102)
    k=np.round(29*a)
    wave=np.sin(2.51*k+1.13*np.round(z/12))
    depth=bell((z-133)/34)
    back=s(19,-78,x)
    L=[27,59,39,32][i]*(.83+back*.46+.17*np.sin(1.23*k)+.44*depth)*rng.uniform(.62,1.14,n)
    L*=.66+.44*s(160,123,z)
    L*=1.-.40*s(-5,26,x)*s(140,104,z)
    omega=np.sin(k*3.36)
    D=unit(np.c_[-.26-.11*depth+.15*wave,np.sign(y)*(.11*depth)+.21*omega,-.95-.14*back])
    t=np.linspace(0,1,14)[None,:,None]
    length=L[:,None,None]
    A=a[:,None,None]
    pr=wave[:,None,None]
    side=np.c_[-np.sin(a),np.cos(a),np.zeros(n)][:,None,:]
    fit=np.column_stack((np.cos(a),np.sin(a),np.zeros(n)))[:,None,:]
    v=roots[:,None,:]+t*length*D[:,None,:]
    variation=rng.normal(0,.064,(n,1,3))
    v+=fit*(-1.+(.167*length+rng.uniform(1,5,(n,1,1)))*np.sin(t*2.22)+t*.039*length)
    v+=side*.061*length*(np.sin(6.7*t+pr)-np.sin(pr))
    v+=fit*.046*length*(np.sin(7.3*t+2.62*pr)-np.sin(2.62*pr))
    v+=variation*t**1.84*length
    v+=.019*length*np.sin(t*TAU*2.+pr)*N[:,None,:]*t
    frizz=rng.binomial(1,.065,(n,1,1))
    v+=frizz*t*length*rng.normal(0,.128,(n,1,3))
    # Keep the line of the pinna and the edge of the linen coif free.
    view=v[:,:,1]
    allow=70.+14.*s(125,80,v[:,:,2])
    ear=bell((v[:,:,0]+2)/19)*bell((v[:,:,2]-94)/28)
    view-=np.sign(view)*np.maximum(0,abs(view)-68)*ear
    if not i:
        ratio=np.hypot((v[:,:,0]+14)/108,v[:,:,1]/89.5)
        k=np.minimum(1.,1./np.maximum(ratio,.01))
        v[:,:,0]=(v[:,:,0]+14)*k-14.
        v[:,:,1]*=k
    # Keep the sideburns and the lower back above the mantle.
    v[:,:,2]=np.maximum(v[:,:,2],-12+np.maximum(-v[:,:,2],0.)*.12)
    radii=rng.uniform(.032,.074,(n,1))*(1-.94*t[0,:,0]**1.73)
    flags=rng.random(n)<[.032,.0,.404,.765][i]
    for b,swatch in [(False,LOCK[i]),(True,'96836b')]:
        mask=flags==b
        if mask.any():strands(col,FACE[i]+(' · 鬓霜'if b else ' · 鬓发'),v[mask],radii[mask],hair(swatch),ob)


def thinning(i,col,ob,p,v):
    """Sparse swept crown with more coverage at the temples."""
    rng=np.random.default_rng(1375+i)
    def patch(P,N):
        x,y,z=P.T
        line=67.-22*bell((abs(y)-37)/22)
        return s(158,199,z)*s(line,line-15,x)*(.42+.52*s(17,59,abs(y)))
    n=21354
    root,N=sample_roots(rng,ob,v,n,patch)
    x,y,z=root.T
    T=unit(np.c_[-1.1*np.ones(n),.37*np.sign(y)-.44,-.38*np.ones(n)])
    T=unit(T-N*np.sum(T*N,axis=1)[:,None])
    tangent=unit(np.cross(T,N))
    lengths=rng.uniform(21,45,(n,1,1))
    t=np.linspace(0,1,14)[None,:,None]
    arc=1.168*(t**1.63)
    phase=(np.sin(y*.39)+np.sin(x*.35))[:,None,None]*1.7
    swirl=(2.5*np.sin(t*6.2+phase)+rng.normal(0,3.,(n,1,1)))*t
    fly=rng.normal(0,.047,(n,1,1))+rng.binomial(1,.08,(n,1,1))*.178
    v0=root[:,None,:] +T[:,None,:]*lengths*(t-.071*t*t)+swirl*tangent[:,None,:]
    v0+=N[:,None,:]*(-.58+lengths*(np.sin(t*2.48)*.34-.1*t+.056*t*np.sin(8.*t+phase)+t*fly))
    v0+=rng.normal(0,1,(n,1,3))*t*2.
    rad=rng.uniform(.028,.064,(n,1))*(1.-.927*t[0,:,0]**1.5)
    grey=rng.random(n)<.81
    for b,swatch in [(False,LOCK[i]),(True,'a69582')]:
        pick=grey==b
        strands(col,FACE[i]+(' · 银发' if b else ' · 发缕'),v0[pick],rad[pick],hair(swatch),ob)

