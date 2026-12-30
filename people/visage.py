"""Facial sculpture, gaze and lid deformation.
The inputs are CC0. Face set boundaries, pores, eyebrows and expressions
remain editable, without a required add-on, rig driver or linked skin files.
"""
from workshop import *
FACE=['近轮 · 赤衣','远轮 · 蓝衣','牵索 · 绿衣','石作 · 褐肩']
SHIFT=59.4
AGE=[.49,.15,1.,.88]
PIG=['ac6d53','ba8167','a86f54','ae735b']
BROW=['402318','47271c','48342a','655348']
LOCK=['41221a','562e1b','675141','695143']
def shape(i,p):
    X,Y,Z=p.T
    A=abs(Y)
    x=X.copy()+SHIFT;y=Y.copy();z=Z.copy()
    front=s(-27,32,X)
    def area(a,b,r,w):return front*bell((A-a)/r)*bell((Z-b)/w)
    T=area(0,11,42,32)
    x+=[6.,-1.,3.2,2.3][i]*T
    z+=[-3.8,3.,-4.2,-.4][i]*T
    x-= [1.6,.4,2.1,.55][i]*area(0,9,4,9)
    # Facial width, jaw, zygomatic arch, temple and sub-malar hollow.
    y+=np.sign(y)*([4.6,-4.5,-.5,3.6][i]*s(20,59,A)*bell((Z-41)/46)*s(-92,-24,X)
          +[2.3,-1.6,4.3,1.9][i]*area(54,82,28,19)-[1.8,1.1,3.3,2.42][i]*area(50,56,20,16))
    x+=[3.,1.4,2.8,1.7][i]*area(43,87,20,16)
    x-=[2.2,.3,3.7,2.89][i]*area(44,55,22,20)
    # Nose tip, septum and bridge. Descent and a subtle unilateral deviation.
    k=area(0,80,17,16)
    x+=k*[3.,-3.2,5.4,3.89][i]+[1.5,-2.1,4.6,-1.8][i]*area(0,101,8,15)
    y+=([-.75,.59,1.64,-.94][i]+Y*[.14,-.097,.089,.201][i])*area(0,86,19,26)
    z+=k*[-1.8,2.5,-3.3,-2.12][i]
    x+=[3.7,1.2,3.35,2.39][i]*area(18,134,30,9)
    z+=area(16,136,22,9)*[-1.86,1.45,-1.2,-.81][i]
    z+=np.sign(Y)*.91*area(30,139,20,9)
    # The corners compress independently. Preserve the inner vermilion seam.
    k=area(18,44,16,14)
    y+=Y*[.084,.005,.102,-.066][i]*k
    z+=k*([-1.2,2.1,-2.9,-.85][i]+[.67,-.3,.86,-.54][i]*np.sign(Y))
    z+=(44-Z)*area(0,44,30,14)*[.31,.046,.49,.27][i]
    x-=area(0,44,23,13)*[1.4,-.72,2.14,.84][i]
    # Transition from the neck into the concealed part of the doublet.
    k=s(-4,-100,Z)
    x=x*(1-.54*k)-6*k;y*=1-.65*k
    z+=s(-31,-150,Z)*40
    return np.column_stack((x,y,z))

