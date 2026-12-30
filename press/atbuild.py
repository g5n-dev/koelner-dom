from atlasdoc import *
from pathlib import Path as P
import sys,re
from reportlab import rl_config
rl_config.useA85=0
a=[int(v) for v in sys.argv[1:]]
def job():
 p=P('temp/plates.pdf')
 c=canvas.Canvas(str(p),pagesize=(594*mm,420*mm),pageCompression=1,lang='zh-CN')
 c.setAuthor('科隆大教堂建筑研究');c.setTitle('科隆大教堂 · 建筑图集   |   Kölner Dom  ·  24 Tafeln')
 c.setSubject('三维复原模型的平面、立面、剖面、构造详图与营建史 • A2')
 c.setViewerPreference('PrintScaling','None')
 fns=[cover,contents,plan,lambda c:plan(c,True),twins]
 if 'extras' in globals():fns+=extras
 for i in range(1,25):
    if i>len(fns) or (a and i not in a):c.bookmarkPage('pl'+str(i))
 for i,fn in enumerate(fns,1):
    if not a or i in a:fn(c)

 print('Missing glyphs',missing,flush=True)
 c.save()
if __name__=='__main__':job()
