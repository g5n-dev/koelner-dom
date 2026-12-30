"""Hand fitting in a local palmar frame. Five independent fingers, with a
cylindrical constraint on the pads of the four fingers opposing the thumb.
The radius of the lever in crane/rig.py is 27 millimetres. The world-space
matrix of the left grip is inherited from K104 without offset."""
from workshop import *
from visage import FACE,PIG
from costume import pipe
# Parameter down the hand, dorsal midline and transverse finger centre,
# measured on Dan Ulrich's input topology from metacarpus to fingertip.
DIGITS=(
[(80,30,-3),(103,34,-3),(121,39.7,-2.3),(142,45,-1.8),(163,50.,4.7),(180,52.7,11.2),(190,53.7,13.4)],
[(80,9,-1),(103,10,-3),(120,11.8,-3.3),(149,14,-2.5),(170,16.4,3.9),(183,17.6,9.4),(205,18.8,15.4)],
[(80,-10,1.2),(104,-11,-1),(118,-11.9,-.3),(145,-14,.61),(160,-13.8,8.1),(175,-12.7,14.3),(194,-11.6,21.)],
[(80,-28,5.),(103,-34,7.4),(115,-38,8.),(130,-43.5,10.4),(143,-47.4,14.4),(159,-49.9,19.4),(168,-50.8,20.)])
SETS=[{19,16,3},{18,15,4},{17,14,5},{13,12,11},{23,22,21}]
def components(p,f,g):
    n=len(p);flags=np.zeros((6,n),dtype=float)
    for face,label in zip(f,g):
        j=next((k for k,group in enumerate(SETS)if label in group),5)
        if label!=10:flags[j,face]+=1
    x,y,t=p.T;t=-t
    for j,path in enumerate(DIGITS):
        a,b,c=V(path).T
        weight=bell((x-np.interp(t,a,b))/15)
        flags[j]+=weight*s(50,90,t)*s(121,96,t)*3
    thumb=s(28,51,x)*s(22,64,t)*s(123,94,t)*s(-1.,19,y)
    flags[4]+=5.4*thumb
    extra=np.where(flags.sum(0)==0)[0]
    for k in extra:
        flags[5 if t[k]<50 else (4 if x[k]>70 else int(np.argmin([abs(x[k]-np.interp(t[k],a,b))for a,b,c in map(lambda d:V(d).T,DIGITS)]))),k]=1.
    weights=flags/flags.sum(0)[None,:]
    # Interpolate only near boundaries. Each nail inherits exactly one digit.
    edges=np.array([(a,b)for face in f for a,b in zip(face,face[1:]+face[:1])],dtype='i').T
    a,b=edges;size=np.bincount(a,minlength=n)
    for k in range(6):
        near=np.array([np.bincount(a,weights=layer[b],minlength=n)for layer in weights])/np.maximum(1,size)
        weights=tint(weights,near,.44)
    return weights/np.maximum(1e-6,weights.sum(0))
def canonical(p,f,g):
    x,y,z=p.T
    t=-z
    weights=components(p,f,g)
    names=[33.1,10.52,-10.66,-29.78]
    u=.94*x;w=.97*y
    for j,path in enumerate(DIGITS):
        t0,x0,w0=V(path).T
        amt=weights[j]*s(78,113,t)
        u+=amt*(names[j]-np.interp(t,t0,x0)*.94)
        w-=amt*np.interp(t,t0,w0)*.97
    return u,w,t,weights
def curl(p,f,g,side,angle=1.):
    u,w,t,weights=canonical(p,f,g)
    amount=np.sum(weights[:4]*V([.83,1.,1.17,1.34])[:,None],axis=0)
    flex=.41*angle*amount
    # Integrate along the flexed proximal and middle phalanges.
    dt=np.maximum(t-97,0.)
    m=np.linspace(.017,.984,32)
    q=dt[:,None]*m
    a=flex[:,None]*(.50*s(0,8,q)+.87*s(25,46,q)+.74*s(53,69,q))
    b=a[:,-1]
    Z=np.minimum(t,97.)+dt*np.mean(np.cos(a),axis=1)-w*np.sin(b)
    W=dt*np.mean(np.sin(a),axis=1)+w*np.cos(b)
    # Rotate the thumb around the carpometacarpal joint towards the other pads.
    aa=weights[4]*s(22,81,t)*(.41+.32*angle)
    xx,yy=u-30,w-4
    U=30+xx*np.cos(aa)-yy*np.sin(aa)
    W+=xx*np.sin(aa)+yy*(np.cos(aa)-1)
    return V([-U,-side*W,Z*.947]).T