def detail(i,q,p):
    X,Y,Z=p.T;A=abs(Y)
    x,y,z=q.T
    age=AGE[i]
    front=s(-17,18,X)
    def area(a,b,r,w):return front*bell((A-a)/r)*bell((Z-b)/w)
    d=(A-32)
    # Soft fold at the rim of the orbital fat pad with paired compression lines.
    h=101.7+.022*d*d+1.34*np.sign(Y)+.157*d+.36*np.sin(d*.54)
    bag=area(33,103,17,9)
    x+=(1.61*age+.19)*bag-(.32+1.17*age)*area(33,h,15,1.64)
    x-=.62*age*area(33,h-4,15,1.24)
    for k in range(4):
        height=115-(A-46)*(.10+.23*k)+(k-1.5)*1.47+.73*np.sin(Y*.47+k)
        x-=area(56,height,9,1.)*age*.69
    # Furrows of the forehead and glabella.
    wrinkle=np.zeros(len(x))
    for k in range(4):
        h=146+k*6.4+.70*np.sin(Y*.35+.79*k)+1.6*np.sin(Y*.124+2*k)+2.7*np.sin(A*.082)
        wrinkle+=area(12,h,35,1.15)*(.65-.12*k)
        x+=area(15,h-1.7,38,1.3)*.18*age
    wrinkle+=area(4.6+.12*(Z-134),135,1.7,9)
    wrinkle+=.48*area(11+.23*(Z-135),137,1.4,7)
    # Expression lines from the nostril round the corners of the mouth.
    nas=18+.46*(73-Z)-.0063*(Z-55)**2
    fold=area(nas,56,1.9,21)*s(80,69,Z)
    wrinkle+=fold*[1.31,.73,1.38,1.18][i]
    x+=area(nas+4,53,3.8,17)*age
    x-=wrinkle*(.44+1.59*age)
    # A shallow asymmetric healed cut at the temple of the near worker.
    mark=bell((Y+45-(Z-139)*.30)/.97)*bell((Z-139)/9)*front*(i==0)
    x-=.56*mark
    # Restrained, separate colour zones for exposed vs sheltered skin.
    col=np.tile(rgb(PIG[i]),(len(q),1))
    cheek=area(43,80,24,22)
    nose=area(0,80,17,12)
    eye=area(31,114,20,13)
    ear=s(68,80,A)*s(-22,-41,X)*s(19,67,Z)
    forehead=area(0,154,47,25)
    beard=front*s(64,38,Z+16*np.sin(.05*A))*(1-s(71,78,A))
    col=tint(col,rgb(['b6573f','c86f57','b0654e','b4795d'][i]),np.clip(.59*cheek+.64*nose+.80*ear,0,1))
    col=tint(col,rgb('724135'),(.55+.17*age)*eye)
    col=tint(col,rgb('793328'),.77*area(33,111,14,2.1)+.60*area(18,114,3,2))
    col=tint(col,rgb('cea37d'),.20*forehead+.27*mark)
    col=tint(col,rgb('615956'),[.29,.146,.36,.33][i]*beard)
    rim=(44.-Z+.8*np.cos(A*.54))
    edge=s(27,13,A)
    upper=8+1.8*bell((A-7)/4)-2.2*bell(A/3)
    mask=s(27,21,A)*s(-upper*edge-1.6,-upper*edge+.31,rim)*s(10*edge+1.8,10*edge-.5,rim)*s(33,46,X+.009*A*A)
    lip=tint(rgb('893e35'),rgb('b95d4d'),s(-2,4,rim))
    col=tint(col,lip,.87*mask)
    col*=1.-(.122*wrinkle+.04*fold+.08*area(0,65,17,3)+.29*area(0,43,26,1.3))[:,None]
    # Sub-millimetric vertical ridges over the lips, a ruddy waterline,
    # broken pigment around the eyes, sun lentigines and limited freckling.
    x+=mask*(.074*np.sin(3.71*Y+.83*np.sin(Z*.71))+.052*np.cos(Y*5.21-.37*Z))
    mouth=area(0,43,23,2.51)
    col*=1.-.39*mouth[:,None]
    tear=area(18,114,2.93,1.84)
    col=tint(col,rgb('963b32'),tear*.78)
    col=tint(col,rgb('77533c'),age*.16*(.3*forehead+area(55,130,17,42)))
    j=np.sin(.12*Y+3.2*i)+np.sin(.15*Z+Y*.13)+np.cos(X*.097+Z*.11)
    col*=(1+.027*j[:,None]*np.array([.71,1.17,1.3]))
    rng=np.random.default_rng(14123+i)
    patina=np.zeros(len(x))
    for side in [-1,1]:
        subset=np.flatnonzero((Y*side>0)&(X>1)&(Z<164)&(Z>16))
        px,py,pz=x[subset],y[subset],z[subset]
        pigment=np.zeros_like(px)
        for n in range([106,184,169,148][i]):
            y0=rng.uniform(3,70)*side;z0=rng.choice([rng.normal(84,15),rng.uniform(39,159)])
            r=rng.uniform(.19,.78)
            if i==2 and n%12==0:r+=rng.uniform(.36,1.16)
            dist=((py-y0)/r)**2+((pz-z0)/(r*1.19))**2
            pigment+=rng.uniform(.11,.59)*np.exp(-np.minimum(dist,30))
        patina[subset]=np.clip(pigment,0,.67)
    patina*=(1.-mask)*.82
    col=tint(col,rgb('64311c'),patina)
    oil=np.clip(.23+.73*nose+.34*forehead+.56*mask+.31*cheek+.30*eye,.06,.94)
    return col,oil

def blink(p,v):
    X,Y,Z=p.T
    from grooming import edge
    U=abs(Y)
    top=edge(U,True);bot=edge(U,False)
    mid=(top+bot)*.5
    h=(top-bot)*.5
    dz=Z-mid
    k=s(h+np.where(dz>0,12.,8.),h-.25,abs(dz))*s(12,24,X)*s(17,22,U)*s(48.7,45,U)
    sag=np.where(dz>0,-1.531*h,.533*h)
    z=sag*k
    # Cap the eyeball correction at the outer corner. The surrounding soft
    # tissue must slide inwards rather than stretching the orbital fat pad.
    d=U-32.3
    x=(np.sqrt(np.maximum(1.,12.42**2-(Z+z-116.73)**2-d*d))-
       np.sqrt(np.maximum(1.,12.42**2-(Z-116.73)**2-d*d)))
    x=np.clip(x,-.5,.95)*k+.24*k
    return v+np.column_stack((x,0*z,z))

