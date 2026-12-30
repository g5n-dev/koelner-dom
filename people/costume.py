"""The tailor's bench. Pattern-cut cloth surfaces, piping, buttonholes and
hand stitches. The colours echo the teaching maquettes of the crane study.
"""
from workshop import *
from visage import FACE
COST=['92432b','2c5060','3c5144','9a5b4a']
CUFF=['662f20','243942','314237','66382b']
HOOD=['693329','96513a','a77d50','504337']
CUFFLIN=['c59c60','c3ac84','c69f62','d8bc93']
CAP=['d5c2a2','8b3826','937448']
def spline(p,steps=7):
    p=V(p,dtype=float)
    d=np.gradient(p,axis=0)
    t=np.arange(steps)[None,:,None]/steps
    w=t*t*(3-2*t)
    vals=p[:-1,None,:]*(1-w)+p[1:,None,:]*w+d[:-1,None,:]*(t-2*t*t+t**3)+d[1:,None,:]*(t**3-t*t)
    return np.vstack((vals.reshape(-1,p.shape[1]),p[-1:]))
def pipe(col,parent,tag,w,rad,mat,n=8,up=(0,0,1),closed=False):
    p=V(w)
    if closed:
        p=np.concatenate((p,p[...,0:1,:]),axis=-2)
        if not np.isscalar(rad):rad=np.concatenate((rad,rad[...,0:1]),axis=-1)
    v,f=tube(p,rad,n,up)
    return meshpart(col,tag,v,f,mat,parent)
def stitches(col,parent,tag,points,color,width=.44,l=3.92):
    d=V(points)
    q=np.r_[0.,np.cumsum(norm(d[1:]-d[:-1]))]
    count=max(3,int(q[-1]/l))
    w=np.arange(count)[:,None]+V([.09,.25,.53,.79,.89])[None,:]
    u=w*q[-1]/count
    t=np.stack([np.interp(u,q,dim) for dim in d.T],axis=-1)
    inter=unit(np.gradient(t,axis=1))
    up=V([0.,0.,1.]) if np.median(abs(inter[:,:,2]))<.61 else V([1.,0.,0.])
    n=unit(np.cross(inter,up))
    t=t+np.sin(np.arange(5)*PI/4)[None,:,None]*n*width*.72
    r=V([.46,.93,1.,.92,.51])*width
    return pipe(col,parent,tag,t,r,weave(color,'seam'),6,up)
def drape(col,parent,tag,pts,fabric,flip=False,hem=0.,ends=True):
    pts=V(pts)
    n,m,_=pts.shape
    v=pts.reshape(-1,3)
    f=loft(n,m,ends,flip)
    ob=meshpart(col,tag,v,f,fabric,parent)
    if hem:
        sol=ob.modifiers.new('里衬 · mm','SOLIDIFY')
        sol.thickness=hem*.001;sol.offset=-1;sol.use_even_offset=False
    return ob
