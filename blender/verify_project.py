# -*- coding: utf-8 -*-
"""科隆大教堂结构校验工具。仅在新的 Blender 后台进程中运行。

blender -b --disable-autoexec Koelner_Dom.blend --python-exit-code 1 -P verify_project.py
可选在末尾加 -- --report report.json 输出报告。不会改写工程。
校验对象为本项目随附的 14 或 17 场景版本。若主动删改部件，预期结果也会变化。
"""
import argparse,ast
from math import pi
import bpy,sys,os,math,json,collections,statistics
import numpy as np
from mathutils import Vector
from pathlib import Path
p=Path(__file__).resolve().parent
summary={}
s={int(sc.name.split()[0]):sc for sc in bpy.data.scenes}
summary['file']=os.path.basename(bpy.data.filepath)
summary['scenes']=list(sc.name for sc in bpy.data.scenes)
assert bpy.app.background, '请使用 Blender 后台会话。'
assert __debug__, '请在开启断言的 Python 中运行。'
assert len(s) in (14,17)
enhanced=len(s)==17
assert set(s)==set(range(len(s)))
source=next(t.as_string()for t in bpy.data.texts if t.name.startswith('04 '))
def get_table(name):
    tree=ast.parse(source)
    for stmt in tree.body:
        if isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and getattr(stmt.targets[0],'id','')==name:
            return ast.literal_eval(stmt.value)
    raise KeyError(name)
opt=argparse.ArgumentParser()
opt.add_argument('--report',type=Path)
args=opt.parse_args(sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else [])
if args.report and (args.report.exists() or args.report.suffix.lower()!='.json'):
    raise ValueError('请指定未使用的 .json 文件名。')
def visible(v,y):
    for e in v.split(' / '):
        i,j=e.split('–')
        if int(i)<=y<(9999 if j=='今' else int(j)):return True
    return False
def switch(sc,t):
 bpy.context.window.scene=sc;sc.frame_set(t);bpy.context.view_layer.update()
def count(o):
 return len(o.data.polygons)
def P(o):
 v=np.empty(3*len(o.data.vertices),np.float32)
 o.data.vertices.foreach_get('co',v)
 m=np.array(o.matrix_world)
 return v.reshape((-1,3))@m[:3,:3].T+m[:3,3]
def dim(lo):
 bb=np.array([bnd[o] for o in lo])
 assert len(bb)>0
 return [bb[:,0].min(0).round(5).tolist(),bb[:,1].max(0).round(5).tolist()]
def nn(sc,pattern):
 return [o for o in sc.objects if pattern in o.name and o.type=='MESH']
switch(s[0],1)
allmesh=[o for o in s[0].objects if o.type=='MESH']
print('scenes',summary['scenes'])
print('active',s[0].camera.name,'workspace',bpy.context.workspace.name,'camera',[(a.spaces.active.region_3d.view_perspective,a.spaces.active.shading.color_type) for a in bpy.context.screen.areas if a.type=='VIEW_3D'])
print('texts',[(t.name,len(t.lines),t.use_module) for t in bpy.data.texts])
print('images',[(i.name,tuple(i.size)) for i in bpy.data.images if i.packed_file])
assert len([im for im in bpy.data.images if im.packed_file])==(8 if enhanced else 5)
assert len(bpy.data.libraries)==0
assert len(bpy.data.texts)==(14 if enhanced else 12)
assert sum(t.use_module for t in bpy.data.texts)==0
assert len(nn(s[0],'橡木唱诗座'))==104
assert len(nn(s[0],'柱像 ·'))==14
assert len(nn(s[0],'铅覆天使'))==8
assert len(nn(s[0],'放射礼拜堂'))==7
assert len(nn(s[0],'塔盔主肋'))==16 and len(nn(s[0],'透雕花轮'))==16
assert len(nn(s[0],'广场行人'))==106
assert len(nn(s[0],'工坊 · 南横厅西侧工作架'))==0
assert len(nn(s[1],'工坊 · 南横厅西侧工作架'))==1
assert len(nn(s[6],'羊皮纸'))==20
assert all(o.get('图层') and o.get('装配序号') and o.get('装配工序') for o in allmesh)
print('current',len(allmesh),sum(map(count,allmesh)))
bnd={}
for o in allmesh:
 if int(o['图层'][:2])<3:continue
 q=P(o);assert np.isfinite(q).all()
 bnd[o]=[q.min(0),q.max(0)]