def sculpt(i,col,parent=None,level=1):
    p,f,g,uv,cen=read('visage')
    tag=FACE[i]+' · 面部'
    ob=source(meshpart(col,tag,shape(i,p),f,skin(),parent,uv=uv),'Head (Animation) - Realistic')
    # The neutral field is interpolated by Catmull-Clark in the same topology.
    if level:
        a=ob.data.attributes.new('Study','FLOAT_VECTOR','POINT')
        a.data.foreach_set('vector',p.astype('f').ravel())
    v=smooth_copy(ob,level)
    if level:
        vals=np.empty(v.size,dtype='f')
        ob.data.attributes['Study'].data.foreach_get('vector',vals)
        p=vals.reshape(-1,3).astype(float)
        ob.data.attributes.remove(ob.data.attributes['Study'])
    t,oil=detail(i,v,p)
    fine=np.random.default_rng(737+i)
    # Physical displacement complements the Cycles pore field in close light.
    v+=normals(ob)*(fine.normal(0,.048,(len(v),1))*s(8,45,p[:,0])[:,None])
    put(ob,v)
    bind(ob.data,'Carnation',t);bind(ob.data,'Sebum',oil,False)
    ob.data.name=tag
    return ob,p,v,cen+V([SHIFT,0,0])


def eye_pair(i,col,centre,parent):
    iriscol=['55321c','384c46','382616','524a36'][i]
    eyes=[]
    for side in [-1,1]:
        name=FACE[i]+' · '+('左眼' if side==1 else '右眼')
        c=centre*V([1,side,1])
        ob=part(col,name,None,parent)
        ob.empty_display_size=.006
        ob.location=c*.001
        # Positive local X looks forward, positive world Y to the sitter's left.
        ob.rotation_euler=(0,[.11,.072,-.04,.211][i],[.021,-.08,.10,-.011][i]-.022*side)
        eyes.append(ob)
        rng=np.random.default_rng(224+11*i+side)
        m=280
        u=np.arange(m)*TAU/m
        p=[.06,1.15,1.92,1.99,2.02,2.06]+list(np.linspace(2.1,5.9,29))+[6.,6.1]
        p=V(p)
        arc=np.linspace(math.asin(6.17/12.04),PI-.008,42)
        r=np.r_[p,12.04*np.sin(arc)]
        x=np.r_[9.81+.42*np.minimum(1.,p/4)+.061*np.sin(5*p),12.04*np.cos(arc)]
        n=len(r)
        A,B=np.meshgrid(u,r)
        w=rng.random(m)[None,:]
        fibril=np.sin(A*91+np.sin(B*3.+np.cos(27*A))*.38)
        a=.42+.84*w+.25*fibril+.23*np.sin(23*A+B*.43)+.16*np.sin(46*A+np.sin(17*A))
        a*=1.+.18*rng.uniform(-1,1,A.shape)
        a*=.65+.4*bell((B-3.6)/1.9)
        xx=x[:,None]+.056*a*bell((B-4)/1.3)
        v=np.stack((xx,B*np.cos(A),B*np.sin(A)),axis=-1)
        colr=tint(rgb(iriscol),rgb('7a5b36'),.53*bell((B-2.8-.34*np.sin(12*A))/.55))*np.maximum(.15,a[...,None])
        colr=tint(colr,rgb('241815'),s(4.9,5.98,B))
        colr=tint(colr,rgb('110a09'),s(2.45,2.25,B))
        white=tint(rgb('a7958b'),rgb('763f3b'),.59*s(5.4,10,B))
        white*=1.-.22*bell((np.sin(A*18+1.3*np.sin(B*2.+np.cos(A*31))+.6*np.sin(41*A))/.118))[:,:,None]*s(5.9,10.7,B)[:,:,None]
        colr=tint(colr,white,s(5.8,6.26,B))
        ob1=meshpart(col,name+' · 虹膜 / 瞳孔',v.reshape(-1,3),loft(n,m,flip=True),eye(),ob)
        bind(ob1.data,'Iris',colr.reshape(-1,3))
        # Thin convex optical cover. The real Fresnel reflection is the catchlight.
        arc=np.linspace(.002,1.71,42)
        x=12.142*np.cos(arc)+.97*bell(arc/.33)
        r=12.142*np.sin(arc)
        a,b=np.meshgrid(u[::2],r)
        v=np.stack((np.broadcast_to(x[:,None],a.shape),b*np.cos(a),b*np.sin(a)),axis=-1)
        meshpart(col,name+' · 角膜',v.reshape(-1,3),loft(len(r),len(u[::2]),flip=True),wet(),ob)
    return eyes