def hat(i,col,ob):
    M=160
    th=np.arange(M)[None,:]*TAU/M
    ca=np.cos(th);sa=np.sin(th)
    # Tuned to each supraciliary arch. The coif extends below the ear.
    crown=[
     [[143,-11,114,94],[150,-12,116,95],[162,-14,116,96],[182,-17,116,94],[208,-22,110,87],
      [226,-29,98,79],[243,-39,77,63],[251,-49,53,42],[256,-55,28,22],[257,-57,.6,.5]],
     [[150,-11,117,102],[173,-15,123,106],[186,-13,119,102],[205,-16,123,104],[236,-36,119,100],
      [261,-55,105,93],[274,-82,82,77],[275,-110,60,58],[269,-144,41,37],[249,-172,20,21],[230,-179,.4,.5]],
     [[145,-15,119,101],[175,-16,126,105],[193,-19,126,103],[206,-18,126,104],[226,-22,119,101],
      [245,-27,114,94],[258,-46,102,89],[261,-52,84,79],[257,-67,62,66],[249,-76,31,35],[245,-83,.6,.41]]
    ][i]
    a=spline(crown,9)
    T=np.arange(len(a))[:,None]/(len(a)-1)
    z,x,w,b=[q[:,None] for q in a.T]
    d=(np.sin(12*th+2.8*T)+.53*np.sin(7*th-7*T)+.34*np.sin(19*th+11*T+np.sin(6*th))+.18*np.cos(32*th-3*T))
    pieces=(.51*np.sin(4*th+12*T)+np.sin(8*th+3*T))*2.65
    side=ca-.92*np.sin(th)
    f=np.sin(PI*T)**.74
    delta=(d*[2.12,4.24,3.97][i]*f+pieces*f)*s(.98,.75,T)
    delta+=2*np.sin(27*T+np.sin(5*th)+1.02*np.cos(8*th)-5.2*ca)*s(.49,.05,T)
    # Extra ease across the forehead to avoid compressing the scalp.
    X=x+(w+delta)*ca+6.5*ca*s(.65,.02,T)
    Y=(b+delta)*sa+[.5,21,-14][i]*T**2
    Z=z+(11*ca-3.7*sa+2.6*np.cos(3*th))*s(.76,.03,T)
    Z+=s(.23,.67,T)*(2.81*d+2.82*np.cos(5*th-3.46*T))*s(.99,.61,T)
    if i==0:
        slip=s(.81,.24,ca)*s(.44,.01,T)
        Z-=slip*(42+42*bell(ca/.36)+12*np.sin(th*3.1))
        X-=slip*6.5*s(.46,-.51,ca)
        Y+=slip*3*sa
    points=np.stack((X,Y,Z),axis=-1)
    tag=FACE[i]
    tex=weave(CAP[i],'linen' if not i else 'wool')
    drape(col,ob,tag+' · 帽冠',points,tex,hem=1.45)
    # Hand felled seams in the coif and the two soft caps.
    cord=weave(['c1a986','5e231b','755434'][i],'seam')
    for u in ([32,128]if i==0 else[58,138]):
        ctr=points[:-(2+i),u,:]
        radial=unit(np.cross(np.roll(points,-1,axis=1)[:len(ctr),u]-np.roll(points,1,axis=1)[:len(ctr),u],np.gradient(ctr,axis=0)))
        line=ctr+1.04*radial
        pipe(col,ob,tag+' · 帽缝',line,1.06,tex,8,(0,1,1))
        stitches(col,ob,tag+' · 藏针',line+radial*.82,CUFFLIN[i],.313)
    R=V([np.cos(th[0]),np.sin(th[0]),np.zeros(M)]).T
    if not i:
        edge=points[0]+R*.98
        pipe(col,ob,tag+' · 帽缘',edge,2.42,tex,10,(0,0,1),True)
        stitches(col,ob,tag+' · 帽缘压线',np.vstack((edge,edge[:1]))+2.18*R[np.arange(M+1)%M],'a58d67',.43)
        # Linen ties, flattened into a ribbon, curve under the jaw.
        for r in (-1,1):
            path=spline([[-7,r*98,68,17.],[6,r*88,47,15],[28,r*73,25,12],[54,48*r,0,10],[61,r*23,-12,9],[64,r*2,-13,8],
                         [66,r*-6,-17,9],[68,-r*13,-26,8],[61,-r*17,-42,7]],7)
            k=path[:,:3];w=path[:,3,None]
            t=unit(np.gradient(k,axis=0));j=unit(np.cross(t,(1,0,0)));h=unit(np.cross(t,j))
            a=np.arange(14)[None,:,None]*TAU/14
            ribbon=k[:,None,:]+h[:,None,:]*w[:,None,:]*.49*np.cos(a)+j[:,None,:]*1.26*np.sin(a)
            drape(col,ob,tag+' · 系带',ribbon,tex,True)
        return
    # A rolled, lined band, with real thickness and a second row of stitches.
    a=spline([[2,-8],[8,-9],[13,-5],[16,3],[16,12],[16,21],[14,31],[12,33],[10,32],[5,20],[2,3],[2,-8]],4)
    u,z=[e[:,None] for e in a.T]
    small=np.cos(8*th+.11*z)+1.65*np.sin(3*th+.038*z)+np.cos(17*th+.06*z)
    pos=points[0][None,:,:]+R[None,:,:]*(u+small)[:,:,None]+V([0.,0.,1.])*(z+small)[:,:,None]
    drape(col,ob,tag+' · 翻檐',pos,weave(['','702d20','816341'][i]))
    for q in [10,23]:
        edge=pos[q]
        pipe(col,ob,tag+' · 翻檐滚边',edge,1.15,cord,9,closed=True)
        stitches(col,ob,tag+' · 回针',np.vstack((edge,edge[:1]))+R[np.arange(M+1)%M]*.72,CUFFLIN[i],.38)


