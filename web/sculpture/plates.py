"""Convert 112 render.py PNGs and generate the index pictures. Requires cwebp."""
import argparse, subprocess, json
from pathlib import Path
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--render',required=True,type=Path)
cli.add_argument('--meta',type=Path,default=Path(__file__).with_name("figures.json"))
cli.add_argument('--out',required=True,type=Path)
cli.add_argument('--force',action="store_true")
args=cli.parse_args()
a=args.out
a.mkdir(exist_ok=True,parents=True)
fig=json.loads(args.meta.read_text(encoding='utf8'))
def code(i,t):return f'{i}_{t:04}'
def convert(k,alt,scale=None,quality=87):
    f=a/(k+'.webp')
    if not alt.is_file():raise ValueError(alt)
    if f.exists()and f.stat().st_mtime>=alt.stat().st_mtime and not args.force:return
    cmd=['cwebp','-quiet','-m','5','-q',str(quality),'-sharp_yuv',str(alt),'-o',str(f)]
    if scale:cmd+=['-resize','0',str(scale)]
    subprocess.run(cmd,check=True)
def makeart():
    for j,d in enumerate(fig['figures']):
        opts={}
        for sc,col in ((14,'gallery'),(16,'in_place')):
            for o in d[col]:
                k=code(sc,o['frame']);p=args.render/(k+'.png')
                convert(k,p,None,89)
                if sc==14:opts[o['style']]=p
        convert('thumb%02d'%j,opts['bust'],296,86)
        convert('detail%02d'%j,opts.get('angel',opts.get('crown')),275,88)
    for item in fig['workshop']:
        k=code(15,item['frame']);p=args.render/(k+'.png')
        convert(k,p,None,89)
makeart()
print("WebP plates",len(list(a.glob("*.webp"))))
