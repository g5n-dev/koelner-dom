"""Portable GLB views of the Blender release, in metres. Pass --tiles to add textures.

blender -b --disable-autoexec downloads/Koelner_Dom_Master.blend --python-exit-code 1 \
  -P exchange/export.py -- --tiles build/paint --out build/2026.glb
Use --year for a timeline marker, --step for a modelling stage, or open
Koelner_Dom_Kran.blend and specify --crane (optionally --cutaway).
"""
from pathlib import Path
import sys,argparse,csv,json,time
import bpy, numpy as np
from mathutils import Matrix

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR))
from binary import Document
from geometry import Geometry

Y=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
Z=Y.transposed()
def extract(ob,architectural=False):
    # Scene 01 contains unparented static meshes. Objects hidden at the
    # selected date can still have an unevaluated identity matrix_world.
    # Read their true base transforms, including those from earlier dates.
    if architectural:
        if ob.parent or ob.constraints:raise ValueError('Expected a static root: '+ob.name)
        transform=ob.matrix_basis
    else:
        transform=ob.matrix_world
    mat=Y@transform@Z
    v,q,s=mat.decompose()
    q.normalize()
    check=Matrix.LocRotScale(v,q,s)
    err=max(abs(mat[i][j]-check[i][j]) for i in range(3)for j in range(4))
    if err>5e-5:raise ValueError(f'{ob.name}: matrix shear {err}')
    return [*v,q.x,q.y,q.z,q.w,*s],err
def columns(data):
    return dict(translation=data[...,:3],rotation=data[...,3:7],scale=data[...,7:10])
def pose(a):
    return {k:v.tolist() for k,v in columns(a).items()}
def rows(file):
    with (DIR.parent/'index'/file).open('r',encoding='utf-8-sig',newline='')as f:
        return list(csv.reader(f))[1:]
def activate(scene,frame):
    bpy.context.window.scene=scene
    scene.frame_set(frame)
    bpy.context.view_layer.update()
def update(tracks):
    for q in tracks[:,3:7]:q/=np.linalg.norm(q)
    # Keep adjacent quaternion samples on the same hemisphere.
    q=tracks[:,3:7]
    flip=np.where(np.sum(q[1:]*q[:-1],axis=1)<0,-1,1)
    q[1:]*=np.cumprod(flip)[:,None]

def read_crane(scenes,a):
    assert len(scenes)==2
    sc,cut=scenes
    activate(sc,1)
    registry={r[0]:r for r in rows('吊机构件.csv')}
    objects=sorted((o for o in sc.objects if o.type=='MESH'),key=lambda o:o['构件记录'])
    assert len(registry)==len(objects)==104
    if a.cutaway:
        objects=[o for o in objects if o.name in cut.view_layers[0].objects]
    extra={}
    for o in objects:
        k=o['构件记录']
        r=registry[k]
        assert int(r[1])==o['展区'] and (r[5]=='1')==(o.name in cut.view_layers[0].objects)
        extra[o]=dict(id=k,label=r[3],note=r[-1],cutaway=r[5]=='1',group=r[1]+' / '+r[2])
    name='Domkran · '+('剖开' if a.cutaway else '完整')
    meta=dict(source=sc.name,fps=24,samples=sc.frame_end,units='m',crossSection=bool(a.cutaway),
        description='Interpretation of the medieval south tower crane. Time is compressed for display.')
    return name,meta,sc,objects,extra

