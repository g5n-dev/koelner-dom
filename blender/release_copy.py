"""从全新后台会话中保存项目的发行副本，重置工程里随附的文件浏览器路径。"""
import bpy,os,sys
from pathlib import Path
assert bpy.app.background
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
assert target.suffix=='.blend' and target!=Path(bpy.data.filepath).resolve()
assert not target.exists(),target
target.parent.mkdir(parents=True,exist_ok=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type!='FILE_BROWSER' or not space.params:continue
            prm=space.params
            # 先写入足长的中性占位，再设置相对目录。避免残留旧目录的尾部。
            prm.directory=b'/'*1023;prm.directory=b'//'
            if hasattr(prm,'filename'):
                try:prm.filename='_'*240;prm.filename=''
                except (AttributeError,TypeError):pass
            print('Embedded file browser reset',screen.name,prm.directory==b'//')
for tx in bpy.data.texts:assert not tx.filepath and not tx.use_module
for sc in bpy.data.scenes:assert sc.render.filepath.startswith('//')
assert not list(bpy.utils.blend_paths(absolute=False,packed=False))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
print('Created',target.name,len(bpy.data.scenes),'scenes')

