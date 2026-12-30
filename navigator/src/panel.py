# SPDX-License-Identifier: GPL-3.0-or-later
"""Sidebar controls. No file, network, playback or startup handlers."""
import bpy
from bpy.props import BoolProperty,EnumProperty,StringProperty,IntProperty,PointerProperty
from functools import lru_cache
import re
import unicodedata
from . import routes as R
from .studies import ROUTES

ORDER=('zh','en','de')
HISTORY={}
def local(c,zh,en,de):
    return (zh,en,de)[ORDER.index(c.window_manager.kd_visit.language)]

def suite(c):
    if not c.scene:return None
    name=c.scene.name
    if name in R.DOM:return R.DOM
    if name in R.CRANE:return R.CRANE
    return None

def active_id(c):
    ob=c.view_layer.objects.active
    if ob is None or ob.type!='MESH' or not ob.visible_get(view_layer=c.view_layer):return ''
    if suite(c) is R.CRANE:
        name=ob.get('构件记录','')
        return name if name in R.MACHINE else''
    field=R.PART_FIELDS.get(int(c.scene.name[:2]))
    return R.REVERSE[field].get(ob.name,'')if field else''

def address(c):
    return R.Target(int(c.scene.name[:2]),c.scene.frame_current,active_id(c))

def stack(c):
    root=bpy.data.scenes.get(suite(c)[0])
    key=(c.window.as_pointer(),bpy.data.filepath,root.session_uid if root else 0)
    if key not in HISTORY:
        if len(HISTORY)>=8:HISTORY.clear()
        HISTORY[key]=([],[])
    return HISTORY[key]

def reset_page(self,c):
    self.page=0

class KD_PG_visit(bpy.types.PropertyGroup):
    language:EnumProperty(items=(('zh','中文','简体中文'),('en','EN','English'),('de','DE','Deutsch')),
                          name='Language',default='zh',options={'SKIP_SAVE'})
    query:StringProperty(name='编号 · ID',description='1525 · S14 · H20 · G1787 · F05 · K040',
                         maxlen=64,options={'SKIP_SAVE'},update=reset_page)
    study:EnumProperty(name='Topic',items=tuple((str(i),str(i+1),label[0])for i,(label,_)in enumerate(ROUTES)),
                       default='0',options={'SKIP_SAVE'})
    page:IntProperty(name='Page',min=0,default=0,options={'SKIP_SAVE'})
    camera:BoolProperty(name='Camera',default=True,options={'SKIP_SAVE'})
    focus:BoolProperty(name='Frame selected object',default=True,options={'SKIP_SAVE'})
    notes:BoolProperty(name='Notes',default=True,options={'SKIP_SAVE'})

