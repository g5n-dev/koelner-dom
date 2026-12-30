# -*- coding: utf-8 -*-
"""
科隆大教堂 | 独立阶段提取器
使用终端，例如
  python3 stagecopy.py --year 1525 --out 1525.blend
  python3 stagecopy.py --history-frame 2817 --out 1883.blend
  python3 stagecopy.py --step 14 --only-step --out trusses.blend
  python3 stagecopy.py --build-frame 935 --out model_935.blend

也可以直接调用 Blender 的后台模式，无需额外安装 Python
  blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P stagecopy.py -- --step 18 --out copy18.blend

输入默认是本脚本上一级目录的 Koelner_Dom.blend。
只在新的后台进程内处理，从未保存过的路径写出静态副本。不会覆盖已有文件。
"""
from pathlib import Path
import os, sys, shutil, argparse, tempfile, subprocess, bisect
HERE=Path(__file__).resolve().parent
CLI=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
def args():
 p=argparse.ArgumentParser(description='从科隆大教堂工程中提取独立的可编辑阶段。')
 p.add_argument('--source',type=Path,default=HERE.parent/'Koelner_Dom.blend',help='源工程路径')
 p.add_argument('--out',type=Path,help='新的 .blend 路径。已存在时停止。')
 p.add_argument('--blender',type=str,help='可选，Blender 可执行文件路径')
 g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--list',action='store_true',help='列出原工程年代及工序标记')
 g.add_argument('--year',type=int,help='313 至 2026。非节点年份按两标记之间的比例取帧。')
 g.add_argument('--history-frame',type=int,help='场景 01 的帧号，1 至 4561')
 g.add_argument('--step',type=int,help='场景 02 的步骤，1 至 26')
 g.add_argument('--build-frame',type=int,help='场景 02 的帧号，1 至 1849')
 p.add_argument('--only-step',action='store_true',help='配合 --step，只提取该步新增构件并自动构图。')
 p.add_argument('--camera',help='可选，按机位代号选择一个摄影机，例如 A1 或 K6')
 a=p.parse_args(CLI)
 a.source=a.source.expanduser().resolve()
 if not a.source.is_file() or a.source.suffix.lower()!='.blend':
    p.error('找不到源工程。将脚本放到重建与索引目录，或通过 --source 指定路径。')
 if not a.list:
    if not a.out or a.out.suffix.lower()!='.blend':p.error('请用 --out 指定新的 .blend 文件。')
    a.out=a.out.expanduser().resolve()
    if a.out.exists()or a.out==a.source:p.error('目标已存在或与源文件相同。请另取文件名。')
 if a.only_step and (a.step is None or a.camera):p.error('--only-step 只与 --step 配合，采用自动构图。')
 return a