def read_dom(scenes,a):
    assert len(scenes) in (14,17)
    master=len(scenes)==17
    registry='构件索引'+('_精雕版'if master else '')+'.csv'
    index=rows(registry)
    assert len(index)==1992
    if a.clips:
        sc=scenes[1];t=sc.frame_end;cond='313 – 2026';column=0
    elif a.year:
        sc=scenes[1]
        table={int(m.name.split()[0]):m.frame for m in sc.timeline_markers}
        if a.year not in table:
            raise ValueError('Choose one of the recorded markers: '+', '.join(map(str,sorted(table))))
        t=table[a.year]
        cond='model year '+str(a.year)
        column=0
    elif a.step:
        sc=scenes[2]
        t=sorted(sc.timeline_markers,key=lambda m:m.frame)[a.step-1].frame
        cond='assembly step '+str(a.step)
        column=5
    else:
        sc=scenes[0];t=1;cond='present';column=4
    activate(sc,t)
    extra={}
    lookup={r[column]:(j,r)for j,r in enumerate(index,1) if r[column]}
    for o in sc.objects:
        if o.type!='MESH' or (o.hide_render and not a.clips) or '摄影地面'in o.name: continue
        if a.isolate and o.get('装配序号')!=a.step:continue
        j,r=lookup[o.name]
        loc=np.asarray(o.matrix_basis.translation)
        if abs(loc-np.asarray(r[14:17],dtype='f8')).max()>.00015:
            raise ValueError('Placement mismatch: '+o.name)
        label=r[0]
        assert r[10]==o.data.name,(r[10],o.data.name)
        extra[o]=dict(id=j,group=r[1],label=label,periods=r[2],historyFrames=r[3])
        if r[6]:
            extra[o].update(assemblyStep=int(r[6]),stepLabel=r[7],seatedFrame=int(r[8]),endMarker=int(r[9]))
        if r[24]:
            extra[o].update(phaseLabel=r[25])
    if not a.step and not a.year and not a.clips and len(extra)!=1659:raise ValueError(len(extra))
    if not extra:raise ValueError('No geometric items for this stage after excluding the photo floor')
    name='Kölner Dom · '+cond
    meta=dict(source=sc.name,frame=t,view=cond,units='m',index=registry,
        description='Independent visual reconstruction. Labels give model dates. Site and construction details include interpretations.')
    return name,meta,sc,sorted(extra,key=lambda o:extra[o]['id']),extra

def export(a):
    started=time.monotonic()
    assert bpy.app.background and __debug__
    scenes=sorted(bpy.data.scenes,key=lambda s:s.name)
    name,meta,sc,objects,extras=(read_crane if a.crane else read_dom)(scenes,a)
    gl=Document(name,meta)
    geom=Geometry(gl,a.tiles)
    root=gl.node(name)
    groups={}
    nodes={}
    worst=0.
    tracks={}
    for k,o in enumerate(objects,1):
        extra=extras[o]
        g=extra['group']
        if g not in groups: groups[g]=gl.node(g,parent=root)
        transform,err=extract(o,not a.crane)
        worst=max(err,worst)
        pos=np.asarray(transform,dtype='<f4')
        mesh=geom.getmesh(o.data)
        node=gl.node(o.name,mesh=mesh,parent=groups[g],extras=extra,**pose(pos))
        nodes[o]=node
        if a.crane and o.animation_data:
            tracks[o]=np.empty((sc.frame_end,10),dtype='<f4')
        if not k%100 or k==len(objects):
            print('EXPORTED',k,'of',len(objects),len(geom.meshes),'meshes',round(time.monotonic()-started,2),'s',flush=True)
    if a.clips:
        import timelines
        timelines.add(gl,scenes,nodes,extras)
    if a.crane:
        assert sc.frame_end==1009 and sc.render.fps==24
        for frame in range(1,sc.frame_end+1):
            sc.frame_set(frame)
            for o,trs in tracks.items():
                vals,err=extract(o)
                worst=max(worst,err)
                trs[frame-1]=vals
        for o,trs in tracks.items():update(trs)
        gl.motion({nodes[o]:columns(v)for o,v in tracks.items()},24,'Steinversatz · 石料落座')
        gl.stats['animatedObjects']=len(tracks)
    gl.stats.update(geom.counters)
    gl.stats.update(maxMatrixError=worst,groups=len(groups),view=name)
    result=gl.save(a.out)
    if a.report:
        a.report.parent.mkdir(exist_ok=True,parents=True)
        a.report.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    print('EXCHANGE',json.dumps(result,ensure_ascii=False),flush=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--tiles',type=Path)
    ap.add_argument('--report',type=Path)
    ap.add_argument('--force',action='store_true')
    sx=ap.add_mutually_exclusive_group()
    sx.add_argument('--year',type=int)
    sx.add_argument('--clips',action='store_true',help='All 48 dates and all 26 modelling steps as two independent glTF clips')
    sx.add_argument('--step',type=int,choices=range(1,27))
    sx.add_argument('--crane',action='store_true')
    ap.add_argument('--isolate',action='store_true',help='Only additions at this --step')
    ap.add_argument('--cutaway',action='store_true',help='Open the --crane housing')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.isolate and not args.step:ap.error('--isolate requires --step')
    if args.cutaway and not args.crane:ap.error('--cutaway requires --crane')
    if args.out.suffix.lower()!='.glb':ap.error('Expected .glb')
    if args.report and args.report.suffix!='.json':ap.error('Expected .json')
    for p in (args.out,args.report):
        if p and p.exists()and not args.force:raise FileExistsError(p)
    args.out.parent.mkdir(exist_ok=True,parents=True)
    export(args)
if __name__=='__main__':main()
