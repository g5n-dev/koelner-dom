"""Compare two outputs by scene graph, accessor bytes and decoded texture samples.

Pass the two directories that contain Dom.glb, Dom_Study.glb, Kran.glb,
Kran_Open.glb. Requires NumPy and Pillow. Small colour differences between
Cycles runs and JPEG encoders are recorded separately. No file is modified.
"""
import argparse,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from verify import Read

def image(obj,i):
    data=obj.g['bufferViews'][i]
    start=data['byteOffset']
    return obj.b[start:start+data['byteLength']]

def compare(left,right):
    x=Read(left);y=Read(right)
    fields=sorted(key for key in set(x.g)|set(y.g)if key not in ('buffers','bufferViews') and x.g.get(key)!=y.g.get(key))
    if fields:raise ValueError('Changed metadata: '+', '.join(fields))
    a=x.g['bufferViews'];b=y.g['bufferViews']
    if len(a)!=len(b):raise ValueError('Buffer view count changed')
    images={row['bufferView']for row in x.g['images']}
    total,changed,worst,sse,samples,nonsame=0,0,0,0.,0,0
    for i,(a1,b1)in enumerate(zip(a,b)):
        if a1.get('target')!=b1.get('target'):raise ValueError('Buffer target changed')
        p=image(x,i);q=image(y,i)
        if i not in images:
            if not np.array_equal(p,q):raise ValueError(f'Mesh or animation data changed at view {i}')
            total+=len(p)
            continue
        identical=np.array_equal(p,q)
        with Image.open(io.BytesIO(p))as src:
            samples+=src.width*src.height*len(src.getbands())
            if identical:continue
            nonsame+=1
            with Image.open(io.BytesIO(q))as rebuilt:
                if src.mode!=rebuilt.mode or src.size!=rebuilt.size:raise ValueError(f'Texture layout changed at {i}')
                diff=np.abs(np.asarray(src,dtype='i2')-np.asarray(rebuilt,dtype='i2'))
                worst=max(worst,int(diff.max()))
                changed+=int(np.count_nonzero(diff))
                sse+=float(np.square(diff,dtype=np.float64).sum())
    return dict(model=left.name,meshAndAnimationBuffers=len(a)-len(images),exactPayloadBytes=total,
                textures=len(images),encodedImagesWithDifferences=nonsame,channelSamples=samples,
                differentSamples=changed,maxAbsoluteError=worst,rms=math.sqrt(sse/max(samples,1)))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('reference',type=Path)
    ap.add_argument('rebuilt',type=Path)
    ap.add_argument('--only',action='append',choices=['Kran','Kran_Open','Dom','Dom_Study'])
    ap.add_argument('--report',type=Path)
    args=ap.parse_args()
    models=args.only or ['Kran','Kran_Open','Dom','Dom_Study']
    values=[]
    for name in models:
        rep=compare(args.reference/(name+'.glb'),args.rebuilt/(name+'.glb'))
        print(json.dumps(rep),flush=True)
        values.append(rep)
    if args.report:
        with args.report.open('x',encoding='utf-8')as f:json.dump(values,f,indent=1);f.write('\n')
if __name__=='__main__':main()