summary['bounds']={}
for name,g in [('main',range(3,17)),('front',range(12,16)),('transept',[9]),('crossing',[11])]:
 a,b=dim([o for o in bnd if int(o['图层'][:2]) in g])
 summary['bounds'][name]=[a,b]
 print(name,a,b)
for name,key in [('south','南塔 · 十字花'),('north','北塔 · 十字花')]:
 a,b=dim(nn(s[0],key))
 summary['bounds'][name]=[a,b]
 print(name,a,b)
print('sections')
for i in [3,4]:
 sc=s[i]
 switch(sc,1)
 pmin=1e7;pmax=-1e7
 for o in sc.objects:
    if o.type!='MESH' or '摄影地面' in o.name:continue
    ps=P(o)
    pmin=min(pmin,ps[:,1].min());pmax=max(pmax,ps[:,2].max())
 print(i,'ymin',pmin,'zmax',pmax)
 assert pmin>.207-1e-3 if i==3 else pmax<3.4521
summary['years']=[]
for i in (1,7):
 sc=s[i];switch(sc,1)
 obs=[o for o in sc.objects if o.type=='MESH']
 assert len(sc.timeline_markers)==48
 assert len(obs)==1992
 for j,m in enumerate(sorted(sc.timeline_markers,key=lambda x:x.frame)):
    y=int(m.name.split()[0])
    assert m.frame==j*96+1
    sc.frame_set(m.frame)
    if i==7 and m.camera!=sc.camera:print('INVALID CAM',i,m.frame,m.camera.name,sc.camera.name);raise RuntimeError()
    wrong=[o.name for o in obs if visible(o['年代'],y)==o.hide_render or o.hide_viewport!=o.hide_render]
    assert not wrong,(m.name,len(wrong),wrong[:5])
    if i==1:
        current=[o for o in obs if not o.hide_render]
        summary['years'].append([y,m.frame,len(current),sum(map(count,current))])
 print('ages',i,'OK')
sc=s[2];switch(sc,1);prev=0
obs=[o for o in sc.objects if o.type=='MESH']
for j,m in enumerate(sorted(sc.timeline_markers,key=lambda x:x.frame)):
 sc.frame_set(m.frame)
 current=[o for o in obs if not o.hide_render]
 assert m.frame==j*72+1 and len(current)>prev
 assert all(o.hide_render==(o['装配序号']>j+1) for o in obs),m.name
 assert all(o.hide_render==o.hide_viewport for o in obs)
 prev=len(current)
