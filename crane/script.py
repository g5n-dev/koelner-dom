"""Original captions for the 42 second Cologne crane study. Frames are 1-based."""
from pathlib import Path
from views import CUES
from motion import N,RATE

# One representative frame for each of the fourteen cameras in views.py.
PLATE_FRAMES=[1,137,345,457,579,797,973,683,101,264,311,398,631,201]

# frame, topic in Chinese, English, German, short title for the detail plate
SHOTS=[
    (1,'南塔木吊机','The south tower crane','Der Südturmkran','石料如何上塔'),
    (97,'共用横轴','A shared axle','Eine gemeinsame Welle','双轮同轴'),
    (157,'踏板与脚步','A step inside the wheel','Schritte im Rad','轮内行走'),
    (241,'卷筒收绳','The winding drum','Die Seiltrommel','主绳卷入'),
    (301,'三木吊臂','A boom of three timbers','Drei Balken im Ausleger','三木吊臂'),
    (373,'臂端导轮','At the tip of the boom','Die Rolle an der Spitze','导轮转向'),
    (421,'吊钳与夹孔','Tongs and sockets','Zange und Zangenlöcher','吊钳夹石'),
    (505,'越过塔沿','Clear of the parapet','Über dem Mauerrand','越过塔沿'),
    (601,'辅助牵引','The second line','Das zweite Seil','牵引索收紧'),
    (685,'向塔内移动','In towards the tower','Zum Turm hin','向内牵引'),
    (769,'绳与铅直线','An oblique line','Das schräge Seil','主绳偏转'),
    (853,'石块落座','On the timber pads','Auf den Kanthölzern','落在垫木上')
]
CAPTIONS=[
    (1,'科隆大教堂南塔上，这台木吊机一直留到 1868 年。',
       'The wooden crane stood on Cologne Cathedral’s south tower until 1868.',
       'Bis 1868 stand der Holzkran auf dem Südturm des Kölner Doms.'),
    (97,'这里假设两个踏轮共用一根横轴。',
        'Our model puts two wheels on one axle.',
        'Im Modell sitzen zwei Räder auf einer Welle.'),
    (157,'工人一步步往上踩，轮子在脚下转动。',
         'The workers climb as the wheels turn under their feet.',
         'Die Arbeiter steigen, die Räder drehen sich unter ihren Füßen.'),
    (241,'横轴带着卷筒，绕入主绳。',
         'The drum turns with the axle and winds in the rope.',
         'Die Welle dreht die Trommel und holt das Seil ein.'),
    (301,'三根木料组成吊臂，主绳沿臂伸向塔外。',
         'The rope runs out along a boom made of three timbers.',
         'Das Seil läuft über einen Ausleger aus drei Balken nach außen.'),
    (373,'到了臂端，绳子转向下方。',
         'At the tip, the rope turns down.',
         'An der Spitze läuft das Seil nach unten.'),
    (421,'吊钳两端扣进石块两侧预先凿好的孔。',
         'The tongs fit into sockets cut in opposite sides of the block.',
         'Die Zange greift in zwei vorab in den Stein gehauene Löcher.'),
    (505,'石料升过塔沿，工人开始向内牵拉。',
         'The block clears the edge. Now the crew can draw it in.',
         'Der Stein kommt über den Mauerrand. Die Arbeiter ziehen ihn heran.'),
    (601,'看工人手边的卷轴，细一些的牵引索正在收紧。',
         'The small windlass draws in the thinner hauling line.',
         'Die kleine Winde holt das dünnere Zugseil ein.'),
    (685,'吊臂保持不动，石块移到了垫木上方。',
         'The boom stays still as the block passes over the wall.',
         'Der Ausleger steht still. Der Stein schwebt über die Mauer.'),
    (769,'主绳逐渐倾斜。卷筒略微放绳，让石料保持高度。',
         'The main rope inclines. The drum pays out to hold the height.',
         'Das Seil steht schräg. Die Trommel gibt nach, der Stein bleibt auf Höhe.'),
    (853,'吊点慢慢下移，石块接近两根垫木。',
         'The block descends towards the two timber pads.',
         'Der Stein senkt sich auf die beiden Kanthölzer.'),
    (937,'垫木接住石料，吊钳仍扣在石头上。',
         'The timbers take the weight. The tongs remain in place.',
         'Die Hölzer tragen nun die Last. Die Zange bleibt am Stein.')
]
assert [f for f,*_ in SHOTS]==[f for f,k in CUES]
assert all(b[0]>a[0]for a,b in zip(CAPTIONS,CAPTIONS[1:]))
def active(table,frame):
    return next(i for i in range(len(table)-1,-1,-1)if table[i][0]<=frame)
def stamp(frame,sep):
    ms=((frame-1)*1000+RATE//2)//RATE
    return f'00:00:{ms//1000:02}{sep}{ms%1000:03}'
def split(t):
    if len(t)<=42:return t
    where=[i for i,s in enumerate(t)if s==' ']
    p=min(where,key=lambda i:abs(2*i-len(t))-(7 if t[i-1]in '.,' else 0))
    return t[:p]+'\n'+t[p+1:]
def subtitles(dest,force=False):
    dest=Path(dest);dest.mkdir(exist_ok=True,parents=True)
    for j,language in enumerate(('zh','en','de'),1):
        for fmt,sep in (('srt',','),('vtt','.')):
            path=dest/f'Kran.{language}.{fmt}'
            if path.exists()and not force:raise FileExistsError(path)
            lines=['WEBVTT','']if fmt=='vtt'else[]
            for n,line in enumerate(CAPTIONS):
                start=line[0];end=(CAPTIONS[n+1][0]if n+1<len(CAPTIONS)else N)
                lines += [str(n+1),stamp(start,sep)+' --> '+stamp(end,sep),split(line[j]),'']
            path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
def chapters():
    s=';FFMETADATA1\n'
    for n,line in enumerate(SHOTS):
        end=SHOTS[n+1][0]if n+1<len(SHOTS)else N
        s+=f'[CHAPTER]\nTIMEBASE=1/{RATE}\nSTART={line[0]-1}\nEND={end-1}\ntitle={n+1:02}   {line[1]}\n'
    return s
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    ap.add_argument('--force',action='store_true')
    a=ap.parse_args()
    subtitles(a.out,a.force)