def button(col,tag,parent,centre,r,mat):
    u,t=np.meshgrid(np.arange(32)*TAU/32,np.linspace(-1.559,1.559,19))
    v=np.stack((np.sin(t),np.cos(t)*np.cos(u),np.cos(t)*np.sin(u)),axis=2)
    return meshpart(col,tag,(v*V(r)+V(centre)).reshape(-1,3),loft(19,32),mat,parent)
def outline(prof,n=128,m=6,wrinkles=0.,phase=0.,pinch=0.):
    table=spline(prof,m)
    z,x,a,b=[q[:,None]for q in table.T]
    angle=np.arange(n)[None,:]*TAU/n
    if callable(wrinkles):d,h=wrinkles(angle,z)
    else:
        d=.63*(np.sin(8*angle+phase+z*.038)+.49*np.sin(13*angle+phase-z*.04)+.36*np.sin(21*angle+phase+z*.019))*wrinkles
        h=np.zeros_like(d)
    return np.stack([x+(a+d)*np.cos(angle),(b+d)*np.sin(angle),z+h],axis=-1)
def maincloth(i,col,parent,rig):
    n=144
    def ease(t,z):
        # The waist belt suppresses pleats near the buckle. Above it, oblique
        # folds run in tension towards the sleeve heads and the armpit.
        u=3.15*np.sin(3*t+z*.005+i)+11.31*np.cos(t)
        a=t+.05*np.sin(z*.014+5*t+i)+.002*z*s(221,454,z)
        f=4.26*np.cos(11*a)+1.74*np.cos(17*a+.31)+1.58*np.cos(23*a-.8)+.88*np.sin(44*a)
        lap=1-s(-7,114,z)
        yoke=s(137,178,z)*s(503,451,z)
        j=np.sin(.061*z+u+i)+.62*np.sin(.129*z+1.27*u)+.43*np.sin(.192*z+u*.7)
        hip=lap*(f*2.19+1.26*j)
        diagonal=(np.sin(z*.087+12*np.sin(t)+i)+.56*np.sin(.183*z+17*np.sin(t)))*3.94
        bunch=bell((z-191)/55)*diagonal+bell((z-354)/83)*(.76*diagonal+2.66*j)
        side=s(.15,.65,np.abs(np.sin(t)))
        d=hip+yoke*(side*bunch+f*.88)+(1-side)*j*2.48*yoke
        return d,lap*(np.cos(t)*6+np.sin(5*t+i)*7+4.27*np.sin(9*t-.65*i))
    body=outline([[-172,6,185,232],[-164,6,184,231],[-147,7,182,227],[-120,8,177,222],[-67,8,169,215],
                  [15,8,154,198],[68,6,136,176],[82,2,123,166],[96,0,117,157],[122,0,117,158],
                  [148,0,119,159],[160,3,126,169],[175,8,133,173],[204,9,127,168],
                  [237,7,124,170],[283,12,127,174],[334,15,134,189],[392,14,138,199],
                  [443,8,129,210],[476,1,124,215],[500,-11,110,205],[526,-19,95,164],[552,-16,79,85],
                  [573,-15,70,72]],n=n,wrinkles=ease)
    bx,by,bz=body.transpose(2,0,1)
    room=bell((bz+5)/71)*s(84,31,bz)
    gusset=room*s(-36,64,bx)
    bx+=7.2*gusset
    by+=np.sign(by)*(5.*gusset+2.3*room)*s(52,104,abs(by))
    if i==3:
        # Seated variant. The skirt drapes over nearly horizontal thighs.
        lift=bell((bz-28.)/60.)*s(97,48,bz)
        by+=np.sign(by)*(15*lift+12*room)*s(60,123,abs(by))
        bx+=s(-68,77,bx)*(14*lift+6.*room)
    tag=FACE[i];cloth=weave(COST[i]);accent=weave(CUFF[i])
    def skin(o):
        if rig is None:return
        x,y,z=smooth_copy(o,0).T
        w=s(87,-36,z)
        # Coat tails follow the thighs on the ascent but the belt stays fixed.
        lw=s(-69,69,y);w*=.52+.42*s(-65,87,x)
        if i==3:w=s(98.,-52.,z)*(.38+.535*s(-79.,93.,x))
        rig.fabric(o,'coat',{'coat':1-w,'leg1':w*lw,'leg-1':w*(1-lw)})
    coat=drape(col,None if rig else parent,tag+' · 束腰短衣',body,cloth,hem=2.6)
    skin(coat)
    for j in [0,10]:
        f=body[j].copy()
        f[:,:2]*=1.006
        skin(pipe(col,None if rig else parent,tag+' · 衣摆滚边',f,[3.8,1.6][j>0],accent,10,closed=True))
        if j==10:
            f[:,:2]*=1.005
            skin(stitches(col,None if rig else parent,tag+' · 下摆针脚',np.vstack((f,f[:1])),CUFFLIN[i],.51,4.26))
    # Actual button positions follow the folded cloth, set in a doubled placket.
    placket=body[66:122,0,:].copy()
    placket[:,0]+=1.
    for dy in [-11,10]:
        line=placket+V([.5,dy,0.])
        pipe(col,parent,tag+' · 门襟',line,2.64,accent,8,(0,1,0))
        stitches(col,parent,tag+' · 门襟线迹',line+V([2.7,0.,0.]),CUFFLIN[i],.35,3.73)
    for k,h in enumerate(np.arange(184,439,23.45)):
        x=np.interp(h,placket[:,2],placket[:,0])
        button(col,tag+' · 纽襻',parent,(x+1.5,.5,h),(3.67,10.35,3.15),accent)
        button(col,tag+' · 铜扣',parent,(x+5.42,0.,h),(4.62,5.51,5.4),weave('ac7b43','brass'))
    # A slightly sloped leather belt, saddle stitching and a worn bronze frame.
    ring=outline([[86,0,122,164],[88,0,124,167],[93,0,125,168],[120,0,124,167],
                  [144,0,125,168],[149,0,124,167],[150,0,121,165]],n=n,m=5)
    ring[:,:,2]+=2.5*np.sin(np.arange(n)*TAU/n+.17*i)
    leather=weave('4c281c','leather')
    brass=weave('b3894c','brass')
    drape(col,parent,tag+' · 生皮带',ring,leather,hem=4)
    for k in [7,21]:
        r=ring[k]*V([1.002,1.003,1.])
        line=np.vstack((r,r[:1]))
        stitches(col,parent,tag+' · 皮腰带线',line,'b68a5e',.67,5.5)
    for y0 in [-33,37]:
        pipe(col,parent,tag+' · 带箍',[(132,y0,93),(135,y0,117),(133,y0,145)],3.8,brass,10,(0,1,0))
    for z0 in [92,145]:
        pipe(col,parent,tag+' · 带箍横档',[(132,-33,z0),(136,0,z0),(133,37,z0)],3.52,brass,10)
    pipe(col,parent,tag+' · 扣针',[(137,-36,119),(139,23,118),(134,29,117)],2.9,brass,9)
    for dy in [-95,-76,-54,60,82]:
        x0=124*math.sqrt(1-(dy/167)**2)
        button(col,tag+' · 皮带孔',parent,(x0,dy,118),(2.5,3.6,3.7),plain('24150c'))
    # Flap pouch suspended by a pair of loops at the hip.
    side=1 if i!=2 else -1
    bag=outline([[-66,0,19,8],[-61,0,36,23],[-41,0,59,36],[12,0,64,38],[37,0,57,31],[57,0,50,18],[62,0,42,7]],
                 n=71,m=6,wrinkles=1.5)
    bag+=V([-28,side*192,31])
    drape(col,parent,tag+' · 腰囊',bag,weave('623523','leather'),hem=2.6)
    for dx in [-54,-4]:
        pipe(col,parent,tag+' · 皮襻',[(dx,side*146,145),(dx,side*172,126),(dx,side*184,72),(dx,side*209,52)],
             7.1,leather,8,(1,0,0))
    button(col,tag+' · 皮囊盖',parent,(-25,side*220,55),(56,11,36),weave('4a281e','leather'))
    button(col,tag+' · 囊扣',parent,(-25,side*232,38),(7,4,7),brass)


