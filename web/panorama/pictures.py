"""Create one high and one reduced GPano panorama, a picking file and a thumbnail
for each station-year. Requires FFmpeg with v360, and cjpeg from libjpeg-turbo.
"""
from pathlib import Path
import argparse,base64,json,math,struct,subprocess,time,zlib
P=Path(__file__).resolve().parent
def read(k):return json.loads((P/(k+'.json')).read_text(encoding='utf8'))
allviews=read('cams')
places=read('content')['places']

def native_size(f):
    with open(f,'rb')as stream:
        if f.suffix.lower()=='.png':
            head=stream.read(24)
            if len(head)<24 or head[:8]!=b'\x89PNG\r\n\x1a\n':return 0,0
            stream.seek(-8,2)
            if stream.read(4)!=b'IEND':return 0,0
            return struct.unpack('>II',head[16:24])
        return 0,0
def gpano(key,w,h):
    s=allviews[key];a=s['pose']
    items=dict(UsePanoramaViewer='True',CaptureSoftware='Blender Cycles',ProjectionType='equirectangular',PoseHeadingDegrees='90',PosePitchDegrees='0',PoseRollDegrees='0',InitialViewHeadingDegrees=a[0],InitialViewPitchDegrees=a[1],InitialViewRollDegrees=0,InitialHorizontalFOVDegrees=90,CroppedAreaImageWidthPixels=w,CroppedAreaImageHeightPixels=h,FullPanoWidthPixels=w,FullPanoHeightPixels=h,CroppedAreaLeftPixels=0,CroppedAreaTopPixels=0,SourcePhotosCount=1)
    attrs=' '.join('GPano:'+k+'="'+str(v)+'"' for k,v in items.items())
    tag='<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:GPano="http://ns.google.com/photos/1.0/panorama/" xmlns:dc="http://purl.org/dc/elements/1.1/" '+attrs+'><dc:title><rdf:Alt><rdf:li xml:lang="x-default">Kölner Dom · '+places[s["station"]]['title']+' · '+str(s["y"])+' · Blender 模型全景</rdf:li></rdf:Alt></dc:title></rdf:Description></rdf:RDF></x:xmpmeta>'
    data=b'http://ns.adobe.com/xap/1.0/\x00'+tag.encode('utf8')
    return b'\xff\xe1'+struct.pack('>H',len(data)+2)+data
def metadata(buf,key,w,h):
    assert buf[:2]==b'\xff\xd8'and buf[-2:]==b'\xff\xd9'
    j=2
    if buf[2:4]==b'\xff\xe0':j=4+int.from_bytes(buf[4:6],'big')
    return buf[:j]+gpano(key,w,h)+buf[j:]
def jpeg(f,w,camkey,full,proj=None):
    op=['ffmpeg','-xerror','-v','error','-nostdin','-threads','2','-filter_threads','2','-i',str(f)]
    if proj:
        yaw=(proj[0]+90)%360-180
        pitch=proj[1]
        v=max(45,min(74,proj[2]*.815))
        h=math.degrees(math.atan(math.tan(math.radians(v)/2)*1.57)*2)
        op+=['-vf',f'v360=input=equirect:output=flat:yaw={yaw}:pitch={pitch}:h_fov={h:.3f}:v_fov={v:.3f}:interp=cubic:w=352:h=224']
        q=83
    elif w!=native_size(f)[0]:
        op+=['-vf','scale=%s:%s:flags=lanczos'%(w,w//2)]
        q=89
    else:q=93 if full else 90
    op+=['-frames:v','1','-an','-pix_fmt','rgb24','-f','image2pipe','-vcodec','ppm','-']
    enc=['cjpeg','-quality',str(q),'-dct','int','-optimize','-sample','1x1,1x1,1x1' if full else '2x2,1x1,1x1']
    with subprocess.Popen(op,stdout=subprocess.PIPE) as f0:
        r=subprocess.run(enc,stdin=f0.stdout,stdout=subprocess.PIPE,check=True)
        assert f0.wait()==0
    return r.stdout if proj else metadata(r.stdout,camkey,w,w//2)
def wrapout(file,k,val,w=0):
    if val is None:return
    buf=base64.b64encode(val)
    head=f'window.KD360("{k}",{w},"'.encode()
    part=file.with_suffix('.tmp')
    part.write_bytes(head+buf+b'");\n')
    part.replace(file)
def picture(source,id0,folder,hitdir,force=False):
    t=time.time()
    data=folder/'全景数据'
    data.mkdir(parents=True,exist_ok=True)
    outfile=data/(id0+'.js');outsmall=data/(id0+'_m.js')
    hit=hitdir/(id0+'.bin');geofile=data/(id0+'_g.js')
    outthumb=folder/'small'/(id0+'.jpg')
    outthumb.parent.mkdir(exist_ok=True)
    if not hit.is_file():raise FileNotFoundError(hit)
    if (force or not geofile.is_file() or geofile.stat().st_mtime<hit.stat().st_mtime):
        raw=hit.read_bytes()
        bound=zlib.decompress(raw)
        if len(bound):
            n=round(math.sqrt(len(bound)/24));assert len(bound)==n*n*24
            wrapout(geofile,id0+'_g',raw,n)
        del bound
    if source is None or not source.is_file():return
    w,h=native_size(source)
    if not w or w!=h*2:raise RuntimeError(str(source))
    if w!=8192:raise ValueError("Expected 8192 × 4096: "+str(source))
    def stale(file):return force or not file.is_file() or file.stat().st_mtime<max(source.stat().st_mtime,Path(__file__).stat().st_mtime)
    if stale(outfile):wrapout(outfile,id0,jpeg(source,w,id0,True),w)
    if w>=4800 and stale(outsmall):wrapout(outsmall,id0+'_m',jpeg(source,3584,id0,False),3584)
    if stale(outthumb):outthumb.write_bytes(jpeg(source,352,id0,False,allviews[id0]['pose']))
    print('JPEG',id0,w,round(outfile.stat().st_size/1048576.,2),'MB',round(time.time()-t,2),'s',flush=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,required=True,help='Directory of 8192 × 4096 PNGs')
    ap.add_argument('--hit',type=Path,required=True,help='Directory of *.bin files produced by cube.cpp')
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--ids',nargs='*',help='Limit this run to the chosen views')
    ap.add_argument('--force',action='store_true')
    args=ap.parse_args()
    if not __debug__:raise RuntimeError('Do not disable assertions')
    for k in args.ids or allviews:
        if k not in allviews:raise ValueError('Unknown camera '+k)
        file=args.input/(k+'.png')
        if not file.is_file():raise FileNotFoundError(file)
        picture(file,k,args.out,args.hit,args.force)

if __name__=='__main__':main()