def launch(a):
 paths=[a.blender]if a.blender else [shutil.which('blender'),'/Applications/Blender.app/Contents/MacOS/Blender','/usr/bin/blender']
 if os.name=='nt'and not a.blender:
    root=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Blender Foundation'
    paths.extend(sorted(root.glob('Blender */blender.exe'),reverse=True))
 exe=next((str(x) for x in paths if x and Path(x).is_file()),None)
 if not exe:raise SystemExit('没有找到 Blender。请加 --blender 指定完整的可执行文件路径。')
 command=[exe,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',str(Path(__file__).resolve()),'--',*CLI]
 return subprocess.call(command)
def at(year,table):
 years=[int(m.name.split()[0])for m in table]
 if not years[0]<=year<=years[-1]:raise ValueError('年份超出营建史范围。')
 j=bisect.bisect_left(years,year)
 if years[j]==year:return table[j].frame,table[j].name
 lo,hi=table[j-1],table[j]
 t=lo.frame+round((hi.frame-lo.frame)*(year-years[j-1])/(years[j]-years[j-1]))
 return t,f'{year} 年 · 两标记之间的模型过渡帧'
def job(a):
 import bpy
 from mathutils import Vector
 if not bpy.app.background:
    raise RuntimeError('请使用独立的终端后台进程。此脚本不会接管正在编辑的 Blender 窗口。')
 def load(f):
    ret=bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=True,use_scripts=False)
    if 'FINISHED' not in ret:raise RuntimeError('不能打开工程 '+str(f))
 def check(v,text):
    if not v:raise RuntimeError(text)
 load(a.source)
 scs={s.name[:2]:s for s in bpy.data.scenes}
 hist,steps=scs['01'],scs['02']
 H=sorted(hist.timeline_markers,key=lambda z:z.frame)
 T=sorted(steps.timeline_markers,key=lambda z:z.frame)
 check(len(H)==48 and len(T)==26 and 'Kölner Dom' in scs['00'].name,'不是预期的科隆大教堂工程。')
 if a.list:
    for s,tab in [(hist,H),(steps,T)]:
       print(s.name)
       for m in tab:print(f'  {m.frame:4d}   {m.name}')
    return
 if a.step is not None:
    if not 1<=a.step<=len(T):raise ValueError('工序为 1 至 26。')
    sc,t,lab=steps,T[a.step-1].frame,T[a.step-1].name
 elif a.year is not None:
    sc=hist;t,lab=at(a.year,H)
 else:
    sc,t=(hist,a.history_frame)if a.history_frame is not None else(steps,a.build_frame)
    lab=f'{sc.name[:2]} · 第 {t} 帧'
 check(sc.frame_start<=t<=sc.frame_end,'帧号超出场景范围。')
 no=sc.name[:2]
 bpy.context.window.scene=sc
 sc.frame_set(t);bpy.context.view_layer.update()
 cam=sc.camera
 if a.camera:
    cam=next((o for o in sc.objects if o.type=='CAMERA'and o.name.split()[0].upper()==a.camera.upper()),None)
    check(cam is not None,'这个场景没有指定机位。')
 sc.camera=cam
 def keep(o):
    if o.type=='CAMERA':return o==cam
    if o.type=='LIGHT':return not o.hide_render and (not a.only_step or o.data.type=='SUN')
    if o.type!='MESH'or o.hide_render:return False
    if a.only_step:return o.get('装配序号')==a.step and '摄影地面' not in o.name
    return True
 survivors=[o for o in sc.objects if keep(o)]
 static=[o for o in survivors if o.type=='MESH']
 check(static,'没有找到可见构件。')
 expected={o.name:len(o.data.polygons)for o in static}
 matrices={o.name:o.matrix_world.copy()for o in survivors}
 camera_data=(cam.data.lens,cam.data.shift_x,cam.data.shift_y,cam.data.ortho_scale)
 for marker in list(sc.timeline_markers):sc.timeline_markers.remove(marker)
 # Only the copy in this isolated process is modified. Freeze all animated visibility at the requested frame.
 for o in survivors:
    o.animation_data_clear();o.hide_render=False;o.hide_viewport=False
    if o.parent:o.parent=None
    if o.type in ('CAMERA','LIGHT'):o.data.animation_data_clear()
    o.matrix_world=matrices[o.name]
    o.select_set(False)
 sc.animation_data_clear()
 if sc.world:
    sc.world.animation_data_clear()
    if sc.world.node_tree:sc.world.node_tree.animation_data_clear()
 cam.data.lens,cam.data.shift_x,cam.data.shift_y,cam.data.ortho_scale=camera_data
 bpy.context.view_layer.objects.active=None
 for s in list(bpy.data.scenes):
    if s!=sc:bpy.data.scenes.remove(s,do_unlink=True)
 objects=set(survivors)
 bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o not in objects])
 for tx in list(bpy.data.texts):bpy.data.texts.remove(tx,do_unlink=True)
 sc.name='阶段副本  ·  '+lab
 sc.frame_start=1;sc.frame_end=1;sc.frame_set(1)
 sc.render.filepath='//render_'
 sc['源场景']=no;sc['原工程帧']=t;sc['阶段说明']=lab
 if a.only_step:sc['单独工序']=a.step
 bpy.data.batch_remove(ids=[c for c in bpy.data.collections if not len(c.all_objects)])
 for o in survivors:
    o.hide_set('摄影地面' in o.name)
    if o.type=='CAMERA' or o.type=='LIGHT':o.hide_set(False)
    if o.type=='MESH' and '装配序号'in o:o['来自装配帧']=o.get('就位帧',1)
    if a.only_step and o.type=='LIGHT':o.data.energy=2.7
 pts=[o.matrix_world@Vector(v)for o in static if '摄影地面' not in o.name for v in o.bound_box]
 lo=Vector(min(p[j]for p in pts)for j in range(3))
 hi=Vector(max(p[j]for p in pts)for j in range(3))
 centre=(lo+hi)/2
 if a.only_step:
    d=Vector((-.68,-1.,.568)).normalized()
    cam.matrix_world=((-d).to_track_quat('-Z','Y').to_matrix().to_4x4())
    cam.location=centre+max(160.,(hi-lo).length*1.55)*d
    cam.data.clip_end=2200.;cam.data.type='ORTHO';cam.data.shift_x=cam.data.shift_y=0.
    rot=cam.rotation_euler.to_matrix().transposed()
    span=[rot@(v-centre) for v in pts];ratio=sc.render.resolution_x/sc.render.resolution_y
    cam.data.ortho_scale=max(2.21*max(abs(v[0]),abs(v[1])*ratio)for v in span)
    cam.name='单组  ·  '+lab
 bpy.context.view_layer.update()
 tip=('独立阶段副本    /    '+lab+'\n'
      '源工程    '+a.source.name+'\n'
      '源场景    '+no+'    原帧号    '+str(t)+'\n'
      '共 '+str(len(static))+' 件网格物体，展开后 '+format(sum(expected.values()),',')+' 面。\n'
      '保留本帧的可见物体、灯光及一个机位。显隐和机位已固定。完整的关键帧仍在源文件中。\n'
      '年代按非等时间轴表达。年份标记之间有为观看安排的短暂过渡。施工、复原与装饰细部含推演。\n'
      '此文件中的重复构件可能在本副本内共享网格。只改某一件时请先把网格设为单用户。\n')
 if a.only_step:tip+='本副本只取该步新增物体，使用单独的正投影与日光，不含摄影背景地面。\n'
 sc['阅读提示']=tip
 tx=bpy.data.texts.new('阶段说明.txt');tx.write(tip);tx.cursor_set(0,character=0)
 for screen in bpy.data.screens:
    for area in screen.areas:
        s=area.spaces.active
        if area.type=='TEXT_EDITOR':s.text=tx;s.show_word_wrap=True;s.show_line_numbers=False
        if area.type!='VIEW_3D':continue
        s.use_local_camera=False;s.camera=cam
        s.clip_start=.035;s.clip_end=4000
        s.region_3d.view_location=centre;s.region_3d.view_distance=(hi-lo).length*.92
        if screen.name.startswith('Layout'):
            s.region_3d.view_rotation=cam.rotation_euler.to_quaternion();s.region_3d.view_perspective='CAMERA'
            s.region_3d.view_camera_zoom=-8.75;s.region_3d.view_camera_offset=(0,0)
            s.overlay.show_overlays=False
 bpy.data.orphans_purge(do_recursive=True)
 check(len(bpy.data.scenes)==1 and {o.name:len(o.data.polygons)for o in sc.objects if o.type=='MESH'}==expected,'阶段物体数异常。')
 a.out.parent.mkdir(exist_ok=True,parents=True)
 bpy.context.preferences.filepaths.save_version=0
 with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.stage_')as temp:
    stage=Path(temp)/a.out.name
    saved=bpy.ops.wm.save_as_mainfile(filepath=str(stage),compress=True,relative_remap=False)
    check('FINISHED'in saved,'写出失败。')
    load(stage)
    verify=bpy.context.scene
    check(len(bpy.data.scenes)==1 and verify['原工程帧']==t and verify.camera is not None,'回读场景信息失败。')
    check({o.name:len(o.data.polygons)for o in verify.objects if o.type=='MESH'}==expected,'回读物体信息失败。')
    check(not any(o.animation_data or o.hide_render for o in verify.objects if o.type=='MESH'),'副本中存在未清理的隐藏或动画。')
    for o in verify.objects:
        if o.type!='MESH':continue
        check(max(abs(x-y) for r,z in zip(o.matrix_world,matrices[o.name])for x,y in zip(r,z))<.001,'副本的构件位置发生变化。')
    try:os.link(stage,a.out)
    except FileExistsError:raise
    except OSError:
        with stage.open('rb')as src,a.out.open('xb')as dst:shutil.copyfileobj(src,dst)
 print(tip,flush=True);print('写出并回读完成    '+str(a.out),flush=True)
if __name__=='__main__':
 a=args()
 if 'bpy'not in sys.modules:
    raise SystemExit(launch(a))
 job(a)