def shoulder(i,col,parent,rig):
    tag=FACE[i]
    tex=weave(HOOD[i])
    def soft(t,z):
        edge=s(543,409,z)
        k=np.sin(6*t+.0015*z+i)
        fall=19*np.sin(t+.35)+31*np.cos(t*2-1.61)+8*k
        d=np.sin(k*2.15+z*.119+4*np.sin(t*2.4))*(4.2+2.98*np.sin(2*t))
        d+=3.47*np.sin(11*t-.051*z)+2.7*np.cos(5*t+.028*z)
        h=(-26*np.cos(2*t)+4.32*k-3*np.sin(3*t+i)+np.sin(11*t+3.1)*3.2)*edge
        h+=-29*np.cos(t)+6.7*np.sin(t*3+.2*i)+4.66*k
        return d,h
    mantle=outline([[441,-5,164,247],[452,-6,167,244],[463,-7,164,236],[475,-6,160,223],
                    [488,-9,160,214],[513,-9,153,196],[531,-13,137,162],[548,-16,131,148],
                    [561,-10,123,132],[570,-9,127,134],[582,-6,114,118],[591,-6,108,103],
                    [598,-8,96,93],[591,-10,78,77],[575,-11,64,71]],n=133,m=6,wrinkles=soft)
    # Let the cape drape around the sleeve heads, then weight the edge back
    # to the humerus. The added fullness only affects the lower third.
    x,y,z=mantle.transpose(2,0,1)
    t=np.linspace(0.,1.,len(mantle))[:,None]
    h=s(89,204,abs(y))
    x[:]*=1.+(.104+.15*h)*s(.687,.18,t)
    y[:]*=1.+(.114+.103*h)*s(.74,.12,t)
    z[:]+=h*(26.*s(.81,.21,t)+42.*bell((t-.48)/.28))+s(102,152,y)*28.1*bell((t-.48)/.31)
    if i==2:
        y[:]+=s(206,281,y)*18.
        z[:]+=s(202,274,y)*17.
    if i==3:
        # Folded up close to the throat to free both shoulders for the axe.
        x[:]=x*.71-5
        y[:]=y*.396
        z[:]=553+(z-553)*.62+14.*s(38,107,abs(y))
    def skin(ob):
        if rig is None:return
        x,y,z=smooth_copy(ob,0).T
        left=s(147,304,y)*.53;right=s(-147,-304,y)*.53
        rig.fabric(ob,'coat',{'coat':1-left-right,'arm1':left,'arm-1':right})
    P=None if rig else parent
    skin(drape(col,P,tag+' · 披肩风帽',mantle,tex,hem=3.33))
    edge=mantle[0].copy()
    skin(pipe(col,P,tag+' · 肩巾缘',edge,3.36,tex,9,closed=True))
    f=mantle[3]*V([1.007,1.007,1.])
    skin(stitches(col,P,tag+' · 风帽线脚',np.vstack((f,f[:1])),'b69265',.59,4.56))
    # A separate fold crosses the throat and turns under the trailing liripipe.
    pts=spline([[-103,-31,579,27],[-148,-53,530,42],[-163,-38,468,39],[-163,-11,379,33],
                [-158,12,320,28],[-142,27,259,17],[-138,24,229,7],[-134,20,235,2]],8)
    pipe(col,parent,tag+' · 风帽尾',pts[:,:3],pts[:,3],tex,27,(0,1,0))
    # Only a section at the sternum is visible below the hood.
    centre=mantle[13,-2].copy();centre[0]+=2.3
    button(col,tag+' · 披肩别针',parent,centre,(6.1,14,15),weave('926232','brass'))
    button(col,tag+' · 别针心',parent,centre+V([5.,0.,0.]),(2.,9,10),weave('4e321e','brass'))
    button(col,tag+' · 别针铆钉',parent,centre+V([7.,0.,0.]),(1.6,3,3),weave('b99355','brass'))
