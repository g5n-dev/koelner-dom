"""Check a locally built Navigator in Blender background mode without installing it.
Run with --factory-startup --disable-autoexec on one unedited release model.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,bpy,hashlib,importlib,json,sys,tempfile,zipfile

HERE=Path(__file__).resolve().parent
CTX=bpy.context
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--package',type=Path,required=True)
ap.add_argument('--report',type=Path)
ap.add_argument('--all',action='store_true',help='Visit every date, step, shot and detail')
opt=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and __debug__
if opt.report and opt.report.exists():raise FileExistsError(opt.report)

class Layout:
    """Record the controls and validate Blender icon IDs in the headless test."""
    icons=set(bpy.types.UILayout.bl_rna.functions['operator'].parameters['icon'].enum_items.keys())
    def __init__(self):self.actions=0
    def row(self,**kw):return self
    column=box=grid_flow=row
    def label(self,text,icon='NONE',**kw):assert isinstance(text,str)and icon in self.icons,icon
    def prop(self,obj,path,icon='NONE',**kw):assert hasattr(obj,path)and icon in self.icons,(path,icon)
    def operator(self,idname,icon='NONE',**kw):
        assert icon in self.icons,icon
        self.actions+=1
        return SimpleNamespace()
def verify(panel,r):
    db=bpy.data.scenes
    user=CTX.window_manager.kd_visit
    suite=panel.suite(CTX)
    crane=suite is r.CRANE
    assert suite is not None
    scene=lambda i:db[suite[i]]
    edition='crane'if crane else('master'if len(db)==17 else'base')
    print('BEGIN',edition,CTX.scene.name,flush=True)
    data=dict(edition=edition,package=hashlib.sha256(opt.package.read_bytes()).hexdigest(),
            full=opt.all,links=0,targets=0,operators=0,panels=0)
    def draw():
        layer=Layout()
        for lang in panel.ORDER:
            user.language=lang
            panel.KD_PT_navigator.draw(SimpleNamespace(layout=layer),CTX)
            panel.KD_PT_scenes.draw(SimpleNamespace(layout=layer),CTX)
            if not crane:
                panel.KD_PT_studies.draw_header(SimpleNamespace(layout=layer),CTX)
                panel.KD_PT_studies.draw(SimpleNamespace(layout=layer),CTX)
            assert layer.actions
            data['panels']+=1
    def go(key='',variant='',scene=-1,frame=1):
        assert bpy.ops.kd_visit.go(key=key,variant=variant,scene=scene,frame=frame)=={'FINISHED'},(key,variant)
        data['operators']+=1
        draw()
        return panel.address(CTX)
    draw()
    assert not r.find('G99999')and r.normal('Ｇ１７８７')=='G1787'
    if crane:
        assert r.find('石料',True)
        for k,p in r.MACHINE.items():
            for i in range(2):
                layers=scene(i).view_layers[0].objects
                found=[o for o in layers if o.get('构件记录')==k]
                assert len(found)==int(i==0 or p['cut'])
                data['links']+=len(found)
        assert go('L08')[:2]==(1,505)
        assert go('K040')==(1,505,'K040')
        assert go('K040','whole')==(0,505,'K040')
        assert go('K040','cut')==(1,505,'K040')
        assert go('K004')==(0,505,'K004')
        assert go(variant='back')==(1,505,'K040')
        assert go(variant='next')==(0,505,'K004')
        for key,v in r.LIFTS.items():
            f=v['f']
            assert r.current(1,f,True)[0]==key
            if opt.all:assert go(key)[:2]==(1,f)
            data['targets']+=1
        for f in [1,505,937,1009]:assert go(scene=1,frame=f)[:2]==(1,f)
        user.query='K040';draw();user.query=''
    else:
        assert r.find('三王圣龛')and 'G1787'in r.find('棚顶')
        for sc,field in r.PART_FIELDS.items():
            if sc>=len(db):continue
            for key,p in r.PARTS.items():
                if not p[field]:continue
                name=p[field]
                assert scene(sc).objects.get(name)is not None,(sc,key,name)
                assert r.REVERSE[field][name]==key
                data['links']+=1
        for sc,marks in r.MARKS.items():
            if sc>=len(db):continue
            frames={m.frame for m in scene(sc).timeline_markers}
            assert set(f for f,key in marks)==frames,sc
            for f,k in marks:
                t=r.jump(k,sc,f)
                assert r.current(sc,t.frame)[0]==k and t.scene==sc
                if opt.all:
                    assert go(k,'detail'if sc==7 else 'overview'if sc==1 else '')[:2]==t[:2],k
                    if k in r.FILMS:
                        assert CTX.scene.camera.name==next(m.camera.name for m in scene(sc).timeline_markers if m.frame==f)
                data['targets']+=1
        for sc in range(len(db)):
            assert go(scene=sc,frame=1)[:2]==(sc,1)
        assert r.year_frame('1883')==2817
        assert r.year_frame('1882')<2817
        assert go('1883','overview')[:2]==(1,2817)
        assert go('G0651')==(1,2817,'G0651')
        assert go('1525','overview')[:2]==(1,1441)
        assert go('G1787')==(1,1441,'G1787')
        assert go('G1763')==(1,4513,'G1763')
        assert go('G1661','first')==(1,577,'G1661')
        assert go('G1323','now')==(0,1,'G1323')
        assert go('G1323','at')==(2,r.PARTS['G1323']['at'],'G1323')
        assert r.current(2,909)[0]=='S14'
        for label,visits in panel.ROUTES:
            for year,num,*_ in visits:
                key='G%04d'%num
                target=r.jump(key,1,1,False,str(year))
                assert r.in_history(r.PARTS[key],target.frame)
                if opt.all:assert go(key,str(year))==target
        assert go('S14')[:2]==(2,937)
        assert go('A15')[:2]==(9,1425)
        assert go('A15','source')[:2]==(2,909)
        assert go(variant='back')[:2]==(9,1425)
        assert go(variant='next')[:2]==(2,909)
        assert go('H20')[:2]==(8,2337)
        assert go('H20','source')[:2]==(1,1345)
        assert go('1322','detail')[:2]==(7,1057)
        assert go('R6')[:2]==(13,361)
        if edition=='master':
            assert go('F04d')[:2]==(14,457)
            assert go('F05')[:2]==(14,505)
            assert go('I05')[:2]==(16,385)
            assert go('W10')[:2]==(15,321)
        for key in ['1525','G1787','门','G9999','R06','year 1322']:
            user.query=key;draw()
        user.query=''
    for group in panel.GROUPS:
        for lang in panel.ORDER:
            user.language=lang
            options=panel.choices(SimpleNamespace(group=group),CTX)
            assert len({row[0]for row in options})==len(options)
    return data

with tempfile.TemporaryDirectory()as root:
    name='koelner_dom_navigator'
    src=Path(root)/name;src.mkdir()
    with zipfile.ZipFile(opt.package)as archive:
        for fn in ('__init__.py','panel.py','routes.py','studies.py','catalog.json'):
            payload=archive.read(fn)
            if fn.endswith('.py')and payload!=(HERE/'src'/fn).read_bytes():raise ValueError(fn)
            (src/fn).write_bytes(payload)
    sys.path.insert(0,root)
    module=importlib.import_module(name)
    module.register()
    try:report=verify(module.panel,module.panel.R)
    finally:module.unregister()
    assert not hasattr(bpy.types.WindowManager,'kd_visit')
    module.register()
    module.unregister()
    print('PASSED',report,flush=True)
    if opt.report:opt.report.write_text(json.dumps(report,indent=1)+'\n',encoding='utf8')