assert len(current)==len(allmesh)
assert sum(map(count,current))==sum(map(count,allmesh))
print('assembly OK',len(current))
switch(s[6],1)
assert sum(o.hide_render for o in s[6].objects)==11
s[6].frame_set(73)
assert sum(o.hide_render for o in s[6].objects)==0
print('manuscript OK')
assert all(len(o.material_slots)>0 for sc in s.values() for o in sc.objects if o.type=='MESH')
import ast
legend=get_table('AGE_LEGEND')
cols=np.array([[((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(c)] for _,_,_,c in legend])
ref={o.name:o for o in allmesh if not o['图层'].startswith('00')}
assert len(ref)==1480
rstate={}
for id in (10,11):
 sc=s[id];switch(sc,sc.frame_current)
 atlas={o['原物件']:o for o in sc.objects if o.type=='MESH'}
 assert len(atlas)==len(ref) and atlas.keys()==ref.keys()
 for k,o in atlas.items():
    assert o.data==ref[k].data and np.allclose(o.matrix_basis,ref[k].matrix_basis,atol=1e-5)
    if id==11:
        assert o.parent and o['分解部件']==o.parent.name[5:]
        rstate[k].update(code=o['分解部件'],travel=list(o.parent['分离量 · 米']),exploded=o.name)
    else:
        a,b=[next(i for i,(up,*_) in enumerate(legend) if o[ii]<=up) for ii in ('首次进入模型','最近一次进入')]
        rstate[k]=dict(start=a,last=b,t1=o['首次进入模型'],t2=o['最近一次进入'],colored=o.name)
 if id==10:
    assert len(sc.timeline_markers)==2 and sum(o.type=='CAMERA'for o in sc.objects)==4
    for key,fr,counts in [('start',1,[522,121,466,271,75,25]),('last',97,[481,114,408,183,267,27])]:
        switch(sc,fr)
        ck=collections.Counter()
        mats={}
        for k,o in atlas.items():
            ind=rstate[k][key]
            ck[ind]+=1
            assert all(sl.link=='OBJECT' and sl.material==o.material_slots[0].material for sl in o.material_slots)
            m=o.material_slots[0].material
            assert mats.setdefault(m,ind)==ind
        for m,ind in mats.items():
            b=next(o for o in m.node_tree.nodes if o.type=='BSDF_PRINCIPLED')
            assert np.allclose(m.diffuse_color[:3],cols[ind],atol=.0001),(fr,m.name,ind,list(m.diffuse_color),cols[ind])
            assert np.allclose(b.inputs[0].default_value[:3],cols[ind],atol=.0001),(fr,m.name,ind,list(b.inputs[0].default_value),cols[ind])
        print('Phase materials',fr,ck)
        assert [ck[i] for i in range(6)]==counts
    summary['phases']={'distinct_dates':sum(o['t1']!=o['t2'] for o in rstate.values()),'color_changed':sum(o['start']!=o['last'] for o in rstate.values())}
    print(summary['phases'])
 else:
    parents=[o for o in sc.objects if o.type=='EMPTY']
    cams=sorted([o for o in sc.objects if o.type=='CAMERA'],key=lambda q:q.name)
    assert len(sc.timeline_markers)==8 and len(cams)==5 and len(parents)==35
    assert all(ob.parent in parents for ob in atlas.values())
    howfar={o.name:np.array(o['分离量 · 米']) for o in parents}
    print('groups',len(howfar),'cameras',len(cams))
    maxpct=np.zeros((4,2))
    for t in [1,20,32,43,54,72,93,117,139,166,183,219,239,301,320,355,397,410,428,444,465,481]:
        switch(sc,t)
        if t in (1,481,239,301):
            for k,o in atlas.items():
                comp=np.array(ref[k].matrix_world)
                if t in (239,301):comp[:3,3]+=howfar[o.parent.name]
                assert np.allclose(o.matrix_world,comp,atol=4e-5),(t,k,o.matrix_world,comp)
        # Bound the entire motion of the model in each of the 4 wide views.
        mats=np.array([o.matrix_world for o in atlas.values()])[:,:3]
        if t==1:corners=np.concatenate([np.array([o.bound_box for o in atlas.values()]),np.ones((len(atlas),8,1))],axis=2)
        points=(corners@mats.transpose(0,2,1)).reshape(-1,3)
        for k,cam in enumerate(cams[:4]):
            basis=np.array(cam.matrix_world)
            xy=(points-basis[:3,3])@basis[:3,:2]
            ext=np.abs(xy).max(0)*2/cam.data.ortho_scale*np.array([1,sc.render.resolution_x/sc.render.resolution_y])
            if np.max(ext)>.989:print('TIGHT',cam.name,t,ext)
            maxpct[k]=np.maximum(ext,maxpct[k])
    print('Exploded screen fractions',maxpct)
    assert maxpct.max()<1.
    summary['explode']=dict(total=len(atlas),maxpct=maxpct.tolist(),groups={o.name[5:]:list(o['分离量 · 米']) for o in parents})
raw=next(o for o in bpy.data.texts if o.name.startswith('04 ')).as_string()
if (p/'Koelner_Dom.py').is_file():assert raw.strip()==(p/'Koelner_Dom.py').read_text(encoding='utf-8').strip()
for n in range(12):
    tx=next(o for o in bpy.data.texts if o.name.startswith('%02d '%n))
    doc=tx.as_string()
    assert len(doc)>250
    if n==9:assert doc.count('https://')==75
    if n==10:print(doc[-268:])
print('Portable guide and .py source OK')
# 全 8808 帧，按分镜表对照机位和出现状态。
def interp(a,b,v):return a+(b-a)*v
def smooth0(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def pose(shot,t):
    f=interp(t,smooth0(t),shot['ease'])
    if shot['key']=='open':f=.129*t+.871*smooth0((t-.208)/.792)
    p=[interp(a,b,f) for a,b in zip(shot['a'],shot['b'])]
    if shot['arc']!=0:
        dx=shot['b'][0]-shot['a'][0];dy=shot['b'][1]-shot['a'][1]
        k=math.sin(pi*f)*shot['arc']/(math.hypot(dx,dy)+1e-11)
        p[0]+=k*dy;p[1]-=k*dx
    rt=smooth0((t-.09)/.68) if shot['building'] else f
    return p,round(interp(*shot['src'],rt))
# I   A city of bishops / the Roman site and Carolingian predecessor
data=[get_table('KINO_H'),get_table('KINO_A')]
def curves(block):
    an=block.animation_data
    if not an or not an.action:return []
    return [fc for layer in an.action.layers for st in layer.strips for bag in st.channelbags for fc in bag.fcurves]
def indexed(b):
    return {(fc.data_path,fc.array_index):fc for fc in curves(b)}
def mask(b,fr,path='hide_render'):
    fc=next((fc for fc in curves(b) if fc.data_path==path),None)
    if not fc:return np.full(len(fr),not getattr(b,path),dtype=bool)
    return np.array([k.co.y<.5 for k in fc.keyframe_points])[np.maximum(0,np.searchsorted([round(k.co.x) for k in fc.keyframe_points],fr,'right')-1)]
summary['films']=[]
for n,shots in enumerate(data,8):
    sc=s[n]
    switch(sc,1)
    markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
    assert len(shots)==len(markers) and len(markers)==(55 if n==8 else 28)
    assert sc.render.fps==24 and sc.frame_start==1 and sc.frame_end==shots[-1]['end']
    N=sc.frame_end;fs=np.arange(1,N+1)
    ids=np.zeros(N,np.int32);indices=np.zeros(N,np.int32)
    maxerr=np.zeros(3)
    sunlight=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN' and o['原场景'] in ('01','02'))
    for q,m in zip(shots,markers):
        cam=m.camera
        assert m.frame==q['start']+1==cam['片段首帧']
        assert q['n']==cam['镜号'] and q['sub']==cam['字幕'] and q['end']==cam['片段尾帧']
        X0=indexed(cam);D0=indexed(cam.data)
        for i in range(q['start'],q['end']):
            v,si=pose(q,(i-q['start'])/(q['end']-q['start']-1))
            ids[i]=int(q['sc']);indices[i]=si
            pos=Vector([X0[('location',k)].evaluate(i+1) for k in range(3)])
            quat=np.array([X0[('rotation_quaternion',k)].evaluate(i+1) for k in range(4)])
            tgt=(Vector(v[3:6])-Vector(v[:3])).to_track_quat('-Z','Y')
            vals=np.array([D0[(key,0)].evaluate(i+1) for key in ('lens','shift_y','shift_x')])
            maxerr=np.maximum(maxerr,[(pos-Vector(v[:3])).length,min(np.linalg.norm(quat+np.array(tgt)),np.linalg.norm(quat-np.array(tgt))),np.max(abs(vals-np.array(v[6:])))])
        for f in [m.frame,(m.frame+q['end'])//2,q['end']]:
            sc.frame_set(f);assert sc.camera==cam,(f,'wrong camera')
            assert sc.cycles.samples==q['ss'] and abs(sc.view_settings.exposure-q['ev'])<.00001,(f,q['ev'],sc.view_settings.exposure,sc.cycles.samples)
            if q['sc'] in ('00','01','02'):
                assert not sunlight.hide_render and not sunlight.hide_viewport
                assert abs(sunlight.data.energy-q['power'])<.00001
                assert np.max(abs(np.asarray(sunlight.data.color)-np.asarray(q['col'])))<.0001
                assert (sunlight.rotation_euler.to_matrix()@Vector((0,0,-1))-Vector(q['sun']).normalized()).length<.0001
            if n==8:
                weights={a.label:a.inputs[0].default_value for a in sc.world.node_tree.nodes if a.type=='MIX_SHADER'}
                assert weights['图纸室']==float(q['sc']=='06') and weights['夜间布光']==float(q['sc']=='05'),(q['sc'],weights)
    assert max(maxerr)<.0001,maxerr
    srcs=(1,5,6) if n==8 else (2,)
    assert np.isin(ids,srcs+(0,)).all()
    obj={(int(o['原场景']),o['原物件']):o for o in sc.objects if '原场景' in o}
    assert len(obj)==len([o for o in sc.objects if '原场景'in o])
    wallCount=0;allvis=np.zeros(N,np.int32);used=0
    for z in srcs:
        link=ids==z
        if z==1:link|=ids==0
        frames=np.where(ids==0,4513,indices)
        for b in s[z].objects:
            if b.type=='CAMERA':continue
            vis=link & mask(b,frames)
            if z==1 and '工坊 · 南横厅西侧工作架' in b.name:vis&=ids!=0
            if not vis.any():
                assert (z,b.name) not in obj,b.name
                continue
            c=obj[(z,b.name)]
            if c.type=='MESH':
                assert b.data==c.data
                assert [u.material for u in b.material_slots]==[u.material for u in c.material_slots]
                allvis+=vis
            assert np.allclose(np.array(b.matrix_basis),np.array(c.matrix_basis),atol=.000002) or b==s[z].camera or b.type=='LIGHT'
            assert np.array_equal(vis,mask(c,fs)),(c.name,fs[vis!=mask(c,fs)][:9])
            assert np.array_equal(vis,mask(c,fs,'hide_viewport')),c.name
            used+=1
    assert used==len(obj) and allvis.min()>0
    assert len([o for o in sc.objects if o.name.startswith('放样 · ')])==(6 if n==9 else 0)
    if n==9:assert allvis[0]==allvis[-1]==1660
    if n==8:assert allvis[0]==allvis[-1]==1660
    info=dict(scene=n,frames=N,shots=len(markers),max_err=maxerr.tolist(),instances=used,first=int(allvis[0]),last=int(allvis[-1]))
    summary['films'].append(info);print('Film cameras and state tracks OK',info,flush=True)
from pathlib import Path
import ast,math
summary['slices']=[]
summary['details']=[]
sl=get_table('SLICE_SETS')
special=get_table('RIDGE_VIEWS')
data={v.name:v for v in s[1].objects if v.type=='MESH'}
for si,info,spd,key in [(12,sl,96,'剖切机位'),(13,special,72,'图版')]:
 sc=s[si]
 markers=sorted(sc.timeline_markers,key=lambda o:o.frame)
 assert len(markers)==len(info)==sum(o.type=='CAMERA'for o in sc.objects)
 assert sc.frame_end==len(markers)*spd
 items=[o for o in sc.objects if o.type=='MESH']
 seen=set()
 for j,(m,a) in enumerate(zip(markers,info)):
    num=m.name.split()[0]
    assert m.frame==1+j*spd and m.camera.name.startswith(num+' ')
    switch(sc,m.frame)
    assert sc.camera==m.camera
    vis=[o for o in items if not o.hide_render]
    assert all(o.hide_viewport==o.hide_render and (num in o[key].split())!=o.hide_render for o in items)
    assert vis;seen.update(vis)
    info0=[num,m.name,m.frame,len(vis),sum(len(o.data.polygons) for o in vis)]
    if si==12:
        tag,title,axis,left,right,*_=a
        assert tag==num
        vals=np.concatenate([P(o)[:,axis] for o in vis])
        mi,ma=vals.min(),vals.max()
        print('SLAB',tag,mi,ma,len(vis))
        assert np.all(np.isfinite(vals)) and mi>=left-.0007 and ma<=right+.0007
        summary['slices'].append(info0+[float(mi),float(ma)])
    else:
        assert num=='R%02d'%(j+1)
        title,year,typ,*_=a
        for o in vis:
            src=data[o['原物件']]
            assert o.data==src.data and visible(src['年代'],year)
            assert np.allclose(o.matrix_basis,src.matrix_basis,atol=.000001)
        if typ=='star':
            assert len(vis)==1
            xyz=P(vis[0]);dist=np.linalg.norm(xyz-np.array([[79.2,0.,108.39]]),axis=1)
            pos=np.unique(np.round(xyz[abs(dist-.73)<.00004],3),axis=0)
            assert len(np.unique(np.round(pos,2),axis=0))>=19
            core=xyz[np.arange(len(xyz))][abs(dist-.73)<.000015]
            mainpts=core[:19]
            assert len(mainpts)==19 and np.isclose(mainpts[:,2].max(),109.12,atol=.0001)
            summary['star']=[len(mainpts),float(mainpts[:,2].max())]
        print('RIDGE',num,len(vis),typ)
        summary['details'].append(info0)
    sc.frame_set(m.frame+spd-1)
    assert sc.camera==m.camera and all((num in o[key].split())!=o.hide_render for o in items)
 assert len(seen)==len(items)
for frame0,label in [(1,'无'),(1057,'橡木'),(1921,'冷杉'),(2305,'冷杉'),(2785,'冷杉'),(2816,'冷杉'),(2817,'铁'),(4513,'铁')]:
 switch(s[1],frame0)
 a=[o for o in s[1].objects if o.type=='MESH' and o.get('图层')=='10/高区屋架' and ('高唱诗班' in o.name or '后殿折扇' in o.name) and not o.hide_render]
 print('东端',frame0,','.join(o.name for o in a))
 assert len(a)==(0 if frame0==1 else 2) and all(label in o.name for o in a)
for t,v in [(2305,1),(3745,1),(3789,0),(3797,1),(3841,1)]:
 switch(s[1],t);assert data['伯利恒之星'].hide_render!=bool(v)
print('SLABS, DETAILS AND RISER DATES OK')

obs_true=[o for o in allmesh if o.get('图层','').startswith('11')]
a,b=dim(obs_true)
assert a[0]>71.0 and b[0]<87.4 and a[1]>-8.1 and b[1]<8.1 and a[2]>44.9 and 109.119<b[2]<109.121,(a,b)
print('Crossing and gallery footprint OK',a,b)
if enhanced:
    # 检验高精雕塑的共享实例、组、材质、关键帧、镜头与嵌入资料
    from bpy_extras.object_utils import world_to_camera_view
    master=bool(0 in s)
    assert set(s)==(set(range(17)) if master else {14,15})
    assert len(bpy.data.images)>=3
    assert all(not t.use_module and not t.filepath for t in bpy.data.texts)
    assert not list(bpy.utils.blend_paths(absolute=False,packed=False)),list(bpy.utils.blend_paths(absolute=False,packed=False))[:5]
    assert [len(s[i].timeline_markers) for i in (14,15)]==[56,14]
    if master:
        assert len(s[16].timeline_markers)==42
        assert {o for o in s[16].objects if o.type!='CAMERA'}=={o for o in s[0].objects if o.type!='CAMERA'}
        assert sum(o.type=='MESH' for o in s[16].objects)==1660
        assert s[1].objects['南侧 · 圣母像示意'].data.name.startswith('pillar_icon ')
    obs14=sorted([o for o in s[14].objects if o.type=='MESH' and '主像'in o],key=lambda o:o['柱位编号'])
    assert len(obs14)==14
    tot=files=0
    for k,o in enumerate(obs14):
        me=o.data
        nf=len(me.polygons);nv=len(me.vertices)
        assert o['柱位编号']==k and (nf>265000 if k not in (6,7) else nf>158000)
        assert len(o.vertex_groups)==(9 if k in (6,7) else 10)
        assert o.vertex_groups[0].name.endswith('承托石与叶簇') and len(me.materials)>19
        assert me.uv_layers.active.name=='织纹坐标' and '色晕'in me.attributes
        assert max(v.value for v in me.attributes['色晕'].data[:20244])>.2
        uvs=np.empty(len(me.loops)*2,dtype=np.float32)
        me.uv_layers.active.uv.foreach_get('vector',uvs)
        assert np.all(np.isfinite(uvs)) and np.max(uvs)>.5
        n=np.zeros(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',n)
        assert min(n)>=0 and max(n)<len(me.materials)
        for t in range(0,nv,1223):
            v=me.vertices[t]
            assert len(v.groups)==1 and v.groups[0].weight==1.0 and 0<=v.groups[0].group<len(o.vertex_groups)
        tot+=nf
        if master:
            for i in [0,1,2,5,7,8,9,10,11,16]+([3] if k>=7 else []):
                group=[b for b in s[i].objects if b.type=='MESH'and b.name.endswith('柱像 · %02d'%k)]
                assert len(group)==(2 if i==8 else 1)
                for b in group:
                    assert b.data==me and b['主像']==o['主像'] and len(b.vertex_groups)==len(o.vertex_groups)
                    if i==10:assert all(m.link=='OBJECT'and m.material==b.material_slots[0].material for m in b.material_slots)
                    else:assert all(m.link=='DATA' for m in b.material_slots)
                    files+=1
    print('FIGURES',len(obs14),'faces',tot,'scene links',files,flush=True)
    st=s[15];parts=sorted([o for o in st.objects if '工序'in o],key=lambda o:o['工序'])
    assert len(parts)==10 and sum(len(o.data.polygons)for o in parts)==len(obs14[5].data.polygons)
    for i in range(11):
        switch(st,1+32*i)
        assert [o['工序']for o in parts if o.location.length<.001]==list(range(i))
    def camfrac(sc,m,ob,oo=None):
        # 中心轴投影，标记切换及实测坐标有限性，完整性其后按取景类型人工验证
        z=Vector((0,.01,7.84))
        b=world_to_camera_view(sc,m.camera,ob.matrix_world@z)
        assert all(math.isfinite(j)for j in b)
        if oo==0:assert .34<b[0]<.66 and .34<b[1]<.66,(sc.name,m.name,b)
    for i in [14,15]+([16] if master else []):
        sc=s[i];markers=sorted(sc.timeline_markers,key=lambda m:m.frame)
        for j,m in enumerate(markers):
            switch(sc,m.frame)
            assert sc.camera==m.camera and sc.camera.type=='CAMERA',(i,m.name)
            if i==15:continue
            assert m.frame==1+24*j
            n=4 if i==14 else 3
            k=j//n
            ob=obs14[k] if i==14 else sc.objects['现  柱像 · %02d'%k]
            camfrac(sc,m,ob,j%n)
            assert m.camera.name[1:3]==str(k).zfill(2)
        print('CAMERAS',i,len(markers),'OK',flush=True)
    print('CHECK SCULPTURE PASS',flush=True)
    
    if (p/"Chorfiguren.py").is_file():
        assert bpy.data.texts['13  Chorfiguren.py'].as_string().strip()==(p/'Chorfiguren.py').read_text(encoding='utf-8').strip()
invalid=[];isolated=[];weird=[]
for me in list(bpy.data.meshes):
    v=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',v)
    if not np.isfinite(v).all() or np.abs(v).max()>2000:weird.append(me.name)
    sel=np.zeros(len(me.vertices),bool)
    idx=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',idx)
    sel[idx]=True
    if np.any(~sel):isolated.append([me.name,len(sel)-int(sel.sum())])
    if me.validate(verbose=False,clean_customdata=False):invalid.append(me.name)
print('mesh data',len(bpy.data.meshes),'invalid',len(invalid),invalid[:22],'loose',len(isolated),isolated[:11],'bad verts',weird[:10])
summary['invalid']=invalid;summary['loose']=isolated;summary['weird']=weird
summary['count']=len(allmesh);summary['faces']=sum(map(count,allmesh))
assert summary['count']==1660 and summary['faces']==(14138287 if enhanced else 10313585)
if args.report:
    with args.report.open('x',encoding='utf8')as f:json.dump(summary,f,ensure_ascii=False,indent=1)
assert not invalid and not isolated and not weird
print('CHECKS DONE')