def grip(p,f,g,side=1,r=27.):
    u,w,t,weights=canonical(p,f,g)
    # The palm is much wider than it is thick. Its central contact rolls
    # over the top tangent. The digits turn at different MCPs.
    palmar=t*.833-61.
    bend=np.dot(V([.035,0.,.05,.12]),weights[:4])
    h=r+10.3
    a=np.maximum(0.,(palmar+6.4)/h)
    a+=(.102+bend)*s(32,107,t)
    rim=h-w+(1-s(53,111,t))*3.8
    x=np.minimum(0.,palmar+6.4)+rim*np.sin(a)-6.4
    z=rim*np.cos(a)+10*s(56,0,t)
    y=-side*u
    # Opposable thumb travels down the other side of the handle.
    x0,y0,t0=p.T
    base=np.interp(t,[27,38,55,72,87,105,116],[36,45,57,64,73,85,90])
    depth=np.interp(t,[27,38,55,72,87,105,116],[15,16,18,19,23,24.7,25])
    off=x0-base
    b=s(24,68,x0+.22*(y0-20))*(1.-s(71,106,t)*s(68,53,x0))*s(142,117,t)
    theta=.771+(t-34)*.0242+.014*off
    tight=s(26,16,r)
    theta-=.169*tight*s(84,111,t)
    rad=r+11.64+.767*off+.22*(depth-y0)
    x=x*(1.-b)-b*rad*np.sin(theta)
    y=y*(1.-b)-b*side*(48.+8.6*np.sin(1.35*theta)+11.5*tight*s(68,103,t)-.98*(y0-depth)+.20*off)
    z=z*(1.-b)+b*rad*np.cos(theta)
    # A thin safety margin absorbs Catmull-Clark contraction and the chord error.
    radius=np.hypot(x,z)
    floor=r+.55
    d=radius-floor
    k=(floor+.5*(d+np.sqrt(d*d+2.1)))/np.maximum(.01,radius)
    return np.c_[x*k,y,z*k]
def hand(i,col,parent,side,pose='rest',r=27.,level=1,angle=1.):
    p,f,g,uv,_=read('manus')
    title=FACE[i]+(' · 左手' if side>0 else ' · 右手')
    coords=grip(p,f,g,side,r)if pose=='grip'else curl(p,f,g,side,angle)
    reverse=side>0
    if reverse:
        f0=[q[::-1]for q in f]
        off=0;uv0=[]
        for q in f:
            uv0.extend(uv[off:off+len(q)][::-1])
            off+=len(q)
    else:f0,uv0=f,uv
    ob=source(meshpart(col,title,coords,f0,skin(True),parent,uv=uv0),'Hand  - Realistic')
    nail=plain('bc8c79',.353,0.,.11)
    ob.data.materials.append(nail)
    ob.data.polygons.foreach_set('material_index',(g==10).astype('i'))
    ob.data.attributes.new('Study','FLOAT_VECTOR','POINT').data.foreach_set('vector',p.astype('f').ravel())
    v=smooth_copy(ob,level)
    buf=np.empty(v.size,dtype='f');ob.data.attributes['Study'].data.foreach_get('vector',buf)
    ob.data.attributes.remove(ob.data.attributes['Study'])
    x,y,z=buf.reshape(-1,3).T.astype(float);t=-z
    age=[.52,.18,1.,.83][i]
    tip=s(102,179,t)+s(57,92,x)*s(37,105,t)
    colr=tint(rgb(PIG[i]),rgb('bf7861'),.42*s(-14,18,y)+tip*.41)
    k=bell((t-104+.003*x*x)/12.)+bell((t-149+.004*x*x)/6.)+.77*bell((t-175+.005*x*x)/5.)
    colr=tint(colr,rgb('954a37'),.36*k+.23*tip)
    folds=np.zeros_like(t)
    for q in [3.,8.,12.,101.,143.,148.,172.,176.]:
        folds+=bell((t-q+2.2*np.cos(.074*x)+.003*x*x+.53*np.sin(.54*x))/.74)
    n=normals(ob)
    ridge=np.sin(x*.27+np.sin(t*.059)*.74)
    vein=bell((ridge+.21)/.32)*s(101,60,t)*s(17,38,t)*s(0,-12,y)
    colr=tint(colr,rgb('776855'),.27*vein)
    colr*=1.-.16*folds[:,None]
    d=(.24+.49*age)*vein-.21*folds
    v+=n*d[:,None]
    if pose=='grip':
        radius=np.hypot(v[:,0],v[:,2])
        k=np.maximum(1.,(r+.36)/radius)
        v[:,0]*=k;v[:,2]*=k
        ob['Handle radius mm']=r
    if pose=='grip':
        # Float weight on the wrist for the sleeve transition.
        bind(ob.data,'Wrist',s(18,-48,t),False)
    put(ob,v)
    bind(ob.data,'Carnation',colr)
    bind(ob.data,'Sebum',.18+.12*np.minimum(1.,k),False)
    return ob
def preview(i,col,n):
    if n==1:
        o=hand(i,col,None,1,'grip',level=2)
        pipe(col,None,'Handle',[[0,-171,0],[0,-135,0],[0,139,0],[0,165,0]],27,weave('8f522a','leather'),80,up=(0,0,1))
        radius=np.hypot(*smooth_copy(o,0)[:,::2].T)
        print('Min. radius',radius.min(),'touch',np.sum(radius<28.))
    else:
        o=hand(i,col,None,1,level=2,angle=1.34)
        o.rotation_euler=(0.,math.pi*.46,0.);o.location=(-.063,0.,-.005)