def fit_camera(c,region,rv):
    """Frame the full gate in the space left between both overlapping sidebars."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from math import sqrt
    if region.width<60 or region.height<60:return
    left,bottom=region.x,region.y
    right,top=left+region.width,bottom+region.height
    for r in c.area.regions:
        if r.width<=2 or r.height<=2:continue
        if r.type in {'UI','TOOLS'}:
            if r.x==region.x:left=max(left,r.x+r.width)
            if r.x+r.width==region.x+region.width:right=min(right,r.x)
        elif r.type in {'HEADER','TOOL_HEADER','ASSET_SHELF','ASSET_SHELF_HEADER'}:
            if r.y==region.y:bottom=max(bottom,r.y+r.height)
            if r.y+r.height==region.y+region.height:top=min(top,r.y)
    if min(right-left,top-bottom)<100:return
    cam=c.scene.camera
    if cam.type!='CAMERA' or cam.data.type not in ('PERSP','ORTHO'):return
    world=cam.matrix_world.normalized()
    corners=[world@co for co in cam.data.view_frame(scene=c.scene)]
    def measure(x,y):
        rv.view_camera_offset=(x,y)
        rv.update()
        points=[location_3d_to_region_2d(region,rv,p) for p in corners]
        if None in points:return None
        xs,ys=zip(*points)
        return ((min(xs)+max(xs))*.5,(min(ys)+max(ys))*.5,max(xs)-min(xs),max(ys)-min(ys))
    rv.view_camera_zoom=0
    base=measure(0,0)
    if not base or min(base[2:])<1:return
    scale=.947*min((right-left)/base[2],(top-bottom)/base[3])
    rv.view_camera_zoom=50*sqrt(2)*(sqrt(scale)-1)
    here=measure(0,0)
    offset=measure(.05,.05)
    if not here or not offset:return
    dx=offset[0]-here[0];dy=offset[1]-here[1]
    if min(abs(dx),abs(dy))<.001:return
    x=.5*(left+right)-region.x
    y=.5*(bottom+top)-region.y
    measure(.05*(x-here[0])/dx,.05*(y-here[1])/dy)

def camera_view(c,frame_part=False):
    if not c.area or c.area.type!='VIEW_3D':return
    space=c.area.spaces.active
    rv=space.region_3d
    if rv is None or space.local_view is not None:return
    if frame_part:
        reg=next((r for r in c.area.regions if r.type=='WINDOW'),None)
        if reg is None:return
        with c.temp_override(region=reg):
            if bpy.ops.view3d.view_selected.poll():
                if rv.view_perspective=='CAMERA':rv.view_perspective='PERSP'
                bpy.ops.view3d.view_selected(use_all_regions=False)
    elif c.scene.camera:
        rv.view_perspective='CAMERA'
        region=next((r for r in c.area.regions if r.type=='WINDOW'),None)
        if region:
            with c.temp_override(region=region):
                fit_camera(c,region,rv)

def navigate(c,point):
    scenes=suite(c)
    if scenes is None or point.scene<0 or point.scene>=len(scenes):raise R.RouteError('missing')
    scene=bpy.data.scenes.get(scenes[point.scene])
    if not scene:raise R.RouteError('edition'if point.scene>=14 else'missing')
    if not scene.frame_start<=point.frame<=scene.frame_end:raise R.RouteError('frame')
    target=None
    if point.part:
        if scenes is R.CRANE:
            target=next((o for o in scene.objects if o.get('构件记录')==point.part),None)
        else:
            field=R.PART_FIELDS.get(point.scene)
            if field and point.part in R.PARTS:target=scene.objects.get(R.PARTS[point.part][field])
        if not target:raise R.RouteError('missing')
    if c.screen and c.screen.is_animation_playing and bpy.ops.screen.animation_cancel.poll():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    if scene!=c.window.scene:c.window.scene=scene
    scene.frame_set(point.frame)
    prefs=c.window_manager.kd_visit
    if target:
        layer=c.window.view_layer
        if target.name not in layer.objects or target.hide_select or not target.visible_get(view_layer=layer):
            raise R.RouteError('excluded')
        for ob in tuple(c.selected_objects):
            if ob!=target:ob.select_set(False,view_layer=layer)
        target.select_set(True,view_layer=layer)
        layer.objects.active=target
        if prefs.focus:camera_view(c,True)
    elif prefs.camera:camera_view(c)
    if c.area:c.area.tag_redraw()

ERRORS={
 'missing':('此场景或构件不可用','Scene or part unavailable','Szene oder Teil fehlt'),
 'edition':('请打开精雕版 Master','Open the Master edition','Bitte Master öffnen'),
 'unknown':('请检查编号和工程','Check the code and project','Kennung und Datei prüfen'),
 'frame':('帧号超出范围','Frame out of range','Bild außerhalb des Bereichs'),
 'excluded':('构件已隐藏或不可选','Object is hidden or locked','Objekt verborgen oder gesperrt'),
 'history':('无可返回的位置','No previous destination','Kein früheres Ziel'),
 'local':('请先退出局部视图','Exit Local View first','Lokale Ansicht verlassen')
}

class KD_OT_go(bpy.types.Operator):
    bl_idname='kd_visit.go'
    bl_label='定位 · Go · Öffnen'
    bl_description='跳转到对应场景和帧 / Go to scene and frame / Zu Szene und Bild'
    key:StringProperty(options={'SKIP_SAVE'})
    variant:StringProperty(options={'SKIP_SAVE'})
    scene:IntProperty(default=-1,options={'SKIP_SAVE'})
    frame:IntProperty(default=1,options={'SKIP_SAVE'})
    @classmethod
    def poll(cls,c):
        return c.window is not None and c.mode=='OBJECT' and suite(c)is not None
    def execute(self,c):
        u=c.window_manager.kd_visit
        before=address(c)
        prev,nxt=stack(c)
        try:
            if c.area and c.area.type=='VIEW_3D'and c.area.spaces.active.local_view is not None:
                raise R.RouteError('local')
            stack_step=self.variant in ('back','next')
            if stack_step:
                left,right=(prev,nxt)if self.variant=='back'else(nxt,prev)
                if not left:raise R.RouteError('history')
                target=left[-1]
            elif self.scene>=0:target=R.Target(self.scene,self.frame)
            else:
                key=self.key or u.query
                target=R.jump(key,before.scene,before.frame,suite(c)is R.CRANE,self.variant)
            navigate(c,target)
            if stack_step:
                right.append(before)
                left.pop()
            elif target!=before:
                prev.append(before)
                del prev[:-32]
                nxt.clear()
            if u.query and not stack_step:
                u.query=''
                u.page=0
            return {'FINISHED'}
        except R.RouteError as exc:
            if address(c)[:2]!=before[:2]:
                prev.append(before)
                del prev[:-32]
                nxt.clear()
            self.report({'WARNING'},local(c,*ERRORS[exc.args[0]]))
            return {'CANCELLED'}

GROUPS={
 'years':('年代','Years','Jahre'),
 'steps':('工序','Steps','Schritte'),
 'history':('营建史','History','Baufilm'),
 'build':('装配片','Assembly','Montage'),
 'detail':('构造','Details','Details'),
 'choir':('柱像','Figures','Figuren'),
 'lifts':('镜头','Shots','Szenen'),
 'allparts':('构件','Parts','Bauteile')
}
def caption(key,lang):
    for db in [R.YEARS,R.STEPS,R.FILMS,R.LIFTS,R.MACHINE]:
        if key in db:return db[key]['title'][lang]
    if R.model_year(key):return ('标记之间','Between markers','Zwischenmarke')[lang]+'   ·   '+str(R.year_frame(key))
    if key in R.PARTS:return R.PARTS[key]['name']
    if key[:1]in ('F','I'):
        return R.FIGURES[key[1:3]]['title'][lang]
    if key in R.DETAILS:
        return ('构造细部','Detail','Detail')[lang]
    return ''

@lru_cache(maxsize=None)
def items(group,lang,crane):
    pools={'years':R.YEARS,'steps':R.STEPS,'lifts':R.LIFTS,
           'allparts':R.MACHINE if crane else R.PARTS,
           'history':[k for k in R.FILMS if k.startswith('H')],
           'build':[k for k in R.FILMS if k.startswith('A')],
           'choir':['F'+k+'B'for k in R.FIGURES],
           'detail':[k for k in R.DETAILS if k[0]in'TRW']}
    return [(key,key+'   '+caption(key,lang),'')for key in pools.get(group,())]

def choices(self,c):
    if c is None:return []
    if self.group=='detail':
        return detail_items(c)
    return items(self.group,ORDER.index(c.window_manager.kd_visit.language),suite(c)is R.CRANE)

def detail_items(c):
    # Blender keeps references to enum strings. The dictionary owns the list.
    results=[]
    for sc in (12,13,15):
        scene=bpy.data.scenes.get(R.DOM[sc])
        if scene is not None:
            names={m.frame:m.name for m in scene.timeline_markers}
            for f,key in R.MARKS[sc]:
                name=names.get(f,key)
                if not name.startswith(key):name=key+'   '+name
                results.append((key,name,''))
    return stable_choices(tuple(results))

@lru_cache(maxsize=None)
def stable_choices(values):
    return list(values)

class KD_OT_list(bpy.types.Operator):
    bl_idname='kd_visit.browse'
    bl_label='目录 · Index · Verzeichnis'
    bl_description='按编号或名称筛选 / Filter by name or code / Nach Name oder Kürzel suchen'
    bl_property='entry'
    group:StringProperty(options={'SKIP_SAVE'})
    entry:EnumProperty(name='Index',items=choices,options={'SKIP_SAVE'})

    @classmethod
    def poll(cls,c):
        return KD_OT_go.poll(c)
    def invoke(self,c,event):
        c.window_manager.invoke_search_popup(self)
        return {'RUNNING_MODAL'}
    def execute(self,c):
        if not self.entry:return {'CANCELLED'}
        return bpy.ops.kd_visit.go(key=self.entry)

class KD_OT_query(bpy.types.Operator):
    bl_idname='kd_visit.query'
    bl_label='查找 · Search · Suche'
    clear:BoolProperty(default=False,options={'SKIP_SAVE'})
    offset:IntProperty(default=0,options={'SKIP_SAVE'})
    def execute(self,c):
        q=c.window_manager.kd_visit
        if self.clear:
            q.query=''
            q.page=0
        else:q.page=max(0,q.page+self.offset)
        return {'FINISHED'}

def go(box,text,key='',variant='',scene=-1,frame=1,icon='NONE'):
    cmd=box.operator('kd_visit.go',text=text,icon=icon,translate=False)
    cmd.key=key;cmd.variant=variant;cmd.scene=scene;cmd.frame=frame
    return cmd

def label(layout,text,icon='NONE'):
    layout.label(text=str(text),icon=icon,translate=False)

@lru_cache(maxsize=512)
def lines(text,units):
    out=[]
    for paragraph in text.splitlines():
        buf='';width=0
        for word in re.findall(r'[a-zA-Z0-9._\-]+ *|.',paragraph):
            k=sum(2 if unicodedata.east_asian_width(x)in('F','W')else 1 for x in word)
            if buf and width+k>units:
                out.append(buf.rstrip());buf='';width=0
            buf+=word;width+=k
        if buf:out.append(buf.rstrip())
    return out

def note(c,box,text):
    col=box.column(align=True)
    col.scale_y=.85
    width=c.region.width if c.region else 300
    unit=max(18,int((width/max(.6,c.preferences.system.ui_scale)-52)/7.9))
    for word in lines(str(text),unit):label(col,word)

@lru_cache(maxsize=16)
def hits(raw,crane):
    return R.find(raw,crane)

def controls(c,layout):
    tr=lambda *a:local(c,*a)
    q=c.window_manager.kd_visit
    lang=ORDER.index(q.language)
    crane=suite(c)is R.CRANE
    row=layout.row(align=True)
    for side,icon,stack0 in zip(('back','next'),('BACK','FORWARD'),stack(c)):
        sub=row.row(align=True);sub.enabled=bool(stack0)
        go(sub,'',variant=side,icon=icon)
    row.prop(q,'language',expand=True)
    if c.area and c.area.type=='VIEW_3D' and c.area.spaces.active.local_view is not None:
        op=layout.row()
        op.operator_context='INVOKE_REGION_WIN'
        op.operator('view3d.localview',text=tr('退出局部视图','Exit local view','Lokale Ansicht verlassen'))
        return
    if c.mode!='OBJECT':
        label(layout,tr('请切到物体模式','Use Object Mode','Objektmodus wählen'),'INFO')
        return
    row=layout.row(align=True)
    row.prop(q,'query',text='',icon='VIEWZOOM')
    if q.query:
        row.operator('kd_visit.query',text='',icon='X').clear=True
    elif not crane:
        row.operator('kd_visit.browse',text=tr(*GROUPS['allparts'])).group='allparts'
    if q.query.strip():
        results=hits(q.query.strip(),crane)
        if not results:
            label(layout,tr('未找到编号或名称','No matching entry','Kein Treffer'))
        else:
            size=6
            idx=min(q.page,(len(results)-1)//size)
            box=layout.column(align=True)
            for k in results[idx*size:(idx+1)*size]:
                go(box,k+'   '+caption(k,lang),k)
            if len(results)>size:
                row=layout.row(align=True)
                prev=row.row();prev.enabled=idx>0
                prev.operator('kd_visit.query',text='',icon='TRIA_LEFT').offset=-1
                label(row,f'{idx*size+1}–{min((idx+1)*size,len(results))}   /   {len(results)}')
                more=row.row();more.enabled=(idx+1)*size<len(results)
                more.operator('kd_visit.query',text='',icon='TRIA_RIGHT').offset=1
        return
    hint=('K040   ·   L01   ·   L12' if crane else '1525  ·  S14  ·  A15  ·  G1787')
    label(layout,hint)
    line=layout.grid_flow(columns=2,even_columns=True,align=True,row_major=True)
    groups=('lifts','allparts')if crane else('years','steps','history','build','detail')
    if not crane and R.DOM[14]in bpy.data.scenes:groups+=('choir',)
    for key in groups:
        line.operator('kd_visit.browse',text=tr(*GROUPS[key]),translate=False).group=key
    row=layout.row(align=True)
    row.prop(q,'camera',text=tr('随相机','Camera','Kamera'),toggle=True)
    row.prop(q,'focus',text=tr('聚焦构件','Focus part','Fokus'),toggle=True)
    row.prop(q,'notes',text=tr('释文','Notes','Text'),toggle=True)

def active_part(c,layout,key,lang):
    box=layout.box()
    tr=lambda *a:local(c,*a)
    label(box,key+'   '+caption(key,lang),'OBJECT_DATA')
    if c.area and c.area.type=='VIEW_3D' and c.area.spaces.active.local_view is None:
        op=box.row()
        op.operator_context='INVOKE_REGION_WIN'
        op.operator('view3d.localview',text=tr('单独看所选构件','Isolate selection','Auswahl isolieren'))
    if key in R.PARTS:
        p=R.PARTS[key]
        label(box,p['times']+'   ·   '+p['layer'])
        line=box.grid_flow(columns=2,even_columns=True,align=True)
        go(line,tr('首节点','First','Zuerst')+' '+str(p['dates'][0]),key,'first')
        if p['dates'][0]!=p['dates'][1]:go(line,tr('末节点','Last','Zuletzt')+' '+str(p['dates'][1]),key,'last')
        if p['now']:go(line,tr('今日','Today','Heute'),key,'now')
        if p['assembly']:go(line,tr('装入','Fit','Einbau')+' '+str(p['at']),key,'at')
        if p['color']:go(line,tr('分期','Periods','Phasen'),key,'color')
        if p['apart']:go(line,tr('拆开','Explode','Zerlegen'),key,'apart')
    elif key in R.MACHINE:
        p=R.MACHINE[key]
        if lang==0 and c.window_manager.kd_visit.notes:note(c,box,p['note'])
        row=box.row(align=True)
        go(row,tr('全貌','Complete','Gesamt'),key,'whole')
        if p['cut']:go(row,tr('剖开','Open','Offen'),key,'cut')

def detail(c,box,lang,sc,k,frame):
    tr=lambda *a:local(c,*a)
    row=box.row(align=True)
    manual=None;text=''
    if k in R.YEARS:
        d=R.YEARS[k]
        manual=d['page']
        year=R.year_frame(k)
        if frame!=year and k!='2026':
            following=next(key for f,key in R.MARKS[1]if f>frame)
            label(row,k+' – '+following+'   ·   '+tr('过渡帧','Transition','Übergang'))
            note(c,box,tr('以下说明对应前一标记。','Text for the preceding marker.','Text zur vorherigen Marke.'))
            nav=box.row(align=True)
            go(nav,k,k);go(nav,following,following)
            if year==2785:
                go(box,tr('1883 年 · 改铁架','1883 · Iron roof','1883 · Eisendach'),'1883')
        label(box,d['date'][lang])
        note(c,box,d['title'][lang])
        row=box.row(align=True)
        go(row,tr('全貌','Overview','Überblick'),scene=1,frame=frame)
        go(row,tr('特写','Detail','Nahsicht'),scene=7,frame=frame)
        if d['links']:
            row=box.grid_flow(columns=min(4,len(d['links'])),even_columns=True,align=True)
            for link in d['links']:go(row,link,link)
        text=d['text'][lang]
        if lang==0:text+='\n'+d['look']+'\n'+d['scope']
    elif k in R.STEPS:
        d=R.STEPS[k]
        manual=d['page']
        label(row,d['title'][lang])
        row=box.row(align=True)
        go(row,str(d['a']),k,'start')
        go(row,str(d['b']),k,'end')
        go(row,tr('完成','Done','Fertig'),k)
        row=box.row(align=True)
        go(row,d['link'],d['link'])
        go(row,d['year'],d['year'])
        text=d['text'][lang]
        if lang==0:text+='\n'+d['check']
        text+='\n'+d['func']
    elif k in R.FILMS:
        d=R.FILMS[k]
        manual=d['page']
        label(row,d['title'][lang])
        row=box.row(align=True)
        go(row,str(d['first']),k,'first')
        go(row,str(d['f']),k)
        go(row,str(d['last']),k,'last')
        dest=R.source(k,frame)
        go(box,tr('取材','Source','Quelle')+f'   {dest.scene:02}   /   {dest.frame}',k,'source',icon='SCENE_DATA')
        label(box,d['label'][lang]+'   ·   '+('Master'if d['master']else'Standard'))
        text=d['text'][lang]
    elif k in R.LIFTS:
        d=R.LIFTS[k]
        label(row,d['title'][lang])
        row=box.row(align=True)
        go(row,tr('全貌','Whole','Gesamt'),scene=0,frame=frame)
        go(row,tr('剖开','Cutaway','Offen'),scene=1,frame=frame)
        h,p,alpha,turns,_=R.MOTION[frame-1]
        label(box,tr('提升','Lift','Hub')+f'   {h:.3f} m')
        label(box,tr('内移','Inward','Einzug')+f'   {p:.3f} m')
        label(box,tr('绳角','Rope angle','Seilwinkel')+f'   {alpha:.2f}°')
        label(box,tr('卷筒圈数','Drum turns','Umdrehungen')+f'   {turns:.3f}')
        text=next(line[1+lang]for line in reversed(d['captions'])if line[0]<=frame)
    elif k and k[0]in'FI':
        d=R.FIGURES[k[1:3]]
        label(row,d['title'][lang])
        row=box.row(align=True)
        for variant,name in zip('ABCD',tr(('全组','主像','面部','华盖'),('Group','Body','Face','Top'),('Gruppe','Figur','Kopf','Oben'))):
            go(row,name,'F'+k[1:3]+variant)
        row=box.row(align=True)
        for variant,name in zip('ABC',tr(('原位','主像','华盖'),('In situ','Body','Top'),('Im Chor','Figur','Oben'))):
            go(row,name,'I'+k[1:3]+variant)
        if lang==0:text=d['note']
        if k[1:3]=='05':go(box,tr('拆开彼得像','Disassemble Peter','Petrus zerlegen'),'W00')
    elif k:
        name=next((m.name for m in c.scene.timeline_markers if m.frame==R.DETAILS[k].frame),k)
        label(row,name)
        if sc==15:
            row=box.row(align=True)
            for key,title in zip(('W10','W11','W12','W13'),tr(('合拢','素石','贴金','设色'),('Join','Stone','Gold','Paint'),('Gesamt','Stein','Gold','Farbe'))):
                go(row,title,key)
    else:
        label(row,c.scene.name)
    if manual:label(box,tr('手册','Handbook','Handbuch')+'   ·   '+str(manual))
    if text and c.window_manager.kd_visit.notes:note(c,box,text)

def frame_info(c,layout):
    q=c.window_manager.kd_visit
    lang=ORDER.index(q.language)
    crane=suite(c)is R.CRANE
    sc,frame,active=address(c)
    box=layout.box()
    row=box.row(align=True)
    label(row,f'{sc:02d}   ·   {c.scene.name[5:].split("  ")[0]}')
    row.prop(c.scene,'frame_current',text='')
    if frame<1 or frame>(1009 if crane else {8:6120,9:2688}.get(sc,c.scene.frame_end)):return
    key,prev,nxt=R.current(sc,frame,crane)
    if key:
        row=box.row(align=True)
        prevbox=row.row(align=True);prevbox.enabled=bool(prev)
        go(prevbox,'',prev or'',icon='TRIA_LEFT')
        sub=row.row(align=True)
        if crane:go(sub,key,scene=sc,frame=R.LIFTS[key]['f'])
        else:go(sub,key,key)
        nextbox=row.row(align=True);nextbox.enabled=bool(nxt)
        go(nextbox,'',nxt or'',icon='TRIA_RIGHT')
        detail(c,box,lang,sc,key,frame)
    else:
        tr=lambda *a:local(c,*a)
        if sc in (6,10,11):
            grid=box.grid_flow(columns=2,even_columns=True,align=True)
            for marker in sorted(c.scene.timeline_markers,key=lambda m:m.frame):
                go(grid,marker.name.split(' · ')[0],scene=sc,frame=marker.frame)
        elif sc in (0,5):
            go(box,tr('从罗马城开始','Begin in Roman Cologne','Im römischen Köln starten'),'313')
            go(box,tr('看今日的修护架','Conservation site','Aktuelles Gerüst'),'G1763')
    if active:active_part(c,layout,active,lang)

class KD_PT_navigator(bpy.types.Panel):
    bl_label='Kölner Dom'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Dom'
    @classmethod
    def poll(cls,c):
        return suite(c)is not None
    def draw(self,c):
        controls(c,self.layout)
        if c.area and c.area.type=='VIEW_3D'and c.area.spaces.active.local_view is not None:return
        if c.mode=='OBJECT'and not c.window_manager.kd_visit.query.strip():
            frame_info(c,self.layout)

class KD_PT_scenes(bpy.types.Panel):
    bl_label='Index'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Dom'
    bl_parent_id='KD_PT_navigator'
    bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,c):
        return KD_PT_navigator.poll(c)
    def draw(self,c):
        tr=lambda *a:local(c,*a)
        crane=suite(c)is R.CRANE
        labels=tr(
          ['今日','历史','装配','纵剖','平剖','夜景','图 F','特写','营建史','装配片','分期','构造分解','横剖','塔与屋架','柱像','拆塑','原位'],
          ['Today','Years','Steps','Section','Plan','Dusk','Plan F','Details','History','Assembly','Phases','Exploded','Cross cuts','Roof','Figures','Workshop','In situ'],
          ['Heute','Jahre','Aufbau','Schnitt','Plan','Abend','Riss F','Details','Baufilm','Montage','Phasen','Teile','Querschnitt','Dach','Figuren','Werkstatt','Im Chor'])
        if crane:labels=tr(['全貌','剖开'],['Whole','Cutaway'],['Gesamt','Offen'])
        col=self.layout.grid_flow(columns=2,even_columns=True,align=True,row_major=True)
        for sc,name in enumerate(suite(c)):
            other=bpy.data.scenes.get(name)
            if not other:continue
            f=c.scene.frame_current if crane else other.frame_current
            go(col,f'{sc:02d}  {labels[sc]}',scene=sc,frame=min(other.frame_end,max(1,f)))
        if not crane and R.DOM[14]not in bpy.data.scenes:
            note(c,self.layout,tr('14 至 16 在精雕版中。','Scenes 14–16 require Master.','Szenen 14–16 gibt es in Master.'))

class KD_PT_studies(bpy.types.Panel):
    bl_label='·  7'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Dom'
    bl_parent_id='KD_PT_navigator'
    bl_options={'DEFAULT_CLOSED'}
    @classmethod
    def poll(cls,c):
        return suite(c)is R.DOM
    def draw_header(self,c):
        label(self.layout,local(c,'沿着构件读历史','Object histories','Objektgeschichten'))
    def draw(self,c):
        u=c.window_manager.kd_visit
        q=ORDER.index(u.language)
        row=self.layout.row(align=True)
        row.prop(u,'study',expand=True)
        names,visits=ROUTES[int(u.study)]
        label(self.layout,names[q])
        note(c,self.layout,local(c,'年份为模型观察时点。','Dates indicate views in the model.','Jahre bezeichnen Modellzustände.'))
        col=self.layout.column(align=True)
        for yr,n,*names in visits:
            go(col,str(yr)+'   '+names[q],'G%04d'%n,str(yr))

CLASSES=(KD_PG_visit,KD_OT_go,KD_OT_list,KD_OT_query,KD_PT_navigator,KD_PT_scenes,KD_PT_studies)
def register():
    for klass in CLASSES:bpy.utils.register_class(klass)
    bpy.types.WindowManager.kd_visit=PointerProperty(type=KD_PG_visit,options={'SKIP_SAVE'})

def unregister():
    del bpy.types.WindowManager.kd_visit
    for klass in reversed(CLASSES):bpy.utils.unregister_class(klass)
    HISTORY.clear()
    for f in [lines,hits,stable_choices,items]:f.cache_clear()