def garment(i,col,parent,rig=None):
    maincloth(i,col,parent,rig)
    shoulder(i,col,parent,rig)
def sleeve(i,side,col,rig):
    arm='arm'+str(side);forearm='sleeve'+str(side)
    tag=FACE[i]+(' · 左' if side>0 else ' · 右')
    end=553 if i==2 and side==1 else 531
    def fold(t,z):
        a=5.8*np.sin(t+side*.69)+.32*i+1.5*np.cos(2*t+.014*z)
        u=1.99*np.sin(7*t+.025*z)+1.38*np.sin(11*t-1.54-.019*z)+.74*np.sin(13*t+.034*z)
        v=3.4*np.sin(.103*z+a)+1.58*np.sin(.182*z+.84*a)+1.11*np.sin(.229*z+1.14*a)
        w=s(-5,29,z)*s(end-3,end-41,z)
        d=(u+v*(.24+.52*bell((z-318)/82)+.43*bell((z-468)/42)))*w
        h=(3.9*np.sin(3*t+.019*z)+2.7*np.sin(4*t-.013*z))*w
        return d,h
    wrap=outline([[-32,0,1,1],[-29,0,21,22],[-22,0,43,42],[-3,0,63,61],[27,0,70,71],[69,1,79,75],
                  [121,3,76,72],[173,5,75,69],[213,3,70,66],[241,3,71,67],[254,2,78,69],
                  [275,1,72,63],[299,0,66,64],[313,1,64,62],[340,3,65,61],[375,1,64,57],
                  [407,0,59,55],[438,2,53,51],[474,0,48,47],[end-31,0,48,45],[end-25,0,47,44],
                  [end-22,0,42,43],[end-4,0,43,41],[end,0,42,40]],n=80,m=5,wrinkles=fold)
    def mount(ob):
        z=smooth_copy(ob,0)[:,2]
        k=s(202,392,z)
        pin=s(54,-49,z)*.56
        rig.fabric(ob,arm,{arm:(1.-pin)*(1-k),'coat':pin,forearm:k})
    mount(drape(col,None,tag+'袖',wrap,weave(COST[i]),hem=2.2))
    outer=outline([[end-45,0,50,46],[end-37,0,51,47],[end-30,0,51,47],
                   [end-10,0,46,44],[end-2,0,45,44],[end+2,0,43,41]],n=80,m=4,wrinkles=.89)
    trim=weave(CUFF[i])
    mount(drape(col,None,tag+'袖口',outer,trim,hem=3.5))
    for a in [0,18]:
        edge=outer[a]
        mount(pipe(col,None,tag+'袖边',edge,2.12,trim,9,closed=True))
        line=edge*V([1.042,1.048,1])
        mount(stitches(col,None,tag+'袖口线迹',np.vstack((line,line[:1])),CUFFLIN[i],.58,4.84))
    seam=wrap[14:-7,round(20*side)]*V([1.021,1.019,1.])
    mount(pipe(col,None,tag+'袖缝',seam,1.55,trim,7,(1,0,0)))
    for z in [end-30,end-13]:
        mount(button(col,tag+'袖扣',None,(-39,side*26,z),(4.7,4.7,4.7),weave('957548','brass')))
def chausses(i,side,col,rig):
    leg='leg'+str(side);calf='calf'+str(side)
    tag=FACE[i]+(' · 左' if side>0 else ' · 右')
    hosen=weave(['2d3940','5e3629','2f404a','6e7c74'][i])
    def fold(t,z):
        a=.11*z+4.41*np.sin(t)+.2*i
        w=bell((z-446)/70)+.83*bell((z-675)/32)+.58*bell((z-138)/76)
        d=2.51*np.sin(a)+1.35*np.sin(a*1.72+2.34*np.cos(t*5))+.82*np.sin(.19*z-7.74*t+1.42*np.sin(4.62*t))
        return (d*w+1.53*np.sin(6*t+.023*z))*s(-27,34,z),2.15*np.cos(8*t+.027*z)
    hose=outline([[-54,0,2,2],[-46,0,32,33],[-28,0,66,64],[29,0,73,72],[91,1,80,75],
                  [141,0,83,78],[206,1,89,79],[274,0,86,75],[322,0,75,68],[370,0,68,64],[405,-5,65,62],
                  [437,-6,69,65],[462,-2,63,62],[489,8,62,56],[514,12,65,57],[559,14,73,60],[607,15,72,61],
                  [644,10,64,57],[698,6,56,50],[729,4,48,46],[762,3,45,44],[822,0,43,43],[874,0,39,39]],n=64,m=5,wrinkles=fold)
    if i==3:
        hose[:,:,:2]*=(1.-.146*s(212,73,hose[:,:,2:]))
    def mount(ob):
        k=s(369,501,smooth_copy(ob,0)[:,2])
        rig.fabric(ob,leg,{leg:1.-k,calf:k})
    mount(drape(col,None,tag+'腿 · 裤袜',hose,hosen))
    seam=hose[16:-7,0].copy()
    seam[:,0]+=1.03
    mount(pipe(col,None,tag+'腿 · 接缝',seam,1.38,hosen,7,(0,1,0)))
    # Below-knee leather garter and rolled top of the hose.
    for z0 in [511,532]:
        post=hose[(np.abs(hose[:,0,2]-z0)).argmin()]*V([1.05,1.026,1])
        mount(pipe(col,None,tag+'腿 · 绑带',post,4.76,weave('532f1e','leather'),9,closed=True))
    # The shaft of the boot follows the calf, distal to the knee.
    top=outline([[227,10,70,62],[235,10,75,69],[248,10,76,68],[279,9,67,61],[323,8,60,54],[353,5,59,56],
                 [376,4,61,58],[394,3,56,54],[426,0,55,53],[442,0,54,54]],n=69,m=4,wrinkles=2.74)
    leather=weave('5a3725','leather')
    root=rig.tracks[calf]
    drape(col,root,tag+'靴筒',top,leather,hem=2.2)
    pipe(col,root,tag+'靴口',top[2],4.31,weave('362017','leather'),10,closed=True)
    line=top[5]*V([1.01,1.01,1.])
    stitches(col,root,tag+'靴口压线',np.vstack((line,line[:1])),'af8660',.68,4.6)
    boot=rig.tracks['boot'+str(side)]
    p=outline([[-93,53,140,55],[-91,53,143,57],[-85,53,146,58],[-81,53,146,58]],96,3)
    # Fan lids and smooth sides set the contact patch at exactly -93 mm.
    top=p[-1]
    rows=np.concatenate((p[:1]*V([.01,.01,1.]),p,top[None,:,:]*V([.01,.01,1.])))
    drape(col,boot,tag+'靴底',rows,weave('2e1c16','leather'))
    p=outline([[-82,53,146,57],[-77,52,146,58],[-69,52,147,59],[-58,53,145,59],[-43,50,139,61],[-33,40,124,61],
               [-21,27,106,59],[-3,7,82,56],[11,1,75,54],[41,-5,69,54],[73,-5,61,54],[79,-3,55,49]],
              96,5,wrinkles=.9)
    p[:,:,2]+=s(-84,-44,p[:,:,2])*1.66*np.sin(3.72*p[:,:,0]/37)+1.6*np.sin(13*np.arange(96)*TAU/96)
    p[:,:,1]-=side*s(84,203,p[:,:,0])*6.4
    drape(col,boot,tag+'靴面',p,leather,hem=1.63)
    e=p[8]*V([1.002,1.017,1.])
    stitches(col,boot,tag+'鞋沿线',np.vstack((e,e[:1])),'a57b55',.71,4.3)
    for h in [9,28]:
        line=spline([[-22,-55*side,h+6],[11,-57*side,h+2],[53,-49*side,h+1],[78,-16*side,h-11],
                     [76,12*side,h-12],[56,44*side,h],[31,54*side,h+5]],6)
        pipe(col,boot,tag+'靴带',line,2.8,weave('341c14','leather'),8,(0,0,1))

